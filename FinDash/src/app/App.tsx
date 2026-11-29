import React, { Suspense, useState, useEffect } from "react";
import { NavBar, type Tab } from "./components/NavBar";
const MainDashboard = React.lazy(() => import("./components/MainDashboard").then(module => ({ default: module.MainDashboard })));
const MarketTab = React.lazy(() => import("./components/tabs/MarketTab").then(module => ({ default: module.MarketTab })));
const FixedIncomeTab = React.lazy(() => import("./components/tabs/FixedIncomeTab").then(module => ({ default: module.FixedIncomeTab })));
const SupplyChainTab = React.lazy(() => import("./components/tabs/SupplyChainTab").then(module => ({ default: module.SupplyChainTab })));
const MacroEconomicsTab = React.lazy(() => import("./components/tabs/MacroEconomicsTab").then(module => ({ default: module.MacroEconomicsTab })));
const CommoditiesTab = React.lazy(() => import("./components/tabs/CommoditiesTab").then(module => ({ default: module.CommoditiesTab })));
const IndustryTab = React.lazy(() => import("./components/tabs/IndustryTab").then(module => ({ default: module.IndustryTab })));
const AssetAllocationTab = React.lazy(() => import("./components/tabs/AssetAllocationTab").then(module => ({ default: module.AssetAllocationTab })));
const AIResearchTab = React.lazy(() => import("./components/tabs/AIResearchTab").then(module => ({ default: module.AIResearchTab })));
const FedWatchTab = React.lazy(() => import("./components/tabs/FedWatchTab").then(module => ({ default: module.FedWatchTab })));
const ForeignExchangeTab = React.lazy(() => import("./components/tabs/ForeignExchangeTab").then(module => ({ default: module.ForeignExchangeTab })));
const StocksTab = React.lazy(() => import("./components/tabs/StocksTab").then(module => ({ default: module.StocksTab })));
const StructuralBreaksTab = React.lazy(() => import("./components/tabs/StructuralBreaksTab").then(module => ({ default: module.StructuralBreaksTab })));
const FuturesOptionsTab = React.lazy(() => import("./components/tabs/FuturesOptionsTab").then(module => ({ default: module.FuturesOptionsTab })));
import { dashboardConnection, tickerTape } from "./data/mockData";
const DetailPage = React.lazy(() => import("./components/DetailPage").then(module => ({ default: module.DetailPage })));
import { readDetailRoute } from "./detailNavigation";
import { Bell, CalendarDays, Database, Menu, Search } from "lucide-react";

const TAB_LABELS: Record<Tab, string> = {
  home:               'Overview — Global Market Summary',
  market:             'Market — Indices · Sectors · Sentiment',
  'futures-options': 'Futures & Options — Index Derivatives · Put/Call · Futures Curve',
  'foreign-exchange': 'Foreign Exchange — Global Currencies · FX Indices',
  'fixed-income':     'Fixed Income — Yield Curves · Swaps',
  fedwatch:           'FedWatch — FOMC Decision Probabilities',
  stocks:             'Stocks — Prices · Financials · Analyst Ratings',
  'supply-chain':     'Supply Chain — Freight Indices · Ports',
  macro:              'Macro Economics — Economic Indicators',
  commodities:        'Commodities — Raw Materials & Goods',
  industry:           'Industry — Semiconductors · Real Estate · Energy',
  'asset-allocation': 'Asset Allocation — Portfolio Optimization',
  'structural-breaks': 'Structural Breaks — Regime Detection · Model Ensemble',
  'ai-research':      'AI Research — Financial Data Agent',
};

const PAGE_INTRO: Record<Tab, { eyebrow: string; title: string; description: string }> = {
  home: { eyebrow: 'MARKET OVERVIEW', title: 'Global markets, at a glance', description: 'A clear view of the indices, benchmarks, and signals shaping today’s markets.' },
  market: { eyebrow: 'MARKET INTELLIGENCE', title: 'Markets', description: 'Track global indices, sector performance, volatility, and investor sentiment.' },
  'futures-options': { eyebrow: 'DERIVATIVES', title: 'Futures & Options', description: 'Read index options sentiment and futures term structure at a glance.' },
  'foreign-exchange': { eyebrow: 'CURRENCY MARKETS', title: 'Foreign Exchange', description: 'Explore currency performance, cross rates, and global FX trends.' },
  'fixed-income': { eyebrow: 'RATES & CREDIT', title: 'Fixed Income', description: 'Compare yield curves, sovereign rates, and swap-market pricing.' },
  fedwatch: { eyebrow: 'MONETARY POLICY', title: 'FedWatch', description: 'See how futures markets price upcoming Federal Reserve decisions.' },
  stocks: { eyebrow: 'EQUITY RESEARCH', title: 'Stocks', description: 'Explore company prices, financial statements, valuation, and analyst views.' },
  'supply-chain': { eyebrow: 'GLOBAL LOGISTICS', title: 'Supply Chain', description: 'Monitor freight, shipping, and logistics signals across key routes.' },
  macro: { eyebrow: 'ECONOMIC LANDSCAPE', title: 'Macro Economics', description: 'Follow the indicators and country-level trends behind the global cycle.' },
  commodities: { eyebrow: 'REAL ASSETS', title: 'Commodities', description: 'Track raw materials, futures markets, and cross-commodity performance.' },
  industry: { eyebrow: 'SECTOR INTELLIGENCE', title: 'Industry', description: 'Compare sector momentum and the forces driving industry performance.' },
  'asset-allocation': { eyebrow: 'PORTFOLIO CONSTRUCTION', title: 'Asset Allocation', description: 'Build and compare allocations using risk, return, and diversification signals.' },
  'structural-breaks': { eyebrow: 'REGIME DIAGNOSTICS', title: 'Structural Breaks', description: 'Assess market regimes with statistical, technical, and model-based signals.' },
  'ai-research': { eyebrow: 'RESEARCH WORKSPACE', title: 'AI Research', description: 'Work with specialist agents to explore FinDash data and develop a market view.' },
};

