import React, { useState } from "react";
import { ChevronRight } from "lucide-react";
import { MiniLineChart } from "../CandlestickChart";
import { TimeSeriesChart } from "../TimeSeriesChart";
import {
  marketIndices, volatilityIndices, sectorDataByCountry,
  newsFeed, sentimentData, generateOHLC
} from "../../data/mockData";
import { openDetail } from "../../detailNavigation";

const fmt = (v: number | null | undefined, d = 2) => v == null ? '—' : v.toLocaleString('en-US', { minimumFractionDigits: d, maximumFractionDigits: d });

const countries = [
  { id: 'ALL', label: 'All Markets', flag: '🌐', indexCountries: ['US', 'KR', 'JP', 'CN', 'HK', 'DE', 'GB', 'FR'] },
  { id: 'US', label: 'United States', flag: '🇺🇸', indexCountries: ['US'] },
  { id: 'KR', label: 'South Korea', flag: '🇰🇷', indexCountries: ['KR'] },
  { id: 'JP', label: 'Japan', flag: '🇯🇵', indexCountries: ['JP'] },
  { id: 'CN', label: 'Greater China', flag: '🇨🇳', indexCountries: ['CN', 'HK'] },
] as const;

function FearGreedBar({ value, label }: { value: number; label: string }) {
  const position = Math.max(0, Math.min(100, value));
  return <div className="w-full py-3" role="img" aria-label={`CNN Fear and Greed Index: ${fmt(value, 0)}, ${label}`}>
    <div className="flex items-end justify-between gap-3">
      <div><div className="text-4xl font-bold tracking-tight tabular-nums text-foreground">{fmt(value, 0)}</div><div className="mt-1 text-sm font-semibold text-primary">{label}</div></div>
      <div className="pb-1 text-right text-xs text-muted-foreground">CNN Fear &amp; Greed<br/>Index</div>
    </div>
    <div className="mt-5 flex items-center gap-3" aria-hidden="true">
      <span className="text-xs font-medium text-muted-foreground">0</span>
      <div className="relative h-3 flex-1 rounded-full bg-gradient-to-r from-red-500 via-orange-400 via-yellow-300 to-green-500">
        <span className="absolute left-0 top-1/2 h-5 w-5 -translate-x-1/2 -translate-y-1/2 rounded-full border-[3px] border-white bg-slate-900 shadow-md dark:border-card dark:bg-white" style={{ left: `${position}%` }} />
      </div>
      <span className="text-xs font-medium text-muted-foreground">100</span>
    </div>
    <div className="mt-2 flex justify-between px-5 text-[11px] font-medium text-muted-foreground"><span>Extreme fear</span><span>Neutral</span><span>Extreme greed</span></div>
  </div>;
}

