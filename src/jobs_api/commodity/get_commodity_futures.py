"""Download metadata-defined commodity futures, normalize, and upsert DuckDB."""

from __future__ import annotations

import os
import time
from pathlib import Path
from zoneinfo import ZoneInfo

import duckdb
import pandas as pd
from tvDatafeed import Interval

from src.dataloader.data_downloader import get_data_from_tradingview
from src.dataloader.meta_info import get_master_table
from src.dataloader.build_db import (
    COMMODITY_TABLE,
    DATABASE_PATH,
    create_commodity_table,
)
from src.utils.log import setup_logger


OUTPUT_PATH = Path("data_warehouse/raw/commodity/index/commodity_futures.parquet")
N_BARS = 13_250
NUM_TRIALS = 2
VERBOSE = True

# A consistent daily observation timestamp, expressed in the venue's local
# timezone. Product-specific settlement times can differ; these are the
# exchange/session close conventions used for the daily futures bar.
EXCHANGE_CLOCKS: dict[str, tuple[str, str]] = {
    "CME": ("America/Chicago", "16:00"),
    "CBOT": ("America/Chicago", "16:00"),
    "COMEX": ("America/Chicago", "16:00"),
    "NYMEX": ("America/Chicago", "16:00"),
    "ICEUS": ("America/New_York", "14:30"),
    "ICEEUR": ("Europe/London", "19:30"),
    "LME": ("Europe/London", "17:00"),
    "CAPITALCOM": ("Europe/London", "17:00"),
    "CMC": ("Europe/London", "17:00"),
    "ZCE": ("Asia/Shanghai", "15:00"),
    "SHFE": ("Asia/Shanghai", "15:00"),
    "NCDEX": ("Asia/Kolkata", "17:00"),
    "MCX": ("Asia/Kolkata", "23:30"),
    "MYX": ("Asia/Kuala_Lumpur", "18:00"),
    "TOCOM": ("Asia/Tokyo", "15:45"),
    "NZX": ("Pacific/Auckland", "18:00"),
}

LOGGER = setup_logger(
    name="commodity_futures_job",
    log_path="logs/jobs/commodity_futures.log",
)


def get_commodity_futures_info() -> pd.DataFrame:
    """Return all commodity futures with stable, PK-safe storage symbols.

    Metadata symbols duplicated across different venues are qualified with
    the venue (for example ``RS__ICEUS`` and ``RS__ZCE``), because the existing
    commodity table's PK intentionally does not include ``exchange``.
    Exact duplicate metadata rows for the same symbol/venue are one contract.
    """
    master = get_master_table().copy()
    required = {
        "ASSET_CLASS", "INSTRUMENT_TYPE", "SYMBOL", "SYMBOL_RAW",
        "EXCHANGE", "COUNTRY", "NAME", "CATEGORY", "SUB_CATEGORY",
        "UNIT", "FREQUENCY", "SOURCE",
    }
    missing = required - set(master.columns)
    if missing:
        raise ValueError(f"metadata.xlsx missing columns: {sorted(missing)}")

    futures = master.loc[
        master["ASSET_CLASS"].astype("string").str.strip().str.casefold().eq("commodity")
        & master["INSTRUMENT_TYPE"].astype("string").str.strip().str.casefold().eq("futures")
    ].copy()
    if futures.empty:
        raise ValueError("metadata.xlsx에 Commodity/Futures 항목이 없습니다.")

    for column in ["SYMBOL", "SYMBOL_RAW", "EXCHANGE", "COUNTRY", "NAME"]:
        futures[column] = futures[column].astype("string").str.strip()
    futures["SYMBOL"] = futures["SYMBOL"].str.upper()
    futures["EXCHANGE"] = futures["EXCHANGE"].str.upper()
    # One row has no SYMBOL_RAW in the master workbook; use its listed symbol
    # as a documented best-effort TradingView query ticker.
    missing_raw = futures["SYMBOL_RAW"].isna() | futures["SYMBOL_RAW"].eq("")
    if missing_raw.any():
        LOGGER.warning(
            "SYMBOL_RAW missing; falling back to SYMBOL for %s",
            futures.loc[missing_raw, "SYMBOL"].tolist(),
        )
    futures["SYMBOL_RAW"] = futures["SYMBOL_RAW"].fillna(futures["SYMBOL"])
    futures.loc[futures["SYMBOL_RAW"].eq(""), "SYMBOL_RAW"] = futures["SYMBOL"]

    required_values = ["SYMBOL", "SYMBOL_RAW", "EXCHANGE", "COUNTRY", "NAME"]
    if futures[required_values].isna().any(axis=None) or futures[required_values].eq("").any(axis=None):
        raise ValueError("Commodity/Futures metadata에 필수값 누락이 있습니다.")

    unsupported = sorted(set(futures["EXCHANGE"]) - set(EXCHANGE_CLOCKS))
    if unsupported:
        raise ValueError(f"거래소 시간대 설정이 없습니다: {unsupported}")

    exchange_counts = futures.groupby("SYMBOL")["EXCHANGE"].nunique()
    futures["storage_symbol"] = futures.apply(
        lambda row: (
            f"{row['SYMBOL']}__{row['EXCHANGE']}"
            if exchange_counts[row["SYMBOL"]] > 1
            else row["SYMBOL"]
        ),
        axis=1,
    )

    # Identical metadata rows (ALI/COMEX) describe one data series. A shared
    # storage key with conflicting source symbols or names is not safe to merge.
    unique_pairs = futures.drop_duplicates(["SYMBOL", "EXCHANGE"])
    if len(unique_pairs) != len(futures):
        inconsistent = futures.groupby(["SYMBOL", "EXCHANGE"]).agg(
            raw_count=("SYMBOL_RAW", "nunique"), name_count=("NAME", "nunique")
        )
        conflicts = inconsistent[(inconsistent.raw_count > 1) | (inconsistent.name_count > 1)]
        if not conflicts.empty:
            raise ValueError(f"같은 SYMBOL/EXCHANGE에 서로 다른 상품이 지정됨: {conflicts}")
        LOGGER.warning("동일 SYMBOL/EXCHANGE 메타데이터 중복 제거 | duplicate_rows=%d", len(futures) - len(unique_pairs))
    futures = unique_pairs.reset_index(drop=True)

    duplicated_storage = futures[futures["storage_symbol"].duplicated(keep=False)]
    if not duplicated_storage.empty:
        raise ValueError(f"저장 symbol이 유일하지 않습니다:\n{duplicated_storage}")

    futures["SYMBOL_RAW"] = futures["SYMBOL_RAW"].str.upper()
    # TradingView continuous front-month futures use the ``1!`` suffix. Keep
    # this query-only value separate from SYMBOL/storage_symbol so the suffix
    # never reaches DuckDB or its primary key.
    futures["tradingview_symbol"] = futures["SYMBOL_RAW"].map(
        lambda value: value if value.endswith("1!") else f"{value}1!"
    )
    return futures


