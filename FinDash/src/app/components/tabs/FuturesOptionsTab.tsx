import { useMemo, useState } from 'react';
import { Activity, ArrowDownRight, ArrowUpRight, BarChart3, ChevronDown, Info, Layers3 } from 'lucide-react';

type CurvePoint = { label: string; days: number; price: number };
type DerivativeMarket = {
  id: string; name: string; shortName: string; symbol: string; pcr: number;
  pcrChange: number; puts: string; calls: string; spot: number;
  curve: CurvePoint[]; pcrTrend: number[];
};

// Illustrative values only: index options and index futures are not in DuckDB yet.
const markets: DerivativeMarket[] = [
  { id: 'spx', name: 'S&P 500', shortName: 'S&P 500', symbol: 'SPX', pcr: 0.84, pcrChange: -0.06, puts: '1.24M', calls: '1.48M', spot: 7_231.42,
    curve: [{ label: 'Spot', days: 0, price: 7231.42 }, { label: 'Dec', days: 18, price: 7240.5 }, { label: 'Mar', days: 109, price: 7258.25 }, { label: 'Jun', days: 200, price: 7279.75 }, { label: 'Sep', days: 291, price: 7298.0 }],
    pcrTrend: [0.98,0.94,1.01,0.96,0.92,0.88,0.95,0.91,0.89,0.93,0.86,0.9,0.87,0.84,0.9,0.88,0.82,0.86,0.83,0.84] },
  { id: 'ndx', name: 'Nasdaq 100', shortName: 'NASDAQ 100', symbol: 'NDX', pcr: 0.91, pcrChange: 0.03, puts: '482K', calls: '529K', spot: 26_752.66,
    curve: [{ label: 'Spot', days: 0, price: 26752.66 }, { label: 'Dec', days: 18, price: 26789 }, { label: 'Mar', days: 109, price: 26875 }, { label: 'Jun', days: 200, price: 26948 }, { label: 'Sep', days: 291, price: 27032 }],
    pcrTrend: [0.88,0.9,0.94,0.91,0.97,0.93,0.95,0.9,0.94,0.92,0.96,0.93,0.89,0.94,0.91,0.95,0.9,0.93,0.89,0.91] },
  { id: 'kospi200', name: 'KOSPI 200', shortName: 'KOSPI 200', symbol: 'K200', pcr: 1.12, pcrChange: 0.09, puts: '286K', calls: '255K', spot: 730.83,
    curve: [{ label: 'Spot', days: 0, price: 730.83 }, { label: 'Dec', days: 18, price: 729.9 }, { label: 'Mar', days: 109, price: 727.2 }, { label: 'Jun', days: 200, price: 724.6 }, { label: 'Sep', days: 291, price: 722.4 }],
    pcrTrend: [0.94,0.91,0.98,0.96,1.02,0.99,1.04,1.01,1.06,1.03,1.09,1.04,1.12,1.08,1.1,1.14,1.07,1.12,1.09,1.12] },
  { id: 'nikkei', name: 'Nikkei 225', shortName: 'NIKKEI 225', symbol: 'NKY', pcr: 0.78, pcrChange: -0.02, puts: '94K', calls: '121K', spot: 56_436.65,
    curve: [{ label: 'Spot', days: 0, price: 56436.65 }, { label: 'Dec', days: 18, price: 56520 }, { label: 'Mar', days: 109, price: 56740 }, { label: 'Jun', days: 200, price: 57010 }, { label: 'Sep', days: 291, price: 57250 }],
    pcrTrend: [0.9,0.87,0.91,0.88,0.86,0.84,0.89,0.85,0.87,0.83,0.86,0.82,0.84,0.81,0.85,0.83,0.8,0.82,0.79,0.78] },
];

const fmt = (value: number, digits = 2) => value.toLocaleString('en-US', { minimumFractionDigits: digits, maximumFractionDigits: digits });

function Sparkline({ values, color = '#3182f6' }: { values: number[]; color?: string }) {
  const points = values.map((value, index) => `${(index / (values.length - 1)) * 300},${32 - value * 23}`).join(' ');
  return <svg viewBox="0 0 300 40" className="h-10 w-full" role="img" aria-label="Put-call ratio recent trend">
    <polyline points={points} fill="none" stroke={color} strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" />
  </svg>;
}

