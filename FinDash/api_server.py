#!/usr/bin/env python3
"""Read-only local API for the FinDash frontend."""

from __future__ import annotations

import json
import os
import re
import sys
from datetime import date, datetime, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import duckdb


ROOT = Path(__file__).resolve().parent
PROJECT_ROOT = ROOT.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))
from agent import AgentService
from allocation import AllocationService
from backtest import WalkForwardBacktester

DB_PATH = Path(os.environ.get("FINDASH_DB_PATH", ROOT.parent / "database" / "alternative_data.duckdb"))
COMMODITY_PARQUET = PROJECT_ROOT / "data_warehouse" / "raw" / "commodity" / "index" / "commodity_index.parquet"
HOST = os.environ.get("FINDASH_API_HOST", "127.0.0.1")
PORT = int(os.environ.get("FINDASH_API_PORT", "8787"))
ALLOCATION = AllocationService(DB_PATH)
AGENT = AgentService(finance_db=DB_PATH, allocation_service=ALLOCATION)
BACKTEST = WalkForwardBacktester(DB_PATH)


MARKETS = {
    "SP500": ("sp500", "S&P 500", "US", "🇺🇸"),
    "NASDAQ": ("nasdaq", "NASDAQ", "US", "🇺🇸"),
    "DJI": ("dow", "Dow Jones", "US", "🇺🇸"),
    "KOSPI": ("kospi", "KOSPI", "KR", "🇰🇷"),
    "KOSDAQ": ("kosdaq", "KOSDAQ", "KR", "🇰🇷"),
    "NI225": ("nikkei", "Nikkei 225", "JP", "🇯🇵"),
    "TOPIX": ("topix", "TOPIX", "JP", "🇯🇵"),
    "DAX": ("dax", "DAX", "DE", "🇩🇪"),
    "UKX": ("ftse", "FTSE 100", "GB", "🇬🇧"),
    "CAC": ("cac", "CAC 40", "FR", "🇫🇷"),
    "HSI": ("hsi", "Hang Seng", "HK", "🇭🇰"),
    "CSI300": ("csi300", "CSI 300", "CN", "🇨🇳"),
}

VOLATILITY = {
    "VIX": ("vix", "VIX", "S&P 500 Volatility"),
    "VKOSPI": ("vkospi", "VKOSPI", "KOSPI Volatility"),
    "V2X": ("vstoxx", "VSTOXX", "Euro Stoxx 50 Volatility"),
    "NKVI": ("nkvi", "NKVI", "Nikkei 225 Volatility"),
    "RVX": ("rvx", "RVX", "Russell 2000 Volatility"),
    "MOVE": ("move", "MOVE", "US Bond Market Volatility"),
}

MACRO = {
    "CPIYOY": ("uscpi", "US CPI", "US Consumer Price Index", "%", "inflation"),
    "CPURNSA": ("uscorecpi", "US Core CPI", "US Core CPI", "%", "inflation"),
    "PPIACO": ("usppi", "US PPI", "US Producer Price Index", "%", "inflation"),
    "JPCPIYOY": ("jpcpi", "JP CPI", "Japan CPI", "%", "inflation"),
    "CPICEMU": ("eucpi", "EU CPI", "EU CPI", "%", "inflation"),
    "KRCPIYOY": ("krcpi", "KR CPI", "Korea CPI", "%", "inflation"),
    "NAPMPMI": ("uspmi", "US ISM PMI", "US ISM Manufacturing PMI", "", "pmi"),
    "CPMINDX": ("cnpmi", "CN PMI", "China Manufacturing PMI", "", "pmi"),
}

COMMODITIES = {
    "CL": ("wti", "WTI Crude", "Energy", "USD/bbl"),
    "BRN": ("brent", "Brent Crude", "Energy", "USD/bbl"),
    "NG": ("natgas", "Natural Gas", "Energy", "USD/MMBtu"),
    "GC": ("gold", "Gold", "Precious Metals", "USD/troy oz"),
    "SI": ("silver", "Silver", "Precious Metals", "USD/troy oz"),
    "HG": ("copper", "Copper", "Base Metals", "USD/lb"),
    "LMAHDS03": ("alum", "Aluminium", "Base Metals", "USD/MT"),
    "TIO1": ("iron", "Iron Ore", "Industrial", "USD/MT"),
}

FREIGHT = {
    "BDI": ("bdi", "BDI", "Baltic Dry Index", "Dry Bulk Freight"),
    "SCFI": ("scfi", "SCFI", "Shanghai Containerized Freight Index", "Shanghai Container Freight"),
    "CCFI": ("ccfi", "CCFI", "China Containerized Freight Index", "China Container Freight"),
    "WCI": ("wci", "WCI", "World Container Index (Drewry)", "Global Container Freight ($/FEU)"),
    "FBX": ("fbx", "FBX", "Freightos Baltic Index", "Global Container Freight ($/FEU)"),
    "HARPEX": ("harpex", "HARPEX", "Harper Petersen Charter Rates Index", "Container Charter Rate"),
}

INDUSTRY = {
    "DXI": ("dram", "DRAMExchange Index", "Semiconductors", "Index"),
    "CFMDRAM": ("cfmdram", "CFM DRAM Price Index", "Semiconductors", "Index"),
    "CSUSHPINSA": ("cshome", "CS Home Price Idx", "Real Estate", "Index"),
    "LTC": ("lithi", "Lithium Carbonate", "Materials", "USD/MT"),
    "CO": ("cobalt", "Cobalt", "Materials", "USD/MT"),
}