def _offset_label_from_hhmm(value: str) -> str:
    sign = "+" if value.startswith("+") else "-"
    hours, minutes = int(value[1:3]), int(value[3:5])
    if minutes == 0:
        return f"UTC{sign}{hours}"
    return f"UTC{sign}{hours}:{minutes:02d}"


def transform_commodity_futures_data(
    data: pd.DataFrame,
    symbol_info: pd.DataFrame,
) -> pd.DataFrame:
    """Convert TradingView OHLCV into commodity-table rows with venue clocks."""
    if data.empty:
        raise ValueError("TradingView에서 Commodity Futures 데이터가 반환되지 않았습니다.")
    if not isinstance(data.columns, pd.MultiIndex):
        raise TypeError("TradingView 결과는 (storage_symbol, OHLCV field) MultiIndex여야 합니다.")

    required_fields = {"open", "high", "low", "close", "volume"}
    data = data.copy()
    data.columns = pd.MultiIndex.from_tuples(
        [(str(symbol).strip().upper(), str(field).strip().lower()) for symbol, field in data.columns],
        names=["storage_symbol", "field"],
    )
    available = set(data.columns.get_level_values("field"))
    if required_fields - available:
        raise ValueError(f"필수 OHLCV 필드 누락: {sorted(required_fields - available)}")

    info = symbol_info.set_index("storage_symbol")
    received = set(data.columns.get_level_values("storage_symbol"))
    unknown = received - set(info.index)
    if unknown:
        raise ValueError(f"메타데이터에 없는 TradingView series key: {sorted(unknown)}")

    data.index = pd.to_datetime(data.index, errors="raise")
    data.index.name = "bar_timestamp_utc"
    long_df = data.stack(level="storage_symbol", future_stack=True).reset_index()
    long_df["storage_symbol"] = long_df["storage_symbol"].astype("string").str.upper()

    long_df["exchange"] = long_df["storage_symbol"].map(info["EXCHANGE"])
    long_df["country"] = long_df["storage_symbol"].map(info["COUNTRY"])
    long_df["symbol"] = long_df["storage_symbol"]
    long_df["base_date"] = pd.Series(index=long_df.index, dtype="object")
    long_df["time"] = pd.Series(index=long_df.index, dtype="object")
    long_df["time_zone"] = pd.NA

    # Convert timestamps per venue in vectorized batches; the raw downloader
    # runs with TZ=UTC, so these naive timestamps are unambiguously UTC.
    for exchange, row_indices in long_df.groupby("exchange", sort=False).groups.items():
        zone_name, close_text = EXCHANGE_CLOCKS[str(exchange)]
        zone = ZoneInfo(zone_name)
        utc_values = pd.to_datetime(
            long_df.loc[row_indices, "bar_timestamp_utc"], errors="raise", utc=True
        )
        local_values = utc_values.dt.tz_convert(zone)
        local_dates = local_values.dt.date
        date_labels = pd.Series(local_dates.astype(str), index=row_indices)
        unique_dates = pd.Index(date_labels.unique())
        close_naive = pd.to_datetime(unique_dates + f" {close_text}", errors="raise")
        close_local = close_naive.tz_localize(zone)
        offset_map = {
            day: _offset_label_from_hhmm(offset)
            for day, offset in zip(unique_dates, close_local.strftime("%z"))
        }
        offsets = date_labels.map(offset_map)
        long_df.loc[row_indices, "base_date"] = local_dates
        long_df.loc[row_indices, "time"] = pd.to_datetime(close_text).time()
        long_df.loc[row_indices, "time_zone"] = offsets

    long_df["release_date"] = long_df["base_date"]

    output_columns = [
        "base_date", "release_date", "time", "time_zone", "symbol",
        "exchange", "country", "open", "high", "low", "close", "volume",
    ]
    output = long_df[output_columns].copy()
    output["_source_timestamp_utc"] = long_df["bar_timestamp_utc"].to_numpy()
    for field in ["open", "high", "low", "close", "volume"]:
        output[field] = pd.to_numeric(output[field], errors="coerce")
    output = output.dropna(subset=["open", "high", "low", "close"], how="all")
    keys = ["base_date", "release_date", "time", "time_zone", "symbol"]
    duplicates = output.duplicated(keys, keep=False)
    if duplicates.any():
        # Multiple TradingView bars may normalize to one local trade date.
        # Keep the bar with the latest source timestamp for that exact PK.
        duplicate_count = int(duplicates.sum())
        output = output.sort_values("_source_timestamp_utc").drop_duplicates(keys, keep="last")
        LOGGER.warning(
            "Duplicate normalized daily bars reduced to latest source timestamp | duplicate_rows=%d",
            duplicate_count,
        )
    output = output.drop(columns="_source_timestamp_utc")
    return output.sort_values(["base_date", "symbol"]).reset_index(drop=True)


