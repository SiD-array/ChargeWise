import { useEffect, useState } from "react";
import { Hero } from "./components/Hero";
import { LearningSection } from "./components/LearningSection";
import { Limitations } from "./components/Limitations";
import { ProblemExplorer } from "./components/ProblemExplorer";
import { ResultsExplorer } from "./components/ResultsExplorer";
import { StrategyPlayground } from "./components/StrategyPlayground";
import { loadDashboardData, type DashboardData } from "./lib/loadData";

export default function App() {
  const [data, setData] = useState<DashboardData | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    loadDashboardData()
      .then((d) => {
        if (!cancelled) setData(d);
      })
      .catch((e: unknown) => {
        if (!cancelled) setError(e instanceof Error ? e.message : String(e));
      });
    return () => {
      cancelled = true;
    };
  }, []);

  if (error) {
    return (
      <main className="section-pad">
        <h1 className="font-display text-3xl">ChargeWise</h1>
        <p className="mt-4 text-coral">Failed to load dashboard data: {error}</p>
        <p className="mt-2 muted">
          Run <span className="font-mono">python -m chargewise.export_dashboard</span> then rebuild.
        </p>
      </main>
    );
  }

  if (!data) {
    return (
      <main className="section-pad flex min-h-screen items-center">
        <p className="font-display text-xl text-mist">Loading ChargeWise data…</p>
      </main>
    );
  }

  const sampleDay = data.days[0];
  const asapSchedule = data.schedules.asap[0];

  return (
    <div>
      <a
        href="#problem"
        className="sr-only focus:not-sr-only focus:absolute focus:left-4 focus:top-4 focus:z-50 focus:rounded-lg focus:bg-teal focus:px-3 focus:py-2 focus:text-ink-950"
      >
        Skip to content
      </a>
      <nav
        className="fixed left-0 right-0 top-0 z-40 border-b border-mist/10 bg-ink-950/80 backdrop-blur-md"
        aria-label="Primary"
      >
        <div className="mx-auto flex max-w-6xl items-center justify-between gap-4 px-4 py-3 sm:px-6 lg:px-10">
          <a href="#top" className="font-display text-sm font-semibold tracking-wide text-foam">
            ChargeWise
          </a>
          <div className="flex flex-wrap gap-3 text-xs text-mist/80 sm:text-sm">
            <a href="#problem" className="hover:text-teal">
              Problem
            </a>
            <a href="#playground" className="hover:text-teal">
              Playground
            </a>
            <a href="#results" className="hover:text-teal">
              Results
            </a>
            <a href="#learning" className="hover:text-teal">
              Learning
            </a>
            <a href="#limits" className="hover:text-teal">
              Limits
            </a>
          </div>
        </div>
      </nav>

      <div id="top">
        <Hero day={sampleDay} />
        <ProblemExplorer day={sampleDay} config={data.config} demoSchedule={asapSchedule} />
        <StrategyPlayground
          days={data.days}
          schedules={data.schedules}
          metrics={data.metrics.per_day}
          config={data.config}
        />
        <ResultsExplorer metrics={data.metrics} config={data.config} />
        <LearningSection learningCurve={data.learningCurve} config={data.config} />
        <Limitations />
      </div>

      <footer className="border-t border-mist/10 px-4 py-8 text-center text-xs text-mist/50">
        ChargeWise · synthetic evaluation data · MIT license
      </footer>
    </div>
  );
}
