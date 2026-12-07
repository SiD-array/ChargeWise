import ReactECharts from "echarts-for-react";
import { useMemo, useState } from "react";
import { usePlayback } from "../hooks/usePlayback";
import {
  cumulativeCost,
  deliveredForSession,
  fmtMoney,
  unmetForDay,
} from "../lib/metrics";
import {
  METHOD_COLORS,
  METHOD_LABELS,
  type ConfigData,
  type Day,
  type DayMetrics,
  type Method,
} from "../types";

interface Props {
  days: Day[];
  schedules: Record<string, number[][][]>;
  metrics: Record<string, DayMetrics[]>;
  config: ConfigData;
}

export function StrategyPlayground({ days, schedules, metrics, config }: Props) {
  const methods = config.methods;
  const [dayIndex, setDayIndex] = useState(0);
  const [left, setLeft] = useState<Method>(methods[0] ?? "asap");
  const [right, setRight] = useState<Method>(methods.includes("ppo") ? "ppo" : methods[1] ?? "edf");
  const { hour, setHour, playing, toggle, step, reset } = usePlayback(23, 600);

  const day = days[dayIndex];

  const panel = (method: Method) => {
    const schedule = schedules[method][dayIndex];
    const m = metrics[method][dayIndex];
    const costNow = cumulativeCost(schedule, day.prices, hour);
    const unmet = unmetForDay(schedule, day.sessions);
    return { schedule, m, costNow, unmet };
  };

  const leftData = panel(left);
  const rightData = panel(right);

  const chartOption = (method: Method, schedule: number[][]) => {
    const hours = Array.from({ length: 24 }, (_, i) => String(i));
    const stacks = Array.from({ length: config.n_ports }, (_, port) => ({
      name: `Port ${port}`,
      type: "bar" as const,
      stack: "power",
      emphasis: { focus: "series" as const },
      data: hours.map((_, h) => Number((schedule[h]?.[port] ?? 0).toFixed(3))),
      itemStyle: {
        color: ["#2ec4b6", "#f0a202", "#4cc9f0", "#e76f51"][port % 4],
      },
    }));
    return {
      backgroundColor: "transparent",
      animation: false,
      legend: { textStyle: { color: "#c5d0db" }, top: 0 },
      grid: { left: 44, right: 44, top: 36, bottom: 28 },
      tooltip: {
        trigger: "axis",
        backgroundColor: "#141c26",
        borderColor: "#1c2733",
        textStyle: { color: "#e8eef4" },
      },
      xAxis: {
        type: "category",
        data: hours,
        axisLabel: { color: "#c5d0db" },
      },
      yAxis: [
        {
          type: "value",
          name: "kW",
          axisLabel: { color: "#c5d0db" },
          splitLine: { lineStyle: { color: "#1c2733" } },
        },
        {
          type: "value",
          name: "$/kWh",
          axisLabel: { color: "#c5d0db" },
          splitLine: { show: false },
        },
      ],
      series: [
        ...stacks,
        {
          name: "Price",
          type: "line",
          yAxisIndex: 1,
          data: day.prices.map((p) => Number(p.toFixed(4))),
          symbol: "none",
          lineStyle: { color: "#e8eef4", width: 2, type: "dashed" },
        },
        {
          type: "line",
          markLine: {
            symbol: "none",
            data: [{ xAxis: String(hour) }],
            lineStyle: { color: METHOD_COLORS[method] ?? "#f0a202", width: 2 },
            label: { show: false },
          },
          data: [],
        },
      ],
    };
  };

  const costCurveOption = useMemo(() => {
    const hours = Array.from({ length: 24 }, (_, i) => String(i));
    const seriesFor = (method: Method) =>
      hours.map((_, h) =>
        Number(cumulativeCost(schedules[method][dayIndex], day.prices, h).toFixed(3)),
      );
    return {
      backgroundColor: "transparent",
      animation: false,
      grid: { left: 48, right: 16, top: 28, bottom: 28 },
      legend: { textStyle: { color: "#c5d0db" } },
      xAxis: { type: "category", data: hours, axisLabel: { color: "#c5d0db" } },
      yAxis: {
        type: "value",
        name: "Cumulative $",
        axisLabel: { color: "#c5d0db" },
        splitLine: { lineStyle: { color: "#1c2733" } },
      },
      series: [
        {
          name: METHOD_LABELS[left] ?? left,
          type: "line",
          data: seriesFor(left),
          symbol: "none",
          lineStyle: { color: METHOD_COLORS[left] ?? "#2ec4b6", width: 2 },
        },
        {
          name: METHOD_LABELS[right] ?? right,
          type: "line",
          data: seriesFor(right),
          symbol: "none",
          lineStyle: { color: METHOD_COLORS[right] ?? "#f0a202", width: 2 },
        },
      ],
      tooltip: {
        trigger: "axis",
        backgroundColor: "#141c26",
        borderColor: "#1c2733",
        textStyle: { color: "#e8eef4" },
      },
    };
  }, [day.prices, dayIndex, left, right, schedules]);

  const randomDay = () => {
    const next = Math.floor(Math.random() * days.length);
    setDayIndex(next);
    reset();
  };

  return (
    <section id="playground" className="section-pad">
      <p className="text-sm uppercase tracking-[0.2em] text-amber">Strategy playground</p>
      <h2 className="mt-2 font-display text-3xl font-semibold sm:text-4xl">
        Compare two policies on the same day
      </h2>
      <p className="mt-3 max-w-2xl muted">
        Shared playback scrubber. Oracle is an offline upper bound — labeled unfair on purpose.
      </p>

      <div className="panel mt-6 flex flex-wrap items-end gap-3 p-4">
        <label className="text-sm">
          Test day
          <select
            className="input ml-2"
            value={dayIndex}
            onChange={(e) => {
              setDayIndex(Number(e.target.value));
              reset();
            }}
          >
            {days.map((d) => (
              <option key={d.day_index} value={d.day_index}>
                Day {d.day_index} (seed {d.seed})
              </option>
            ))}
          </select>
        </label>
        <button type="button" className="btn" onClick={randomDay}>
          Random day
        </button>
        <label className="text-sm">
          Left
          <select className="input ml-2" value={left} onChange={(e) => setLeft(e.target.value)}>
            {methods.map((m) => (
              <option key={m} value={m}>
                {METHOD_LABELS[m] ?? m}
              </option>
            ))}
          </select>
        </label>
        <label className="text-sm">
          Right
          <select className="input ml-2" value={right} onChange={(e) => setRight(e.target.value)}>
            {methods.map((m) => (
              <option key={m} value={m}>
                {METHOD_LABELS[m] ?? m}
              </option>
            ))}
          </select>
        </label>
        <div className="flex flex-wrap gap-2">
          <button type="button" className="btn-primary" onClick={toggle}>
            {playing ? "Pause" : "Play"}
          </button>
          <button type="button" className="btn" onClick={() => step(-1)}>
            Step −
          </button>
          <button type="button" className="btn" onClick={() => step(1)}>
            Step +
          </button>
          <button type="button" className="btn" onClick={reset}>
            Reset
          </button>
        </div>
        <label className="min-w-[180px] flex-1 text-sm">
          Hour {hour}
          <input
            className="mt-1 w-full accent-amber"
            type="range"
            min={0}
            max={23}
            value={hour}
            onChange={(e) => setHour(Number(e.target.value))}
          />
        </label>
      </div>

      <div className="mt-6 grid gap-6 lg:grid-cols-2">
        {[
          { method: left, data: leftData },
          { method: right, data: rightData },
        ].map(({ method, data }) => (
          <div key={method} className="panel p-4">
            <div className="mb-3 flex items-start justify-between gap-2">
              <div>
                <h3 className="font-display text-xl" style={{ color: METHOD_COLORS[method] }}>
                  {METHOD_LABELS[method] ?? method}
                </h3>
                {method === "oracle" && (
                  <p className="text-xs text-mist/60">{config.oracle_note}</p>
                )}
              </div>
              <div className="text-right text-sm">
                <p className="font-mono text-amber" aria-live="polite">
                  {fmtMoney(data.costNow)}
                </p>
                <p className="text-xs muted">cost through hour {hour}</p>
              </div>
            </div>
            <ReactECharts
              option={chartOption(method, data.schedule)}
              style={{ height: 280 }}
              opts={{ renderer: "canvas" }}
            />
            <div className="mt-3 grid grid-cols-2 gap-2 text-sm sm:grid-cols-4">
              <Stat label="Day cost" value={fmtMoney(data.m.cost)} />
              <Stat label="Objective" value={fmtMoney(data.m.objective)} />
              <Stat label="Unmet" value={`${data.m.unmet_kwh.toFixed(2)} kWh`} />
              <Stat label="Peak" value={`${data.m.peak_load_kw.toFixed(1)} kW`} />
            </div>
            <ul className="mt-3 space-y-1 text-xs text-mist/80">
              {day.sessions.map((s) => {
                const delivered = deliveredForSession(data.schedule, s);
                const short = Math.max(0, s.energy_kwh - delivered);
                return (
                  <li key={`${method}-${s.port}-${s.arrival}`}>
                    Port {s.port}: delivered {delivered.toFixed(1)} / {s.energy_kwh.toFixed(1)} kWh
                    {short > 0.05 ? (
                      <span className="text-coral"> · unmet {short.toFixed(2)}</span>
                    ) : (
                      <span className="text-teal"> · full</span>
                    )}
                  </li>
                );
              })}
              <li className="text-mist/50">Day unmet total (full schedule): {data.unmet.toFixed(2)} kWh</li>
            </ul>
          </div>
        ))}
      </div>

      <div className="panel mt-6 p-4">
        <h3 className="font-display text-lg">Cumulative cost</h3>
        <ReactECharts option={costCurveOption} style={{ height: 240 }} opts={{ renderer: "canvas" }} />
      </div>
    </section>
  );
}

function Stat({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-lg bg-ink-900/80 px-3 py-2">
      <p className="text-[11px] uppercase tracking-wider text-mist/55">{label}</p>
      <p className="font-mono text-foam">{value}</p>
    </div>
  );
}