def collect_commodity_futures_data() -> None:
    """Fetch all futures in metadata, save Parquet, then upsert only that file."""
    LOGGER.info("Starting commodity futures download.")
    symbol_info = get_commodity_futures_info()
    tickers = symbol_info["tradingview_symbol"].tolist()
    exchanges = symbol_info["EXCHANGE"].tolist()
    output_symbols = symbol_info["storage_symbol"].tolist()

    LOGGER.info(
        "Commodity futures targets prepared | unique_contracts=%d | exchanges=%s",
        len(symbol_info), sorted(set(exchanges)),
    )

    # tvDatafeed reconstructs Unix timestamps with datetime.fromtimestamp().
    # Force that conversion to UTC for this standalone job, then restore the
    # caller's process timezone once all bars have been fetched.
    previous_tz = os.environ.get("TZ")
    os.environ["TZ"] = "UTC"
    if hasattr(time, "tzset"):
        time.tzset()
    try:
        data = get_data_from_tradingview(
            tickers=tickers,
            interval=Interval.in_daily,
            exchange=exchanges,
            output_symbols=output_symbols,
            n_bars=N_BARS,
            verbose=VERBOSE,
            num_trials=NUM_TRIALS,
            multi_level_index=True,
            tz_cleansing=False,
        )
    finally:
        if previous_tz is None:
            os.environ.pop("TZ", None)
        else:
            os.environ["TZ"] = previous_tz
        if hasattr(time, "tzset"):
            time.tzset()

    received = set(data.columns.get_level_values(0)) if not data.empty else set()
    missing_symbols = sorted(set(output_symbols) - received)
    if missing_symbols:
        LOGGER.warning("TradingView did not return data for %d contracts: %s", len(missing_symbols), missing_symbols)
    if data.empty:
        raise RuntimeError("TradingView returned no commodity futures; Parquet/DB were not changed.")

    cleaned = transform_commodity_futures_data(data, symbol_info)
    if cleaned.empty:
        raise RuntimeError("No usable OHLC rows; Parquet/DB were not changed.")

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    cleaned.to_parquet(OUTPUT_PATH, index=False)

    if not DATABASE_PATH.is_file():
        raise FileNotFoundError(f"DuckDB not found: {DATABASE_PATH}")
    connection = duckdb.connect(str(DATABASE_PATH))
    try:
        before_count = connection.execute(f"SELECT COUNT(*) FROM {COMMODITY_TABLE}").fetchone()[0]
        connection.execute("BEGIN TRANSACTION")
        try:
            create_commodity_table(connection, [OUTPUT_PATH])
            connection.execute("COMMIT")
        except Exception:
            connection.execute("ROLLBACK")
            raise
        after_count = connection.execute(f"SELECT COUNT(*) FROM {COMMODITY_TABLE}").fetchone()[0]
    finally:
        connection.close()

    LOGGER.info(
        "Commodity futures persisted | parquet=%s | rows=%d | symbols=%d | missing_symbols=%s | db_rows_before=%d | db_rows_after=%d",
        OUTPUT_PATH, len(cleaned), cleaned["symbol"].nunique(), missing_symbols,
        before_count, after_count,
    )


if __name__ == "__main__":
    collect_commodity_futures_data()