export function MarketTab() {
  const [country, setCountry] = useState<string>('ALL');
  const [selectedIdx, setSelectedIdx] = useState(marketIndices[0]);
  const countryConfig = countries.find(item => item.id === country) ?? countries[0];
  const filteredIndices = marketIndices.filter(index => countryConfig.indexCountries.includes(index.country as never));
  const sectors = sectorDataByCountry[country] ?? [];
  const featuredVolatility = volatilityIndices.filter(index => ['vix', 'vkospi', 'move'].includes(index.id));
  const selectCountry = (next: typeof countries[number]) => {
    setCountry(next.id);
    const first = marketIndices.find(index => next.indexCountries.includes(index.country as never));
    if (first) setSelectedIdx(first);
  };
  const ohlcData = (selectedIdx as any).ohlc?.length ? (selectedIdx as any).ohlc : generateOHLC(selectedIdx.value * 0.92, 60, selectedIdx.value * 0.01);

  return (
    <div className="mx-auto max-w-screen-2xl space-y-4 p-4 sm:p-6">
      <div className="bg-card border border-border rounded p-1 flex gap-1 overflow-x-auto">
        {countries.map(item => <button key={item.id} onClick={() => selectCountry(item)} className={`px-4 py-2 rounded text-xs font-semibold whitespace-nowrap transition-colors ${country === item.id ? 'bg-primary text-primary-foreground shadow-sm' : 'text-muted-foreground hover:bg-secondary hover:text-foreground'}`}>
          <span className="mr-1.5">{item.flag}</span>{item.label}
        </button>)}
      </div>
      <div className="grid grid-cols-1 gap-5 xl:grid-cols-3">

        {/* Main market view and sentiment sections */}
        <div className="space-y-6 xl:col-span-2">
          {/* Index list */}
          <section>
          <div className="mb-3">
            <h3 className="text-lg font-bold tracking-tight text-foreground sm:text-xl">Index Performance</h3>
            <p className="mt-1 text-sm text-muted-foreground">Major benchmarks across the selected markets</p>
          </div>
          <div className="bg-card border border-border rounded overflow-hidden">
            <div className="max-h-[443px] overflow-auto">
              <table className="w-full text-xs">
                <thead className="sticky top-0 z-10 bg-secondary">
                  <tr>
                    {['Index', 'Price', 'Change', 'Change%', '52W High', '52W Low', 'Volume', 'Chart'].map(h => (
                      <th key={h} className="text-left px-3 py-2 text-muted-foreground font-semibold whitespace-nowrap">{h}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {filteredIndices.map(idx => {
                    const up = idx.changePct >= 0;
                    const selected = idx.id === selectedIdx.id;
                    return (
                      <tr
                        key={idx.id}
                        onClick={() => setSelectedIdx(idx)}
                        className={`border-t border-border cursor-pointer transition-colors ${selected ? 'bg-accent' : 'hover:bg-secondary'}`}
                      >
                        <td className="px-3 py-1.5 font-semibold text-foreground whitespace-nowrap">
                          <span className="mr-1">{idx.flag}</span>{idx.name}
                        </td>
                        <td className="px-3 py-1.5 font-mono text-foreground">{fmt(idx.value)}</td>
                        <td className={`px-3 py-1.5 font-mono ${up ? 'text-up' : 'text-down'}`}>
                          {up ? '+' : ''}{fmt(idx.change)}
                        </td>
                        <td className={`px-3 py-1.5 font-mono font-semibold ${up ? 'text-up' : 'text-down'}`}>
                          {up ? '+' : ''}{fmt(idx.changePct)}%
                        </td>
                        <td className="px-3 py-1.5 font-mono text-muted-foreground">{fmt(idx.high)}</td>
                        <td className="px-3 py-1.5 font-mono text-muted-foreground">{fmt(idx.low)}</td>
                        <td className="px-3 py-1.5 text-muted-foreground">{idx.volume}</td>
                        <td className="px-3 py-1.5">
                          <MiniLineChart data={idx.trend} width={60} height={22} color={up ? '#16A34A' : '#DC2626'} fill={false} />
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </div>
          </section>

          {/* Candlestick Chart */}
          <section className="bg-card border border-border rounded p-4 sm:p-5">
            <div className="flex items-center justify-between mb-2">
              <div>
                <span className="text-sm font-bold text-foreground">{selectedIdx.flag} {selectedIdx.name}</span>
                <span className="ml-2 font-mono text-sm font-bold text-foreground">{fmt(selectedIdx.value)}</span>
                <span className={`ml-2 text-xs font-mono ${selectedIdx.changePct >= 0 ? 'text-up' : 'text-down'}`}>
                  {selectedIdx.changePct >= 0 ? '+' : ''}{fmt(selectedIdx.changePct)}%
                </span>
              </div>
              <div className="text-[10px] text-muted-foreground bg-accent px-2 py-0.5 rounded">
                TradingView Lightweight Charts · Scroll to zoom
              </div>
            </div>
            <TimeSeriesChart key={selectedIdx.id} data={ohlcData} height={480} initialMode="candle" initialMonths={3}/>
          </section>

          {/* Country sector board */}
          {country !== 'ALL' && <div className="bg-card border border-border rounded overflow-hidden">
            <div className="px-3 py-2.5 border-b border-border flex items-center justify-between">
              <div><div className="text-xs font-bold text-foreground">{countryConfig.flag} {countryConfig.label} Sector Performance</div><div className="text-[10px] text-muted-foreground mt-0.5">Select a sector for price history and detailed statistics</div></div>
              <span className="text-[10px] font-mono text-muted-foreground">{sectors.length} SECTORS</span>
            </div>
            <div className="max-h-[443px] overflow-auto">
              <table className="w-full text-[11px]">
                <thead className="sticky top-0 z-10 bg-secondary text-muted-foreground"><tr><th className="text-left px-3 py-2">Sector</th><th className="text-right px-3 py-2">Last</th><th className="text-right px-3 py-2">Change</th><th className="text-right px-3 py-2">Change %</th><th className="text-right px-3 py-2">Range</th><th className="px-3 py-2"></th></tr></thead>
                <tbody>{sectors.map((sector: any) => {
                  const up = (sector.changePct ?? 0) >= 0;
                  return <tr key={sector.id ?? sector.name} onClick={() => openDetail('sector', sector.id)} className="border-t border-border cursor-pointer hover:bg-accent transition-colors">
                    <td className="px-3 py-2"><div className="font-semibold text-foreground">{sector.name}</div><div className="text-[9px] text-muted-foreground">{sector.symbol ?? sector.category ?? 'Sector index'}</div></td>
                    <td className="px-3 py-2 text-right font-mono">{fmt(sector.value)}</td>
                    <td className={`px-3 py-2 text-right font-mono ${up ? 'text-up' : 'text-down'}`}>{sector.change != null && up ? '+' : ''}{fmt(sector.change)}</td>
                    <td className={`px-3 py-2 text-right font-mono font-semibold ${up ? 'text-up' : 'text-down'}`}>{up ? '+' : ''}{fmt(sector.changePct)}%</td>
                    <td className="px-3 py-2 text-right font-mono text-muted-foreground">{fmt(sector.low)} – {fmt(sector.high)}</td>
                    <td className="px-3 py-2 text-muted-foreground"><ChevronRight size={13}/></td>
                  </tr>;
                })}</tbody>
              </table>
              {!sectors.length && <div className="p-8 text-center text-xs text-muted-foreground">No sector series available for this market.</div>}
            </div>
          </div>}

          <div className="space-y-6">
            <section>
              <div className="mb-3">
                <h3 className="text-lg font-bold tracking-tight text-foreground sm:text-xl">Volatility</h3>
                <p className="mt-1 text-sm text-muted-foreground">Key equity and bond-market risk gauges</p>
              </div>
              <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-3">
                {featuredVolatility.map(v => {
                  const up = v.change >= 0;
                  const color = up ? '#DC2626' : '#16A34A';
                  return <button key={v.id} onClick={() => openDetail('volatility', v.id)} className="rounded-2xl border border-border bg-card p-4 text-left shadow-sm transition-all hover:-translate-y-0.5 hover:shadow-md sm:p-5">
                    <div className="flex items-start justify-between gap-2"><div><div className="text-sm font-bold text-foreground">{v.name}</div><div className="mt-1 text-xs text-muted-foreground">{v.desc}</div></div><ChevronRight size={15} className="mt-0.5 text-muted-foreground"/></div>
                    <div className="mt-4 flex items-baseline justify-between gap-2"><span className="text-2xl font-bold tracking-tight tabular-nums text-foreground">{fmt(v.value)}</span><span className={`text-xs font-semibold tabular-nums ${up ? 'text-down' : 'text-up'}`}>{up ? '+' : ''}{fmt(v.change)} ({up ? '+' : ''}{fmt(v.changePct)}%)</span></div>
                    <div className="mt-3"><MiniLineChart data={v.trend} width={300} height={64} color={color} fill={false}/></div>
                    <div className="mt-2 flex justify-between text-[11px] text-muted-foreground"><span>30-day trend</span><span>Range {fmt(v.low)}–{fmt(v.high)}</span></div>
                  </button>;
                })}
              </div>

              <div className="mt-5">
                <h4 className="mb-2 text-sm font-bold tracking-tight text-foreground">Volatility Index List</h4>
                <div className="overflow-hidden rounded-2xl border border-border bg-card shadow-sm">
                  {volatilityIndices.map(v => {
                    const up = v.change >= 0;
                    const lvl = v.value < 15 ? 'Low' : v.value < 25 ? 'Moderate' : 'High';
                    const lvlColor = v.value < 15 ? 'text-up' : v.value < 25 ? 'text-yellow-500' : 'text-down';
                    return <button key={v.id} onClick={() => openDetail('volatility', v.id)} className="flex w-full items-center justify-between gap-3 border-b border-border px-4 py-3.5 text-left last:border-0 hover:bg-accent sm:px-5">
                      <span className="min-w-0"><span className="flex items-center gap-2 text-sm font-semibold text-foreground">{v.name}<span className={`rounded px-1.5 py-0.5 text-[9px] ${(v as any).asOf ? 'bg-green-500/10 text-up' : 'bg-secondary text-muted-foreground'}`}>{(v as any).asOf ? 'DB' : 'SAMPLE'}</span></span><span className="mt-1 block text-xs text-muted-foreground">{v.desc}</span></span>
                      <span className="shrink-0 text-right"><span className={`block font-mono text-sm font-bold ${lvlColor}`}>{fmt(v.value)}</span><span className={`mt-1 block text-xs font-mono ${up ? 'text-up' : 'text-down'}`}>{up ? '+' : ''}{fmt(v.change)} <span className={lvlColor}>· {lvl}</span></span></span>
                    </button>;
                  })}
                </div>
              </div>
            </section>

            <section>
              <div className="mb-3">
                <h3 className="text-lg font-bold tracking-tight text-foreground sm:text-xl">Investor Sentiment</h3>
                <p className="mt-1 text-sm text-muted-foreground">Fear, greed, and positioning indicators</p>
              </div>
              <div className="grid grid-cols-1 gap-4 xl:grid-cols-[1.1fr_0.9fr]">
                <div onClick={() => openDetail('sentiment', 'fear-greed')} className="cursor-pointer rounded-2xl border border-border bg-card p-4 shadow-sm transition-colors hover:bg-accent sm:p-5" role="button" tabIndex={0}>
                  {sentimentData.fng.connected !== false ? <FearGreedBar value={sentimentData.fng.value ?? 0} label={sentimentData.fng.label}/> : <div className="py-8 text-sm text-muted-foreground">Fear &amp; Greed data unavailable</div>}
                </div>
                <div className="rounded-2xl border border-border bg-card p-4 shadow-sm sm:p-5">
                  <button onClick={() => openDetail('sentiment', 'aaii')} className="w-full rounded-xl p-2 text-left transition-colors hover:bg-accent">
                    <span className="mb-3 flex items-center justify-between text-sm font-bold text-foreground">AAII Sentiment Survey<ChevronRight size={14} className="text-muted-foreground"/></span>
                    <span className="flex gap-2 text-xs">
                      <span className="flex-1 text-center"><span className="block font-mono font-bold text-up">{fmt(sentimentData.aaii.bullish, 1)}%</span><span className="mt-1 block text-muted-foreground">Bullish</span></span>
                      <span className="flex-1 text-center"><span className="block font-mono font-bold text-foreground">{fmt(sentimentData.aaii.neutral, 1)}%</span><span className="mt-1 block text-muted-foreground">Neutral</span></span>
                      <span className="flex-1 text-center"><span className="block font-mono font-bold text-down">{fmt(sentimentData.aaii.bearish, 1)}%</span><span className="mt-1 block text-muted-foreground">Bearish</span></span>
                    </span>
                  </button>
                  <div className="mt-3 grid grid-cols-2 gap-3 border-t border-border pt-3">
                    <button onClick={() => openDetail('sentiment', 'naaim')} className="rounded-xl p-2 text-left hover:bg-accent"><span className="block text-xs text-muted-foreground">NAAIM Exposure</span><span className="mt-1 block font-mono text-base font-bold text-foreground">{fmt(sentimentData.naaim.value, 1)}</span></button>
                    <div className="rounded-xl p-2 text-right"><span className="block text-xs text-muted-foreground">Put / Call Ratio</span><span className="mt-1 block font-mono text-base font-bold text-foreground">{fmt(sentimentData.putcall.value, 2)}</span>{sentimentData.putcall.connected === false && <span className="text-[9px] text-muted-foreground">Not in database</span>}</div>
                  </div>
                </div>
              </div>
            </section>
          </div>
        </div>

        {/* Right rail: news only */}
        <aside className="xl:col-span-1">
          <section>
            <div className="mb-3">
              <h3 className="text-lg font-bold tracking-tight text-foreground">Latest News</h3>
              <p className="mt-1 text-sm text-muted-foreground">Headlines and market context</p>
            </div>
            <div className="space-y-3">
              {newsFeed.map(n => (
                <article key={n.id} className="rounded-2xl border border-border bg-card p-4 shadow-sm transition-all hover:-translate-y-0.5 hover:shadow-md sm:p-5">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="rounded-full bg-secondary px-2.5 py-1 text-xs font-semibold text-foreground">{n.source}</span>
                    <span className="text-xs font-mono text-muted-foreground">{n.time}</span>
                    <span className={`ml-auto rounded-full px-2.5 py-1 text-[11px] font-semibold ${
                      n.sentiment === 'positive' ? 'bg-green-100 text-up dark:bg-green-950/30' :
                      n.sentiment === 'negative' ? 'bg-red-100 text-down dark:bg-red-950/30' :
                      'bg-secondary text-muted-foreground'
                    }`}>{n.tag}</span>
                  </div>
                  <p className="mt-3 text-sm font-semibold leading-6 text-foreground sm:text-base">{n.title}</p>
                </article>
              ))}
            </div>
          </section>
        </aside>
      </div>
    </div>
  );
}