function FuturesCurve({ market }: { market: DerivativeMarket }) {
  const { points, min, max } = useMemo(() => {
    const prices = market.curve.map(point => point.price);
    const min = Math.min(...prices) * 0.997;
    const max = Math.max(...prices) * 1.003;
    const points = market.curve.map((point, index) => ({
      ...point,
      x: 64 + index * 205,
      y: 222 - ((point.price - min) / Math.max(max - min, 0.001)) * 168,
    }));
    return { points, min, max };
  }, [market]);
  const path = points.map(point => `${point.x},${point.y}`).join(' ');
  const first = market.curve[0].price;
  const last = market.curve[market.curve.length - 1].price;
  const spreadPct = ((last / first) - 1) * 100;
  const contango = spreadPct >= 0;

  return <>
    <div className="mb-1 flex items-start justify-between gap-3">
      <div><p className="text-sm font-semibold">Futures Curve</p><p className="mt-1 text-xs text-muted-foreground">Futures prices by maturity · relative to spot</p></div>
      <span className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1.5 text-xs font-bold ${contango ? 'bg-blue-50 text-blue-700 dark:bg-blue-950/40 dark:text-blue-300' : 'bg-orange-50 text-orange-700 dark:bg-orange-950/40 dark:text-orange-300'}`}>
        <span className={`h-1.5 w-1.5 rounded-full ${contango ? 'bg-blue-500' : 'bg-orange-500'}`} />{contango ? 'Contango' : 'Backwardation'}
      </span>
    </div>
    <div className="mt-4 rounded-xl bg-slate-50/80 p-3 dark:bg-slate-900/50 sm:p-4">
      <svg viewBox="0 0 960 280" preserveAspectRatio="none" className="h-[280px] w-full md:h-[320px] xl:h-[360px]" role="img" aria-label={`${market.name} illustrative futures curve`}>
        {[54, 110, 166, 222].map(y => <line key={y} x1="48" x2="934" y1={y} y2={y} stroke="currentColor" className="text-slate-200 dark:text-slate-700" strokeDasharray="4 7" />)}
        <text x="2" y="58" className="fill-slate-400" fontSize="13">{fmt(max, 0)}</text>
        <text x="2" y="224" className="fill-slate-400" fontSize="13">{fmt(min, 0)}</text>
        <polyline points={path} fill="none" stroke={contango ? '#3182f6' : '#f08c36'} strokeWidth="3" strokeLinecap="round" strokeLinejoin="round" />
        {points.map(point => <g key={point.label}>
          <circle cx={point.x} cy={point.y} r="7" fill="white" stroke={contango ? '#3182f6' : '#f08c36'} strokeWidth="3" />
          <text x={point.x} y="258" textAnchor="middle" className="fill-slate-500" fontSize="14">{point.label}</text>
        </g>)}
      </svg>
    </div>
    <div className="mt-3 flex items-end justify-between gap-3">
      <div><p className="text-xs text-muted-foreground">Spot to Sep spread</p><p className={`mt-1 text-lg font-bold tabular-nums ${contango ? 'text-blue-600 dark:text-blue-400' : 'text-orange-600 dark:text-orange-400'}`}>{spreadPct >= 0 ? '+' : ''}{fmt(spreadPct, 2)}%</p></div>
      <p className="max-w-[280px] text-right text-xs leading-5 text-muted-foreground">{contango ? 'Deferred contracts trade above spot; financing and carry costs may contribute.' : 'Deferred contracts trade below spot, which may reflect near-term supply tightness.'}</p>
    </div>
  </>;
}

export function FuturesOptionsTab() {
  const [selectedId, setSelectedId] = useState(markets[0].id);
  const [showExplanation, setShowExplanation] = useState(false);
  const market = markets.find(item => item.id === selectedId) ?? markets[0];
  const pcrLabel = market.pcr < 0.8 ? 'Call demand leading' : market.pcr > 1.05 ? 'Put demand leading' : 'Neutral range';
  const pcrTone = market.pcr > 1.05 ? 'text-orange-600 dark:text-orange-400' : 'text-blue-600 dark:text-blue-400';
  const pcrColor = market.pcrChange <= 0 ? '#3182f6' : '#f08c36';

  return <div className="mx-auto max-w-screen-2xl space-y-5 p-4 sm:space-y-6 sm:p-6">
    <section className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
      <div><p className="text-xs font-semibold uppercase tracking-[0.14em] text-primary">DERIVATIVES</p><h2 className="mt-1 text-2xl font-bold tracking-tight sm:text-3xl">Futures &amp; Options</h2><p className="mt-2 text-sm text-muted-foreground">Read index options sentiment and futures term structure at a glance.</p></div>
      <div className="flex items-center gap-2 self-start rounded-full border border-amber-200 bg-amber-50 px-3 py-1.5 text-xs font-semibold text-amber-800 dark:border-amber-900 dark:bg-amber-950/40 dark:text-amber-200 sm:self-auto"><span className="h-1.5 w-1.5 rounded-full bg-amber-500" />Sample data</div>
    </section>

    <div className="flex gap-2 overflow-x-auto pb-1" role="tablist" aria-label="Select index">
      {markets.map(item => <button key={item.id} role="tab" aria-selected={item.id === selectedId} onClick={() => setSelectedId(item.id)} className={`shrink-0 rounded-full border px-4 py-2 text-sm font-semibold transition-colors ${item.id === selectedId ? 'border-primary bg-primary text-primary-foreground shadow-sm' : 'border-border bg-card text-muted-foreground hover:bg-secondary hover:text-foreground'}`}>
        <span className="mr-1.5 text-xs opacity-70">{item.symbol}</span>{item.shortName}
      </button>)}
    </div>

    <div className="grid gap-4 xl:grid-cols-[0.92fr_1.08fr]">
      <section className="rounded-2xl border border-border bg-card p-5 shadow-sm sm:p-6">
        <div className="flex items-start justify-between gap-3"><div><p className="text-sm font-semibold">Put / Call Ratio</p><p className="mt-1 text-xs text-muted-foreground">Put volume ÷ call volume · {market.symbol}</p></div><span className="rounded-lg bg-blue-50 p-2 text-blue-600 dark:bg-blue-950/40 dark:text-blue-300"><Activity size={17} /></span></div>
        <div className="mt-5 flex items-end justify-between gap-3"><div><p className="text-4xl font-bold tracking-tight tabular-nums sm:text-5xl">{fmt(market.pcr, 2)}</p><p className={`mt-2 text-sm font-semibold ${pcrTone}`}>{pcrLabel}</p></div><div className="pb-1 text-right"><p className="text-xs text-muted-foreground">Change vs. prior session</p><p className={`mt-1 inline-flex items-center gap-1 text-sm font-semibold tabular-nums ${market.pcrChange < 0 ? 'text-blue-600 dark:text-blue-400' : 'text-orange-600 dark:text-orange-400'}`}>{market.pcrChange < 0 ? <ArrowDownRight size={15} /> : <ArrowUpRight size={15} />}{market.pcrChange > 0 ? '+' : ''}{fmt(market.pcrChange)}</p></div></div>
        <div className="mt-5 flex items-center gap-2" aria-label="Put call ratio scale"><span className="text-[11px] text-muted-foreground">0.5</span><div className="relative h-2 flex-1 rounded-full bg-gradient-to-r from-blue-400 via-slate-200 to-orange-400 dark:via-slate-700"><span className="absolute top-1/2 h-4 w-4 -translate-x-1/2 -translate-y-1/2 rounded-full border-[3px] border-white bg-slate-800 shadow dark:border-card dark:bg-white" style={{ left: `${Math.min(100, Math.max(0, ((market.pcr - 0.5) / 1.0) * 100))}%` }} /></div><span className="text-[11px] text-muted-foreground">1.5</span></div>
        <div className="mt-5 rounded-xl border border-border/70 bg-background/70 p-3"><div className="mb-2 flex items-center justify-between"><span className="text-xs font-medium text-muted-foreground">Last 20 sessions</span><span className="text-[11px] text-muted-foreground">Put / call ratio</span></div><Sparkline values={market.pcrTrend} color={pcrColor} /></div>
        <div className="mt-4 grid grid-cols-2 gap-3"><div className="rounded-xl bg-slate-50 p-3 dark:bg-slate-900/60"><p className="text-xs text-muted-foreground">Put volume</p><p className="mt-1 text-lg font-bold tabular-nums">{market.puts}</p></div><div className="rounded-xl bg-slate-50 p-3 dark:bg-slate-900/60"><p className="text-xs text-muted-foreground">Call volume</p><p className="mt-1 text-lg font-bold tabular-nums">{market.calls}</p></div></div>
      </section>

      <section className="rounded-2xl border border-border bg-card p-5 shadow-sm sm:p-6"><FuturesCurve market={market} /></section>
    </div>

    <div className="grid gap-4 xl:grid-cols-[1.2fr_0.8fr]">
      <section className="overflow-hidden rounded-2xl border border-border bg-card shadow-sm">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-border px-5 py-4"><div><h3 className="text-sm font-semibold">Futures by maturity</h3><p className="mt-1 text-xs text-muted-foreground">{market.name} · Spot reference {fmt(market.spot)}</p></div><span className="inline-flex items-center gap-1 rounded-full bg-secondary px-2.5 py-1 text-xs text-muted-foreground"><Layers3 size={13} /> 4 maturities</span></div>
        <div className="overflow-x-auto"><table className="w-full min-w-[620px] text-sm"><thead className="bg-slate-50 text-xs text-muted-foreground dark:bg-slate-900/60"><tr><th className="px-5 py-3 text-left font-medium">Maturity</th><th className="px-4 py-3 text-right font-medium">Days to expiry</th><th className="px-4 py-3 text-right font-medium">Price</th><th className="px-5 py-3 text-right font-medium">vs. spot</th></tr></thead><tbody>{market.curve.slice(1).map(point => { const basis = ((point.price / market.spot) - 1) * 100; return <tr key={point.label} className="border-t border-border/80"><td className="px-5 py-3.5 font-semibold">{point.label} contract</td><td className="px-4 py-3.5 text-right tabular-nums text-muted-foreground">{point.days} days</td><td className="px-4 py-3.5 text-right font-semibold tabular-nums">{fmt(point.price)}</td><td className={`px-5 py-3.5 text-right font-semibold tabular-nums ${basis >= 0 ? 'text-blue-600 dark:text-blue-400' : 'text-orange-600 dark:text-orange-400'}`}>{basis >= 0 ? '+' : ''}{fmt(basis, 2)}%</td></tr>; })}</tbody></table></div>
      </section>

      <section className="rounded-2xl border border-border bg-card p-5 shadow-sm sm:p-6"><div className="flex items-start gap-3"><span className="rounded-lg bg-primary/10 p-2 text-primary"><BarChart3 size={17} /></span><div><h3 className="text-sm font-semibold">How to read these signals</h3><p className="mt-1 text-xs leading-5 text-muted-foreground">Use multiple signals together; no single metric predicts market direction.</p></div></div>
        <div className="mt-4 space-y-3"><div className="rounded-xl bg-slate-50 p-3.5 dark:bg-slate-900/60"><div className="flex items-center justify-between gap-2"><span className="text-sm font-semibold">Put / Call Ratio</span><span className="rounded-full bg-background px-2 py-1 text-[11px] font-semibold text-muted-foreground">Positioning</span></div><p className="mt-2 text-xs leading-5 text-muted-foreground">Above 1 means put volume is higher than call volume; below 1 means call volume is higher. Hedging activity can also affect the ratio.</p></div><div className="rounded-xl bg-slate-50 p-3.5 dark:bg-slate-900/60"><div className="flex items-center justify-between gap-2"><span className="text-sm font-semibold">Futures curve</span><span className="rounded-full bg-background px-2 py-1 text-[11px] font-semibold text-muted-foreground">Term structure</span></div><p className="mt-2 text-xs leading-5 text-muted-foreground">Higher deferred prices indicate contango; lower deferred prices indicate backwardation. Consider expiry, rates, dividends, and carry costs.</p></div></div>
        <button onClick={() => setShowExplanation(value => !value)} className="mt-4 flex w-full items-center justify-between rounded-lg border border-border px-3 py-2.5 text-left text-xs font-medium text-muted-foreground hover:bg-secondary"><span className="flex items-center gap-2"><Info size={14} /> Data details</span><ChevronDown size={15} className={`transition-transform ${showExplanation ? 'rotate-180' : ''}`} /></button>
        {showExplanation && <p className="mt-2 rounded-lg bg-amber-50 p-3 text-xs leading-5 text-amber-900 dark:bg-amber-950/40 dark:text-amber-100">Index options and index futures are not yet connected to FinDash DuckDB. Derivatives values shown here are illustrative UI samples only and should not be used for investment decisions.</p>}
      </section>
    </div>

    <div className="flex items-start gap-2 rounded-xl border border-border/70 bg-card/60 px-4 py-3 text-xs leading-5 text-muted-foreground"><Info size={14} className="mt-0.5 shrink-0" /><p>Put/call ratios and futures basis vary by market, expiry, and calculation method. Until live feeds are connected, all derivatives values on this page are illustrative samples.</p></div>
  </div>;
}
