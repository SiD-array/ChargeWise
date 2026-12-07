import ReactECharts from "echarts-for-react";
import { useMemo } from "react";
import { winRate } from "../lib/metrics";
import {
  METHOD_COLORS,
  METHOD_LABELS,
  type ConfigData,
  type MetricsData,
} from "../types";

interface Props {
  metrics: MetricsData;
  config: ConfigData;
}

export function ResultsExplorer({ metrics, config }: Props) {
  const methods = config.methods;

  const barOption = useMemo(() => {
    const cats = methods.map((m) => METHOD_LABELS[m] ?? m);
    const means = methods.map((m) => metrics.summary[m].objective.mean);
    return {
      backgroundColor: "transparent",
      grid: { left: 48, right: 16, top: 24, bottom: 48 },
      xAxis: {
        type: "category",
        data: cats,
        axisLabel: { color: "#c5d0db", rotate: 20 },
      },
      yAxis: {
        type: "value",
        name: "Objective $",
        axisLabel: { color: "#c5d0db" },
        splitLine: { lineStyle: { color: "#1c2733" } },
      },
      tooltip: {
        trigger: "axis",
        backgroundColor: "#141c26",
        borderColor: "#1c2733",
        textStyle: { color: "#e8eef4" },
        formatter: (params: { dataIndex: number }[]) => {
          const i = params[0]?.dataIndex ?? 0;
          const m = methods[i];
          const s = metrics.summary[m].objective;
          return `${METHOD_LABELS[m] ?? m}<br/>mean ${s.mean.toFixed(3)}<br/>95% CI [${s.ci95_low.toFixed(3)}, ${s.ci95_high.toFixed(3)}]`;
        },
      },
      series: [
        {
          type: "bar",
          data: means.map((v, i) => ({
            value: Number(v.toFixed(3)),
            itemStyle: { color: METHOD_COLORS[methods[i]] ?? "#2ec4b6" },
          })),
        },
      ],
    };
  }, [methods, metrics.summary]);

  const savingOption = useMemo(() => {
    const labeled = methods.filter((m) => m !== "asap");
    return {
      backgroundColor: "transparent",
      grid: { left: 48, right: 16, top: 24, bottom: 48 },
      xAxis: {
        type: "category",
        data: labeled.map((m) => METHOD_LABELS[m] ?? m),
        axisLabel: { color: "#c5d0db", rotate: 20 },
      },
      yAxis: {
        type: "value",
        name: "% saving vs ASAP",
        axisLabel: { color: "#c5d0db" },
        splitLine: { lineStyle: { color: "#1c2733" } },
      },
      series: [
        {
          type: "bar",
          data: labeled.map((m) => ({
            value: Number((metrics.summary[m].pct_saving_vs_asap?.mean ?? 0).toFixed(2)),
            itemStyle: { color: METHOD_COLORS[m] ?? "#2ec4b6" },
          })),
        },
      ],
      tooltip: {
        trigger: "axis",
        backgroundColor: "#141c26",
        borderColor: "#1c2733",
        textStyle: { color: "#e8eef4" },
      },
    };
  }, [methods, metrics.summary]);

  const costDistOption = useMemo(() => {
    const data = methods.map((m) => fiveNum(metrics.per_day[m].map((d) => d.cost)));
    return {
      backgroundColor: "transparent",
      grid: { left: 48, right: 16, top: 24, bottom: 48 },
      xAxis: {
        type: "category",
        data: methods.map((m) => METHOD_LABELS[m] ?? m),
        axisLabel: { color: "#c5d0db", rotate: 20 },
      },
      yAxis: {
        type: "value",
        name: "Cost $",
        axisLabel: { color: "#c5d0db" },
        splitLine: { lineStyle: { color: "#1c2733" } },
      },
      tooltip: {
        trigger: "item",
        backgroundColor: "#141c26",
        borderColor: "#1c2733",
        textStyle: { color: "#e8eef4" },
      },
      series: [
        {
          type: "boxplot",
          data,
          itemStyle: { color: "#2ec4b6", borderColor: "#c5d0db" },
        },
      ],
    };
  }, [methods, metrics.per_day]);

  const notes = metrics.honest_notes?.length
    ? metrics.honest_notes
    : config.honest_notes;

  return (
    <section id="results" className="section-pad">
      <p className="text-sm uppercase tracking-[0.2em] text-teal">Results explorer</p>
      <h2 className="mt-2 font-display text-3xl font-semibold sm:text-4xl">
        100 synthetic test days — means and honesty
      </h2>
      <p className="mt-3 max-w-2xl muted">
        Every number comes from <span className="font-mono text-foam/90">metrics.json</span>. Lower
        objective is better (cost + unmet penalty).
      </p>

      <div className="mt-6 grid gap-4 sm:grid-cols-2">
        {notes.map((note) => (
          <aside key={note} className="panel border-l-2 border-amber/70 p-4 text-sm text-mist">
            {note}
          </aside>
        ))}
      </div>

      <div className="mt-6 grid gap-6 lg:grid-cols-2">
        <div className="panel p-4">
          <h3 className="font-display text-lg">Objective (mean ± 95% CI)</h3>
          <ReactECharts option={barOption} style={{ height: 300 }} />
        </div>
        <div className="panel p-4">
          <h3 className="font-display text-lg">% saving vs ASAP</h3>
          <ReactECharts option={savingOption} style={{ height: 300 }} />
        </div>
      </div>

      <div className="panel mt-6 p-4">
        <h3 className="font-display text-lg">Cost distribution across days</h3>
        <ReactECharts option={costDistOption} style={{ height: 300 }} />
      </div>

      <div className="panel mt-6 overflow-x-auto p-4">
        <h3 className="font-display text-lg">Win rate on objective (row beats column)</h3>
        <table className="mt-3 w-full min-w-[560px] text-left text-sm">
          <thead>
            <tr className="border-b border-mist/10 text-mist/70">
              <th className="py-2 pr-3">Method</th>
              {methods.map((m) => (
                <th key={m} className="py-2 pr-3 font-medium">
                  {METHOD_LABELS[m] ?? m}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {methods.map((a) => (
              <tr key={a} className="border-b border-mist/5">
                <td className="py-2 pr-3 font-medium">{METHOD_LABELS[a] ?? a}</td>
                {methods.map((b) => {
                  if (a === b) {
                    return (
                      <td key={b} className="py-2 pr-3 font-mono text-mist/40">
                        —
                      </td>
                    );
                  }
                  const wr = winRate(metrics.per_day[a], metrics.per_day[b]);
                  return (
                    <td key={b} className="py-2 pr-3 font-mono">
                      {wr.wins}/{config.n_test_days}
                      <span className="text-mist/45"> ({wr.ties} ties)</span>
                    </td>
                  );
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}

function fiveNum(values: number[]): number[] {
  const s = [...values].sort((a, b) => a - b);
  const q = (p: number) => {
    const idx = (s.length - 1) * p;
    const lo = Math.floor(idx);
    const hi = Math.ceil(idx);
    if (lo === hi) return s[lo];
    return s[lo] * (hi - idx) + s[hi] * (idx - lo);
  };
  return [s[0], q(0.25), q(0.5), q(0.75), s[s.length - 1]].map((v) => Number(v.toFixed(4)));
}