US_YIELDS = [("USGG1M", "1M"), ("USGG3M", "3M"), ("USGG6M", "6M"), ("USGG12M", "1Y"),
             ("USGG2YR", "2Y"), ("USGG3YR", "3Y"), ("USGG5YR", "5Y"), ("USGG7YR", "7Y"),
             ("USGG10YR", "10Y"), ("USGG20YR", "20Y"), ("USGG30YR", "30Y")]
KR_YIELDS = [("KTB01", "1Y"), ("KTB02", "2Y"), ("KTB03", "3Y"), ("KTB05", "5Y"),
             ("KTB10", "10Y"), ("KTB20", "20Y"), ("KTB30", "30Y"), ("KTB50", "50Y")]

KR_SWAP_TENORS = ["01Y", "02Y", "03Y", "04Y", "05Y", "07Y", "10Y"]
KR_MONEY_MARKET = {
    "CD91": "CD 91D", "CP91": "CP 91D", "KOFR": "KOFR",
    "KDB01": "KDB Bond 1Y", "MSB91": "MSB 91D", "MSB01": "MSB 1Y", "MSB02": "MSB 2Y",
}

SECTORS = {
    "US": {
        "SPX50010": ("Energy", "Energy"), "SPX50015": ("Materials", "Materials"),
        "SPX50020": ("Industrials", "Industrials"), "SPX50025": ("Consumer Discretionary", "Consumer"),
        "SPX50030": ("Consumer Staples", "Consumer"), "SPX50035": ("Health Care", "Health Care"),
        "SPX50040": ("Financials", "Financials"), "SPX50045": ("Information Technology", "Technology"),
        "SPX50050": ("Communication Services", "Communication"), "SPX50055": ("Utilities", "Utilities"),
        "SPX50060": ("Real Estate", "Real Estate"),
    },
    "KR": {
        "KRXSECTOR20": ("Communication Services", "Communication"), "KRXSECTOR18": ("Consumer Discretionary", "Consumer"),
        "KRXSECTOR19": ("Consumer Staples", "Consumer"), "KRXSECTOR6": ("Energy", "Energy"),
        "KRXSECTOR4": ("Financials", "Financials"), "KRXSECTOR3": ("Health Care", "Health Care"),
        "KRXSECTOR1": ("Industrials", "Industrials"), "KRXSECTOR21": ("Information Technology", "Technology"),
        "KRXSECTOR7": ("Materials", "Materials"), "KRXSECTOR22": ("Utilities", "Utilities"),
    },
    "JP": {
        "T17ISO": ("Communication Services", "Communication"), "T17RT": ("Consumer Discretionary", "Consumer"),
        "T17FD": ("Consumer Staples", "Consumer"), "T17ER": ("Energy", "Energy"),
        "T17FIN": ("Financials", "Financials"), "T17PHR": ("Health Care", "Health Care"),
        "T17CWT": ("Industrials", "Industrials"), "T17EAPI": ("Information Technology", "Technology"),
        "T17SNM": ("Materials", "Materials"), "T17RE": ("Real Estate", "Real Estate"),
        "T17EPG": ("Utilities", "Utilities"),
    },
    "CN": {
        "CSI30050": ("Communication Services", "Communication"), "CSI30025": ("Consumer Discretionary", "Consumer"),
        "CSI30030": ("Consumer Staples", "Consumer"), "CSI30010": ("Energy", "Energy"),
        "CSI30040": ("Financials", "Financials"), "CSI30035": ("Health Care", "Health Care"),
        "CSI30020": ("Industrials", "Industrials"), "CSI30045": ("Information Technology", "Technology"),
        "CSI30015": ("Materials", "Materials"), "CSI30060": ("Real Estate", "Real Estate"),
        "CSI30055": ("Utilities", "Utilities"),
    },
}