function PageIntro({ tab }: { tab: Tab }) {
  const intro = PAGE_INTRO[tab];
  return <section className="mx-auto flex max-w-screen-2xl items-end justify-between gap-6 px-4 pb-1 pt-7 sm:px-6 sm:pt-9">
    <div>
      <p className="text-xs font-bold uppercase tracking-[0.16em] text-primary">{intro.eyebrow}</p>
      <h2 className="mt-2 text-3xl font-bold leading-tight tracking-[-0.035em] text-foreground sm:text-4xl">{intro.title}</h2>
      <p className="mt-2 max-w-3xl text-sm leading-6 text-muted-foreground sm:text-base">{intro.description}</p>
    </div>
    <div className="hidden shrink-0 rounded-full border border-border bg-card px-3.5 py-2 text-xs font-semibold text-muted-foreground shadow-sm lg:block">FinDash · {intro.eyebrow.toLowerCase()}</div>
  </section>;
}

function TickerBar() {
  const doubled = [...tickerTape, ...tickerTape];

  return (
    <div className="bg-primary text-primary-foreground overflow-hidden h-8 flex items-center text-[11px] tabular-nums border-b border-white/10">
      <div
        className="whitespace-nowrap flex gap-7 animate-marquee hover:[animation-play-state:paused]"
        style={{ animation: 'marquee 125s linear infinite' }}
      >
        {doubled.map((item, i) => {
          const isNeg = item.changePct != null && item.changePct < 0;
          const isPos = item.changePct != null && item.changePct > 0;
          const color = isNeg ? '#FCA5A5' : isPos ? '#86EFAC' : item.connected ? 'inherit' : '#BFDBFE';
          const value = item.value == null ? 'N/A' : item.value.toLocaleString('en-US', { maximumFractionDigits: item.category === 'Rates' ? 3 : 2 });
          const change = item.changePct == null ? '' : `  ${item.changePct >= 0 ? '+' : ''}${item.changePct.toFixed(2)}%`;
          return (
            <span key={`${item.id}-${i}`} style={{ color }} className="inline-flex items-center gap-1.5">
              <span className="text-[8px] tracking-wide text-blue-200/70">{item.category.toUpperCase()}</span>
              <span className="font-semibold">{item.name}</span>
              <span>{value}{change}</span>
            </span>
          );
        })}
      </div>
      <style>{`
        @keyframes marquee {
          0% { transform: translateX(0); }
          100% { transform: translateX(-50%); }
        }
      `}</style>
    </div>
  );
}