TICKER_SPECS = [
    ("spx", "SPX", "market.index_data", "SP500", "close", "Equity"),
    ("nasdaq", "NASDAQ", "market.index_data", "NASDAQ", "close", "Equity"),
    ("russell2000", "RUSSELL 2000", "market.index_data", "RUS2000", "close", "Equity"),
    ("soxx", "SOXX", "market.index_data", "SOX", "close", "Equity"),
    ("kospi", "KOSPI", "market.index_data", "KOSPI", "close", "Equity"),
    ("kosdaq", "KOSDAQ", "market.index_data", "KOSDAQ", "close", "Equity"),
    ("nikkei225", "NIKKEI 225", "market.index_data", "NI225", "close", "Equity"),
    ("topix", "TOPIX", "market.index_data", "TOPIX", "close", "Equity"),
    ("csi300", "CSI 300", "market.index_data", "CSI300", "close", "Equity"),
    ("shenzhen", "SHENZHEN", "market.index_data", "SZSE", "close", "Equity"),
    ("hsi", "HSI", "market.index_data", "HSI", "close", "Equity"),
    ("eurostoxx50", "EURO STOXX 50", None, None, None, "Equity"),
    ("vix", "VIX", "market.volatility_data", "VIX", "close", "Volatility"),
    ("vvix", "VVIX", "market.volatility_data", "VVIX", "close", "Volatility"),
    ("skew", "SKEW", "market.volatility_data", "SKEW", "close", "Volatility"),
    ("vkospi", "VKOSPI", "market.volatility_data", "VKOSPI", "close", "Volatility"),
    ("nkvi", "NKVI", "market.volatility_data", "NKVI", "close", "Volatility"),
    ("us3m", "US 3M", None, None, None, "Rates"), ("us2y", "US 2Y", None, None, None, "Rates"),
    ("us10y", "US 10Y", None, None, None, "Rates"),
    ("kr3y", "KR 3Y", "fixed_income.fixed_income_data", "KTB03", "value", "Rates"),
    ("kr10y", "KR 10Y", "fixed_income.fixed_income_data", "KTB10", "value", "Rates"),
    ("wti", "WTI", "industry.index_data", "CL", "value", "Commodity"),
    ("gold", "GOLD", "industry.index_data", "GC", "value", "Commodity"),
    ("silver", "SILVER", "industry.index_data", "SI", "value", "Commodity"),
    ("dxi", "DXI", "industry.index_data", "DXI", "value", "Industry"),
    ("bdi", "BDI", "freight.freight_data", "BDI", "value", "Freight"),
    ("bci", "BCI", "freight.freight_data", "BCI", "value", "Freight"),
    ("bdti", "BDTI", "freight.freight_data", "BDTI", "value", "Freight"),
    ("bhsi", "BHSI", "freight.freight_data", "BHSI", "value", "Freight"),
    ("blng", "BLNG", "freight.freight_data", "BLNG", "value", "Freight"),
    ("blpg", "BLPG", "freight.freight_data", "BLPG", "value", "Freight"),
    ("ccfi", "CCFI", "freight.freight_data", "CCFI", "value", "Freight"),
    ("scfi", "SCFI", "freight.freight_data", "SCFI", "value", "Freight"),
    ("wci", "WCI", "freight.freight_data", "WCI", "value", "Freight"),
    ("bitcoin", "BITCOIN", None, None, None, "Crypto"), ("ethereum", "ETHEREUM", None, None, None, "Crypto"),
    ("dxy", "DOLLAR INDEX", "market.fx_data", "DXY", "close", "FX"),
    ("jxy", "YEN INDEX", "market.fx_data", "JXY", "close", "FX"),
    ("exy", "EURO INDEX", "market.fx_data", "EXY", "close", "FX"),
]

COUNTRY_CODES = {
    "United States": ("US", "🇺🇸"), "South Korea": ("KR", "🇰🇷"), "Korea": ("KR", "🇰🇷"),
    "Japan": ("JP", "🇯🇵"), "China": ("CN", "🇨🇳"), "Hong Kong": ("HK", "🇭🇰"),
    "Germany": ("DE", "🇩🇪"), "France": ("FR", "🇫🇷"), "United Kingdom": ("GB", "🇬🇧"),
    "Euro Area": ("EU", "🇪🇺"), "European Union": ("EU", "🇪🇺"), "India": ("IN", "🇮🇳"),
    "Australia": ("AU", "🇦🇺"), "Canada": ("CA", "🇨🇦"), "Brazil": ("BR", "🇧🇷"),
}