export default function App() {
  const [activeTab, setActiveTab] = useState<Tab>('home');
  const [isDark, setIsDark] = useState(false);
  const [detail, setDetail] = useState(readDetailRoute());
  const [mobileNavOpen, setMobileNavOpen] = useState(false);

  useEffect(() => {
    const saved = localStorage.getItem('findash-theme');
    if (saved === 'dark') {
      setIsDark(true);
      document.documentElement.classList.add('dark');
    }
  }, []);

  useEffect(() => {
    const onHashChange = () => setDetail(readDetailRoute());
    window.addEventListener('hashchange', onHashChange);
    return () => window.removeEventListener('hashchange', onHashChange);
  }, []);

  const toggleDark = () => {
    const next = !isDark;
    setIsDark(next);
    if (next) {
      document.documentElement.classList.add('dark');
      localStorage.setItem('findash-theme', 'dark');
    } else {
      document.documentElement.classList.remove('dark');
      localStorage.setItem('findash-theme', 'light');
    }
  };

  const changeTab = (tab: Tab) => {
    if (window.location.hash) window.location.hash = '';
    setActiveTab(tab);
  };

  const [pageTitle, pageSubtitle] = (detail ? 'Instrument Detail — Historical data & research context' : TAB_LABELS[activeTab]).split(' — ');
  const sectionLabel = activeTab === 'home' || activeTab === 'fedwatch' || activeTab === 'stocks'
    ? 'Dashboard'
    : activeTab === 'asset-allocation' || activeTab === 'structural-breaks' || activeTab === 'ai-research'
      ? 'Tools'
      : 'Research';

  return (
    <div className="flex min-h-screen bg-background text-foreground">
      <NavBar activeTab={activeTab} setActiveTab={changeTab} isDark={isDark} toggleDark={toggleDark} mobileOpen={mobileNavOpen} onMobileClose={() => setMobileNavOpen(false)} />

      <div className="flex min-h-screen min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-30 border-b border-border bg-card/95 backdrop-blur supports-[backdrop-filter]:bg-card/85">
          <div className="flex h-16 items-center gap-3 px-4 sm:px-6">
            <button onClick={() => setMobileNavOpen(true)} className="rounded-lg border border-border p-2 text-muted-foreground hover:bg-secondary hover:text-foreground lg:hidden" aria-label="Open navigation"><Menu size={18} /></button>
            <div className="min-w-0">
              <div className="flex items-center gap-2 text-[10px] font-semibold uppercase tracking-[0.13em] text-muted-foreground"><span>FinDash</span><span>/</span><span>{sectionLabel}</span></div>
              <h1 className="truncate text-base font-semibold leading-6 text-foreground sm:text-lg">{pageTitle}</h1>
            </div>
            <div className="ml-auto flex items-center gap-2">
              <button onClick={() => changeTab('ai-research')} className="hidden h-9 w-52 items-center gap-2 rounded-lg border border-border bg-background px-3 text-left text-xs text-muted-foreground shadow-sm transition-colors hover:bg-secondary md:flex"><Search size={14} /><span className="flex-1">Ask financial data</span><span className="rounded border border-border px-1.5 py-0.5 text-[9px]">AI</span></button>
              <button className="hidden items-center gap-2 rounded-lg border border-border bg-background px-3 py-2 text-[11px] text-muted-foreground shadow-sm xl:flex" aria-label="Current date"><CalendarDays size={14} /><span>{new Date().toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' })}</span></button>
              <button className="relative rounded-lg border border-border bg-background p-2 text-muted-foreground shadow-sm hover:bg-secondary hover:text-foreground" aria-label="Notifications"><Bell size={16} /><span className="absolute right-1.5 top-1.5 h-1.5 w-1.5 rounded-full bg-primary" /></button>
            </div>
          </div>
          <div className="flex min-h-9 items-center justify-between border-t border-border/70 px-4 py-1.5 sm:px-6">
            <p className="truncate text-[11px] text-muted-foreground">{pageSubtitle}</p>
            <div className="ml-4 hidden shrink-0 items-center gap-1.5 text-[10px] font-medium text-muted-foreground sm:flex"><Database size={12} /><span>{dashboardConnection.connected ? 'Live workspace' : 'Demo workspace'}</span></div>
          </div>
        </header>

        <TickerBar />
        <main className="min-h-0 flex-1 overflow-auto">
          {detail ? <Suspense fallback={<div className="p-12 text-center text-sm text-muted-foreground">Loading instrument detail…</div>}><DetailPage kind={detail.kind} id={detail.id} onBack={() => { history.back(); }} onAskAI={(context) => { localStorage.setItem('findash-ai-context', JSON.stringify(context)); window.location.hash = ''; setActiveTab('ai-research'); }} /></Suspense> : <>
          {activeTab !== 'futures-options' && <PageIntro tab={activeTab} />}
          <Suspense fallback={<div className="mx-auto max-w-screen-2xl px-6 py-12 text-center text-sm text-muted-foreground">Loading workspace…</div>}>
          {activeTab === 'home' && <MainDashboard setActiveTab={changeTab} />}
          {activeTab === 'market' && <MarketTab />}
          {activeTab === 'futures-options' && <FuturesOptionsTab />}
          {activeTab === 'foreign-exchange' && <ForeignExchangeTab />}
          {activeTab === 'fixed-income' && <FixedIncomeTab />}
          {activeTab === 'fedwatch' && <FedWatchTab />}
          {activeTab === 'stocks' && <StocksTab />}
          {activeTab === 'supply-chain' && <SupplyChainTab />}
          {activeTab === 'macro' && <MacroEconomicsTab />}
          {activeTab === 'commodities' && <CommoditiesTab />}
          {activeTab === 'industry' && <IndustryTab />}
          {activeTab === 'asset-allocation' && <AssetAllocationTab />}
          {activeTab === 'structural-breaks' && <StructuralBreaksTab />}
          {activeTab === 'ai-research' && <AIResearchTab />}
          </Suspense>
          </>}
        </main>
        <footer className="flex flex-col gap-1 border-t border-border bg-card px-4 py-2.5 text-[10px] text-muted-foreground sm:flex-row sm:items-center sm:justify-between sm:px-6">
          <span>FINDASH · Personal financial intelligence workspace</span>
          <span className="font-mono">{dashboardConnection.connected ? '● DuckDB live' : '○ Demo fallback'} · {dashboardConnection.updatedAt ? new Date(dashboardConnection.updatedAt).toLocaleString() : 'API not connected'} · Not investment advice</span>
        </footer>
      </div>
    </div>
  );
}