def _slug(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", str(value).lower()).strip("-")


def _metadata_catalog(con, table: str, asset_classes: list[str]) -> dict[str, dict]:
    """Return metadata rows that also have an observable series in the requested table."""
    existing = {row[0].upper(): row[0] for row in con.execute(f"select distinct symbol from {table} where symbol is not null").fetchall()}
    rows = con.execute("""
      select symbol, country, name, category, sub_category, unit, frequency, source, exchange, instrument_type
      from metadata.instrument_master
      where symbol is not null and lower(asset_class) in (select unnest(?))
      order by id
    """, [[value.lower() for value in asset_classes]]).fetchall()
    commodity_futures = "commodity" in {value.lower() for value in asset_classes}
    futures_exchanges: dict[str, set[str]] = {}
    if commodity_futures:
        for row in rows:
            symbol, _, _, _, _, _, _, _, exchange, instrument_type = row
            if str(instrument_type or "").strip().lower() == "futures":
                futures_exchanges.setdefault(str(symbol).upper(), set()).add(str(exchange or "").upper())
    output = {}
    for symbol, country, name, category, sub_category, unit, frequency, source, exchange, instrument_type in rows:
        metadata_symbol = str(symbol).upper()
        stored_symbol = metadata_symbol
        if (commodity_futures
                and str(instrument_type or "").strip().lower() == "futures"
                and len(futures_exchanges.get(metadata_symbol, set())) > 1):
            # market.commodity_data's established PK is (dates, time, tz,
            # symbol), so qualify cross-venue duplicate tickers in the same
            # way as the downloader while retaining the exchange as a field.
            stored_symbol = f"{metadata_symbol}__{str(exchange or '').upper()}"
        actual_symbol = existing.get(stored_symbol)
        if not actual_symbol or actual_symbol in output:
            continue
        code, flag = COUNTRY_CODES.get(country, (str(country or "Global")[:2].upper(), "🌐"))
        output[actual_symbol] = {
            "id": _slug(actual_symbol), "symbol": actual_symbol, "name": name or actual_symbol,
            "country": code, "countryName": country or "Global", "flag": flag,
            "category": category or asset_classes[0].title(), "subCategory": sub_category or "",
            "unit": unit or "", "frequency": frequency or "", "source": source or "",
            "exchange": exchange or "", "instrumentType": instrument_type or "",
        }
    return output


def _catalog_values(con, table: str, asset_classes: list[str], periods: int | None = None) -> list[dict]:
    catalog = _metadata_catalog(con, table, asset_classes)
    values = _values(con, table, {symbol: (meta["id"], meta["name"], meta["category"], meta["unit"]) for symbol, meta in catalog.items()}, periods)
    for item in values:
        meta = next(meta for meta in catalog.values() if meta["id"] == item["id"])
        item.update(meta)
    return values


def _catalog_ohlcv(con, table: str, asset_classes: list[str]) -> list[dict]:
    catalog = _metadata_catalog(con, table, asset_classes)
    values = _ohlcv(con, table, {symbol: (meta["id"], meta["name"], meta["country"], meta["flag"]) for symbol, meta in catalog.items()}, None)
    for item in values:
        meta = next(meta for meta in catalog.values() if meta["id"] == item["id"])
        item.update(meta)
    return values


def _catalog_component_values(con, periods: int | None = None) -> list[dict]:
    catalog = _metadata_catalog(con, "industry.components_data", ["industry"])
    rows = con.execute("""
      with ranked as (
        select symbol, item, base_date, value,
               dense_rank() over (partition by symbol order by base_date desc) rn
        from industry.components_data where symbol in (select unnest(?)) and value is not null
      ) select symbol, item, base_date, value from ranked
        where (? is null or rn <= ?) order by symbol, item, base_date
    """, [list(catalog), periods, periods]).fetchall()
    grouped = {}
    for symbol, item, base_date, value in rows:
        grouped.setdefault(symbol, {}).setdefault(base_date, {})[str(item or "value").lower()] = value
    output = []
    def representative(values):
        for key in ("average", "value", "close", "open"):
            if values.get(key) is not None: return values[key]
        if values.get("high") is not None and values.get("low") is not None: return (values["high"] + values["low"]) / 2
        return next(iter(values.values()), None)
    for symbol, by_date in grouped.items():
        series = [(base_date, representative(values), values) for base_date, values in sorted(by_date.items())]
        series = [row for row in series if row[1] is not None]
        if not series: continue
        meta = catalog[symbol]; value = series[-1][1]; prev = series[-2][1] if len(series) > 1 else value
        latest_fields = series[-1][2]
        output.append({**meta, "value": value, "change": value - prev,
                       "changePct": (value - prev) / prev * 100 if prev else 0,
                       "high": latest_fields.get("high", value), "low": latest_fields.get("low", value),
                       "trend": [{"t": i, "date": row[0], "v": row[1],
                                  "high": row[2].get("high"), "low": row[2].get("low"), "average": row[2].get("average")}
                                 for i, row in enumerate(series)],
                       "asOf": series[-1][0]})
    return output


def _catalog_macro(con) -> list[dict]:
    catalog = _metadata_catalog(con, "macro.macro_data", ["macro"])
    rows = con.execute("""
      with ranked as (
        select *, row_number() over (partition by symbol order by base_date desc, release_date desc, time desc) rn
        from macro.macro_data where symbol in (select unnest(?)) and actual is not null
      ) select symbol, base_date, actual, forecast, previous from ranked order by symbol, base_date
    """, [list(catalog)]).fetchall()
    grouped = {}
    for row in rows: grouped.setdefault(row[0], []).append(row[1:])
    output = []
    for symbol, meta in catalog.items():
        series = grouped.get(symbol, [])
        if not series: continue
        latest = series[-1]; historical_previous = series[-2][1] if len(series) > 1 else latest[1]
        previous = latest[3] if latest[3] is not None else historical_previous
        forecast = latest[2] if latest[2] is not None else previous
        unit_text = str(meta["unit"]).lower()
        scale = 100 if any(token in unit_text for token in ("yoy", "mom", "qoq", "rate", "%")) and abs(latest[1]) <= 1 else 1
        display_unit = "%" if any(token in unit_text for token in ("yoy", "mom", "qoq", "rate", "%")) else meta["unit"]
        output.append({**meta, "desc": meta["name"], "type": str(meta["category"]).lower(), "unit": display_unit,
                       "value": latest[1] * scale, "forecast": forecast * scale, "prev": previous * scale,
                       "period": latest[0].strftime("%b %Y"),
                       "trend": [{"t": i, "date": row[0], "v": row[1] * scale} for i, row in enumerate(series) if row[1] is not None]})
    return output


def _json_default(value):
    if isinstance(value, (date, datetime, time)):
        return value.isoformat()
    raise TypeError(type(value).__name__)


def _ohlcv(con, table: str, mapping: dict, periods: int | None = None) -> list[dict]:
    symbols = list(mapping)
    rows = con.execute(f"""
        with ranked as (
          select *, row_number() over (partition by symbol order by base_date desc, release_date desc, time desc) rn
          from {table} where symbol in (select unnest(?)) and close is not null
        ) select symbol, base_date, open, high, low, close, volume
          from ranked where (? is null or rn <= ?) order by symbol, base_date
    """, [symbols, periods, periods]).fetchall()
    grouped = {}
    for symbol, base_date, op, hi, lo, close, volume in rows:
        grouped.setdefault(symbol, []).append((base_date, op, hi, lo, close, volume))
    result = []
    for symbol, meta in mapping.items():
        series = grouped.get(symbol, [])
        if not series:
            continue
        latest, previous = series[-1], series[-2] if len(series) > 1 else series[-1]
        value, prev = latest[4], previous[4]
        change = value - prev
        item = {"id": meta[0], "name": meta[1], "value": value, "change": change,
                "changePct": change / prev * 100 if prev else 0, "prev": prev,
                "high": latest[2] if latest[2] is not None else value,
                "low": latest[3] if latest[3] is not None else value,
                "volume": f"{latest[5]:,.0f}" if latest[5] is not None else "—",
                "trend": [{"t": i, "date": row[0], "v": row[4]} for i, row in enumerate(series) if row[4] is not None],
                "ohlc": [{"time": row[0], "open": row[1], "high": row[2], "low": row[3], "close": row[4]}
                         for row in series if all(value is not None for value in row[1:5])],
                "asOf": latest[0]}
        if len(meta) >= 3:
            if len(meta) == 4 and len(meta[2]) <= 2:
                item.update(country=meta[2], flag=meta[3])
            else:
                item.update(desc=meta[2])
        result.append(item)
    return result


def _values(con, table: str, mapping: dict, periods: int | None = None) -> list[dict]:
    rows = con.execute(f"""
        with ranked as (
          select *, row_number() over (partition by symbol order by base_date desc, release_date desc, time desc) rn
          from {table} where symbol in (select unnest(?)) and value is not null
        ) select symbol, base_date, value from ranked
          where (? is null or rn <= ?) order by symbol, base_date
    """, [list(mapping), periods, periods]).fetchall()
    grouped = {}
    for symbol, base_date, value in rows:
        grouped.setdefault(symbol, []).append((base_date, value))
    result = []
    for symbol, meta in mapping.items():
        series = grouped.get(symbol, [])
        if not series:
            continue
        value = series[-1][1]
        prev = series[-2][1] if len(series) > 1 else value
        change = value - prev
        item = {"id": meta[0], "name": meta[1], "value": value, "change": change,
                "changePct": change / prev * 100 if prev else 0,
                "high": max(x[1] for x in series), "low": min(x[1] for x in series),
                "trend": [{"t": i, "date": x[0], "v": x[1]} for i, x in enumerate(series)], "asOf": series[-1][0]}
        if len(meta) == 4:
            item.update(category=meta[2], unit=meta[3])
        result.append(item)
    return result


def _macro(con) -> list[dict]:
    rows = con.execute("""
      with ranked as (
        select *, row_number() over (partition by symbol order by base_date desc, release_date desc, time desc) rn
        from macro.macro_data where symbol in (select unnest(?)) and actual is not null
      ) select symbol, base_date, actual, forecast, previous from ranked order by symbol, base_date
    """, [list(MACRO)]).fetchall()
    grouped = {}
    for row in rows:
        grouped.setdefault(row[0], []).append(row[1:])
    out = []
    for symbol, meta in MACRO.items():
        series = grouped.get(symbol, [])
        if not series:
            continue
        latest = series[-1]
        historical_previous = series[-2][1] if len(series) > 1 else latest[1]
        previous = latest[3] if latest[3] is not None else historical_previous
        forecast = latest[2] if latest[2] is not None else previous
        scale = 100 if meta[4] == "inflation" and abs(latest[1]) <= 1 else 1
        out.append({"id": meta[0], "name": meta[1], "desc": meta[2], "unit": meta[3], "type": meta[4],
                    "value": latest[1] * scale, "forecast": forecast * scale, "prev": previous * scale,
                    "period": latest[0].strftime("%b %Y"),
                    "trend": [{"t": i, "date": x[0], "v": x[1] * scale} for i, x in enumerate(series) if x[1] is not None]})
    return out


def _yield_curve(con, mapping) -> list[dict]:
    rows = con.execute("""
      with ranked as (
       select symbol, base_date, value, row_number() over(partition by symbol order by base_date desc, release_date desc, time desc) rn
       from fixed_income.fixed_income_data where symbol in (select unnest(?)) and value is not null
      ) select symbol, base_date, value, rn from ranked order by symbol, base_date
    """, [[x[0] for x in mapping]]).fetchall()
    values = {}
    trends = {}
    for symbol, base_date, value, rank in rows:
        values.setdefault(symbol, {})[rank] = value
        trends.setdefault(symbol, []).append({"date": base_date, "v": value})
    return [{"tenor": tenor, "yield": values[symbol][1], "prev": values[symbol].get(2, values[symbol][1]), "trend": trends[symbol]}
            for symbol, tenor in mapping if symbol in values and 1 in values[symbol]]


def _fixed_income_snapshots(con, symbols: list[str]) -> dict[str, dict]:
    rows = con.execute("""
      with ranked as (
        select symbol, base_date, value,
               row_number() over(partition by symbol order by base_date desc, release_date desc, time desc) rn
        from fixed_income.fixed_income_data
        where symbol in (select unnest(?)) and value is not null
      )
      select symbol, base_date, value, rn from ranked order by symbol, base_date
    """, [symbols]).fetchall()
    output = {}
    for symbol, base_date, value, rank in rows:
        item = output.setdefault(symbol, {"trend": [], "ranked": {}})
        item["trend"].append({"date": base_date, "v": value})
        item["ranked"][rank] = value
    return output


def _kr_swap_rates(con) -> list[dict]:
    symbols = [f"KR{kind}{tenor}" for tenor in KR_SWAP_TENORS for kind in ("IRS", "CRS")]
    values = _fixed_income_snapshots(con, symbols)
    result = []
    for tenor in KR_SWAP_TENORS:
        irs = values.get(f"KRIRS{tenor}"); crs = values.get(f"KRCRS{tenor}")
        if not irs or not crs: continue
        ir, cr = irs["ranked"], crs["ranked"]
        result.append({"tenor": tenor.lstrip("0"), "irs": ir[1], "crs": cr[1],
                       "irsChange": ir[1] - ir.get(2, ir[1]), "crsChange": cr[1] - cr.get(2, cr[1]),
                       "irsTrend": irs["trend"], "crsTrend": crs["trend"]})
    return result


def _kr_money_market(con) -> list[dict]:
    values = _fixed_income_snapshots(con, list(KR_MONEY_MARKET))
    result = []
    for symbol, name in KR_MONEY_MARKET.items():
        item = values.get(symbol)
        if not item: continue
        ranked = item["ranked"]; value = ranked[1]
        result.append({"id": f"kr-money-{symbol.lower()}", "symbol": symbol, "name": name,
                       "value": value, "change": value - ranked.get(2, value), "flag": "🇰🇷",
                       "period": "Latest", "trend": item["trend"], "connected": True})
    return result


def _benchmark_items(con, commodity_source: str) -> list[dict]:
    sources = [
        (_catalog_ohlcv(con, "market.index_data", ["equity"]), {"ACWI", "MSACWIXUSA", "MXEF"}),
        (_catalog_ohlcv(con, "fixed_income.index_data", ["fixed income", "bond"]), {"LEGATRUU", "LEGATRUH"}),
        (_catalog_ohlcv(con, commodity_source, ["commodity"]), {"CRB", "GSCI"}),
    ]
    result = []
    descriptions = {
        "ACWI": "Global developed and emerging equities", "MSACWIXUSA": "Global equities excluding the United States",
        "MXEF": "Emerging-market equities", "LEGATRUU": "Global aggregate bonds · unhedged USD",
        "LEGATRUH": "Global aggregate bonds · hedged USD", "CRB": "Global commodity basket",
        "GSCI": "Production-weighted commodity index",
    }
    flags = {"ACWI": "🌍", "MSACWIXUSA": "🌐", "MXEF": "🌏", "LEGATRUU": "📊", "LEGATRUH": "🛡️", "CRB": "🧱", "GSCI": "⚡"}
    for items, selected in sources:
        for item in items:
            if item["symbol"] not in selected: continue
            candles = item.get("ohlc", [])
            closes = [(str(row["time"]), row["close"]) for row in candles if row.get("close") is not None]
            latest_year = closes[-1][0][:4] if closes else ""
            year_values = [value for day, value in closes if day[:4] == latest_year]
            base = year_values[0] if year_values else item["value"]
            trailing = [value for _, value in closes[-252:]] or [item["value"]]
            item.update(id=f"benchmark-{item['symbol'].lower()}", desc=descriptions[item["symbol"]],
                        flag=flags[item["symbol"]], ytd=(item["value"] / base - 1) * 100 if base else 0,
                        high52w=max(trailing), low52w=min(trailing))
            result.append(item)
    return result


def _sector_data(con) -> dict[str, list[dict]]:
    output = {}
    for country, mapping in SECTORS.items():
        raw_mapping = {symbol: (f"sector-{country.lower()}-{symbol.lower()}", name, category, "Index")
                       for symbol, (name, category) in mapping.items()}
        rows = _ohlcv(con, "market.index_data", raw_mapping, None)
        for row in rows:
            row.update(country=country, symbol=next((s for s, meta in raw_mapping.items() if meta[0] == row["id"]), ""))
        output[country] = rows
    return output


def _sentiment(con) -> dict:
    symbols = ["CNNFNGI", "AAIIBULL", "AAIINEUT", "AAIIBEAR", "NAAIMAVG"]
    rows = con.execute("""
      with ranked as (
        select symbol, base_date, value,
               row_number() over(partition by symbol order by base_date desc, release_date desc, time desc) rn
        from behavior.behavior_data where symbol in (select unnest(?)) and value is not null
      ) select symbol, base_date, value, rn from ranked
    """, [symbols]).fetchall()
    values = {}
    for symbol, base_date, value, rank in rows:
        values.setdefault(symbol, {})[rank] = (value, base_date)
    def latest(symbol, scale=1):
        current = values.get(symbol, {}).get(1)
        previous = values.get(symbol, {}).get(2, current)
        return ((current[0] * scale if current else None), (previous[0] * scale if previous else None),
                (current[1] if current else None))
    def trend(symbol, scale=1):
        return [{"date": row[1], "v": row[0] * scale}
                for _, row in sorted(values.get(symbol, {}).items(), reverse=True)]
    fng, fng_prev, fng_date = latest("CNNFNGI")
    naaim, naaim_prev, naaim_date = latest("NAAIMAVG")
    bull, bull_prev, aaii_date = latest("AAIIBULL", 100)
    neutral, _, _ = latest("AAIINEUT", 100)
    bear, _, _ = latest("AAIIBEAR", 100)
    label = "Unavailable" if fng is None else ("Extreme Fear" if fng < 25 else "Fear" if fng < 45 else "Neutral" if fng < 55 else "Greed" if fng < 75 else "Extreme Greed")
    return {
        "fng": {"value": fng, "prev": fng_prev, "label": label, "asOf": fng_date,
                "trend": trend("CNNFNGI"), "connected": fng is not None},
        "aaii": {"value": bull, "prev": bull_prev, "bullish": bull, "neutral": neutral, "bearish": bear,
                 "trend": trend("AAIIBULL", 100), "asOf": aaii_date,
                 "connected": all(v is not None for v in (bull, neutral, bear))},
        "naaim": {"value": naaim, "prev": naaim_prev, "change": naaim - naaim_prev if naaim is not None and naaim_prev is not None else None,
                  "trend": trend("NAAIMAVG"), "asOf": naaim_date, "connected": naaim is not None},
        "putcall": {"value": None, "connected": False, "reason": "Series not available in DuckDB"},
    }


def _ticker_tape(con) -> list[dict]:
    items = []
    for item_id, name, table, symbol, field, category in TICKER_SPECS:
        item = {"id": item_id, "name": name, "category": category, "value": None,
                "change": None, "changePct": None, "asOf": None, "connected": False}
        if table:
            rows = con.execute(f"""
              select base_date, {field} from {table}
              where symbol = ? and {field} is not null
              order by base_date desc, release_date desc, time desc limit 2
            """, [symbol]).fetchall()
            if rows:
                value = rows[0][1]
                previous = rows[1][1] if len(rows) > 1 else value
                change = value - previous
                item.update(value=value, change=change, changePct=change / previous * 100 if previous else 0,
                            asOf=rows[0][0], connected=True)
        items.append(item)
    return items


def dashboard_payload() -> dict:
    if not DB_PATH.is_file():
        raise FileNotFoundError(f"DuckDB not found: {DB_PATH}")
    con = duckdb.connect(str(DB_PATH), read_only=True)
    try:
        industry = _catalog_values(con, "industry.index_data", ["industry"]) + _catalog_component_values(con)
        freight = _catalog_values(con, "freight.freight_data", ["freight", "supply chain"])
        has_commodity_table = con.execute("select count(*) from information_schema.tables where table_schema='market' and table_name='commodity_data'").fetchone()[0]
        commodity_source = "market.commodity_data" if has_commodity_table else f"read_parquet('{str(COMMODITY_PARQUET).replace(chr(39), chr(39) * 2)}')"
        for item in freight:
            item.update(fullName=item["name"], desc=item["subCategory"] or item["category"])
        return {"source": str(DB_PATH), "updatedAt": datetime.now().isoformat(timespec="seconds"),
                "metadataRows": con.execute("select count(*) from metadata.instrument_master").fetchone()[0],
                "marketIndices": _catalog_ohlcv(con, "market.index_data", ["equity"]),
                "bondIndices": _catalog_ohlcv(con, "fixed_income.index_data", ["fixed income", "bond"]),
                "globalBenchmarks": _benchmark_items(con, commodity_source),
                "volatilityIndices": _catalog_ohlcv(con, "market.volatility_data", ["risk"]),
                "sectorDataByCountry": _sector_data(con), "sentimentData": _sentiment(con),
                "tickerTape": _ticker_tape(con),
                "macroVariables": _catalog_macro(con),
                "commodities": _catalog_ohlcv(con, commodity_source, ["commodity"]),
                "freightIndices": freight, "industryData": industry,
                "yieldCurveUS": _yield_curve(con, US_YIELDS), "yieldCurveKR": _yield_curve(con, KR_YIELDS),
                "krSwapRates": _kr_swap_rates(con), "moneyMarketKR": _kr_money_market(con)}
    finally:
        con.close()


def fx_payload() -> dict:
    con = duckdb.connect(str(DB_PATH), read_only=True)
    try:
        return {"items": _catalog_ohlcv(con, "market.fx_data", ["foreign exchange"]),
                "updatedAt": datetime.now().isoformat(timespec="seconds")}
    finally:
        con.close()


def fedwatch_payload(meeting: str | None = None) -> dict:
    con = duckdb.connect(str(DB_PATH), read_only=True)
    try:
        exists = con.execute("select count(*) from information_schema.tables where table_schema='fed_policy' and table_name='meeting_probabilities'").fetchone()[0]
        if not exists:
            return {"meetings": [], "selectedMeeting": None, "scenarios": [], "series": [], "futures": []}
        meeting_rows = con.execute("""
          with latest as (
            select meeting_date, max(base_date) base_date from fed_policy.meeting_probabilities group by meeting_date
          )
          select p.meeting_date, p.base_date, p.contract_symbol, p.scenario_bp, p.probability,
                 p.implied_rate, p.effective_rate
          from fed_policy.meeting_probabilities p join latest l using(meeting_date, base_date)
          order by p.meeting_date desc, p.scenario_bp
        """).fetchall()
        grouped = {}
        for meeting_date, base_date, contract, scenario, probability, implied, effective in meeting_rows:
            item = grouped.setdefault(meeting_date, {"meetingDate": meeting_date, "asOf": base_date, "contract": contract,
                                                     "impliedRate": implied, "effectiveRate": effective, "scenarios": []})
            item["scenarios"].append({"scenarioBp": scenario, "probability": probability})
        meetings = list(grouped.values())
        selected = next((key for key in grouped if str(key) == str(meeting)), None) if meeting else (meetings[0]["meetingDate"] if meetings else None)
        if selected is None and meetings: selected = meetings[0]["meetingDate"]
        if selected is None: return {"meetings": [], "selectedMeeting": None, "scenarios": [], "series": [], "futures": []}
        scenario_rows = con.execute("""
          select base_date, scenario_bp, probability, futures_price, implied_rate, effective_rate, contract_symbol
          from fed_policy.meeting_probabilities where meeting_date=? order by base_date, scenario_bp
        """, [selected]).fetchall()
        by_date = {}
        contract = None
        for base_date, scenario, probability, price, implied, effective, contract_symbol_value in scenario_rows:
            contract = contract_symbol_value
            row = by_date.setdefault(base_date, {"date": base_date, "futuresPrice": price, "impliedRate": implied, "effectiveRate": effective})
            row[f"p{scenario}"] = probability * 100
        futures_rows = con.execute("""
          select base_date, open, high, low, close from fed_policy.fed_funds_futures
          where symbol=? and base_date <= ? order by base_date
        """, [contract, selected]).fetchall() if contract else []
        return {"meetings": meetings, "selectedMeeting": grouped[selected],
                "scenarios": grouped[selected]["scenarios"], "series": list(by_date.values()),
                "futures": [{"date": row[0], "time": row[0], "open": row[1], "high": row[2], "low": row[3], "close": row[4]} for row in futures_rows],
                "updatedAt": datetime.now().isoformat(timespec="seconds")}
    finally:
        con.close()


class Handler(BaseHTTPRequestHandler):
    def _send(self, status: int, payload: dict):
        body = json.dumps(payload, default=_json_default, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Access-Control-Allow-Origin", "http://localhost:5173")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path
        query = parse_qs(parsed.query)
        try:
            if path == "/api/health":
                self._send(200, {"ok": DB_PATH.is_file(), "database": str(DB_PATH)})
            elif path == "/api/dashboard":
                self._send(200, dashboard_payload())
            elif path == "/api/fx":
                self._send(200, fx_payload())
            elif path == "/api/fedwatch":
                self._send(200, fedwatch_payload((query.get("meeting") or [None])[0]))
            elif path == "/api/agent/status":
                self._send(200, AGENT.status())
            elif path == "/api/agent/events":
                run_id = (query.get("runId") or [""])[0]
                if not run_id:
                    self._send(400, {"error": "runId is required"})
                else:
                    after = int((query.get("after") or ["0"])[0])
                    self._send(200, AGENT.get_run_events(run_id, after))
            elif path == "/api/agent/conversations":
                self._send(200, {"conversations": AGENT.list_conversations()})
            elif path == "/api/allocation/universe":
                self._send(200, {"assets": ALLOCATION.universe()})
            elif path.startswith("/api/agent/conversations/"):
                conversation_id = path.rsplit("/", 1)[-1]
                conversation = AGENT.get_conversation(conversation_id)
                self._send(200 if conversation else 404, conversation or {"error": "Conversation not found"})
            else:
                self._send(404, {"error": "Not found"})
        except Exception as exc:
            self._send(500, {"error": str(exc)})

    def _body(self):
        length = int(self.headers.get("Content-Length", "0"))
        return json.loads(self.rfile.read(length) or b"{}")

    def do_POST(self):
        path = urlparse(self.path).path
        try:
            body = self._body()
            if path == "/api/agent/conversations":
                self._send(201, AGENT.create_conversation(body.get("title", "New research"), body.get("context")))
            elif path == "/api/agent/chat":
                if not body.get("conversationId") or not body.get("message", "").strip():
                    self._send(400, {"error": "conversationId and message are required"})
                    return
                self._send(200, AGENT.chat(body["conversationId"], body["message"].strip(),
                                           body.get("context"), body.get("agentId"), body.get("runId")))
            elif path == "/api/allocation/optimize":
                self._send(200, ALLOCATION.optimize(body))
            elif path == "/api/backtest/walk-forward":
                self._send(200, BACKTEST.run(body))
            else:
                self._send(404, {"error": "Not found"})
        except KeyError as exc:
            self._send(404, {"error": str(exc)})
        except Exception as exc:
            self._send(500, {"error": str(exc)})

    def do_DELETE(self):
        path = urlparse(self.path).path
        if path.startswith("/api/agent/conversations/"):
            deleted = AGENT.delete_conversation(path.rsplit("/", 1)[-1])
            self._send(200 if deleted else 404, {"deleted": deleted})
        else:
            self._send(404, {"error": "Not found"})

    def log_message(self, fmt, *args):
        print(f"[FinDash API] {self.address_string()} {fmt % args}")


if __name__ == "__main__":
    print(f"FinDash API: http://{HOST}:{PORT}")
    print(f"DuckDB (read-only): {DB_PATH}")
    ThreadingHTTPServer((HOST, PORT), Handler).serve_forever()
