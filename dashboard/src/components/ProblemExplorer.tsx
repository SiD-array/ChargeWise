import ReactECharts from "echarts-for-react";
import { useMemo } from "react";
import { usePlayback } from "../hooks/usePlayback";
import { activeSessions, fmtMoney, hourCost } from "../lib/metrics";
import type { ConfigData, Day } from "../types";

interface Props {
  day: Day;
  config: ConfigData;
  /** ASAP schedule used only to illustrate a live cost counter for the problem view. */
  demoSchedule: number[][];
}

export function ProblemExplorer({ day, config, demoSchedule }: Props) {
  const { hour, setHour, playing, toggle, step, reset } = usePlayback(23, 700);

  const runningCost = useMemo(() => {
    let total = 0;
    for (let h = 0; h <= hour; h++) total += hourCost(demoSchedule, day.prices, h);
    return total;
  }, [demoSchedule, day.prices, hour]);

  const active = activeSessions(day, hour);

  const priceOption = useMemo(
    () => ({
      backgroundColor: "transparent",
      animation: false,
      grid: { left: 48, right: 16, top: 24, bottom: 32 },
      xAxis: {
        type: "category",
        data: day.prices.map((_, i) => `${i}`),
        name: "Hour",
        axisLabel: { color: "#c5d0db" },
        axisLine: { lineStyle: { color: "#1c2733" } },
      },
      yAxis: {
        type: "value",
        name: "$/kWh",
        axisLabel: { color: "#c5d0db" },
        splitLine: { lineStyle: { color: "#1c2733" } },
      },
      series: [
        {
          type: "line",
          data: day.prices.map((p) => Number(p.toFixed(4))),
          smooth: true,
          symbol: "none",
          lineStyle: { color: "#2ec4b6", width: 2 },
          areaStyle: { color: "rgba(46,196,182,0.12)" },
          markLine: {
            symbol: "none",
            label: { show: false },
            data: [{ xAxis: String(hour) }],
            lineStyle: { color: "#f0a202", width: 2, type: "solid" },
          },
        },
      ],
      tooltip: {
        trigger: "axis",
        backgroundColor: "#141c26",
        borderColor: "#1c2733",
        textStyle: { color: "#e8eef4" },
      },
    }),
    [day.prices, hour],
  );

  return (
    <section id="problem" className="section-pad">
      <p className="text-sm uppercase tracking-[0.2em] text-teal">The problem</p>
      <h2 className="mt-2 font-display text-3xl font-semibold text-foam sm:text-4xl">
        Prices move. Cars compete for power.
      </h2>
      <p className="mt-3 max-w-2xl muted">
        One synthetic day: 24 hourly prices known in advance, {config.n_ports} ports,{" "}
        {config.station_limit_kw} kW site limit (less than {config.n_ports}×{config.max_rate_kw}).
        Scrub the hour to see who is plugged in.
      </p>

      <div className="mt-8 grid gap-6 lg:grid-cols-[1.4fr_1fr]">
        <div className="panel p-4 sm:p-5">
          <ReactECharts option={priceOption} style={{ height: 280 }} opts={{ renderer: "canvas" }} />
        </div>

        <div className="panel flex flex-col gap-4 p-4 sm:p-5">
          <div className="flex items-end justify-between gap-3">
            <div>
              <p className="text-xs uppercase tracking-wider text-mist/60">Running cost (ASAP demo)</p>
              <p className="font-mono text-3xl text-amber" aria-live="polite">
                {fmtMoney(runningCost)}
              </p>
            </div>
            <p className="font-mono text-sm text-mist">Hour {hour}</p>
          </div>

          <label className="block text-sm text-mist">
            Hour slider
            <input
              className="mt-2 w-full accent-teal"
              type="range"
              min={0}
              max={23}
              value={hour}
              onChange={(e) => setHour(Number(e.target.value))}
              aria-valuemin={0}
              aria-valuemax={23}
              aria-valuenow={hour}
            />
          </label>

          <div className="flex flex-wrap gap-2">
            <button type="button" className="btn-primary" onClick={toggle}>
              {playing ? "Pause" : "Play"}
            </button>
            <button type="button" className="btn" onClick={() => step(-1)}>
              Prev
            </button>
            <button type="button" className="btn" onClick={() => step(1)}>
              Next
            </button>
            <button type="button" className="btn" onClick={reset}>
              Reset
            </button>
          </div>

          <div>
            <p className="text-xs uppercase tracking-wider text-mist/60">Active sessions</p>
            <ul className="mt-2 space-y-2">
              {active.length === 0 && <li className="text-sm muted">No cars at this hour.</li>}
              {active.map((s) => (
                <li
                  key={`${s.port}-${s.arrival}`}
                  className="flex items-center justify-between rounded-lg bg-ink-900/80 px-3 py-2 text-sm"
                >
                  <span>
                    Port {s.port} · {s.arrival}–{s.departure}h
                  </span>
                  <span className="font-mono text-teal">{s.energy_kwh.toFixed(1)} kWh</span>
                </li>
              ))}
            </ul>
          </div>
        </div>
      </div>

      <div className="panel mt-6 overflow-x-auto p-4 sm:p-5">
        <p className="text-xs uppercase tracking-wider text-mist/60">Session timeline</p>
        <div className="mt-3 min-w-[640px]">
          {Array.from({ length: config.n_ports }, (_, port) => {
            const sessions = day.sessions.filter((s) => s.port === port);
            return (
              <div key={port} className="mb-3 flex items-center gap-3">
                <span className="w-14 shrink-0 font-mono text-xs text-mist/70">Port {port}</span>
                <div className="relative h-8 flex-1 rounded bg-ink-900">
                  {sessions.map((s) => {
                    const left = (s.arrival / 24) * 100;
                    const width = ((s.departure - s.arrival) / 24) * 100;
                    const isActive = s.arrival <= hour && hour < s.departure;
                    return (
                      <div
                        key={`${s.arrival}-${s.departure}`}
                        className={`absolute top-1 h-6 rounded-md px-2 text-[11px] leading-6 ${
                          isActive ? "bg-amber/90 text-ink-950" : "bg-teal/35 text-foam"
                        }`}
                        style={{ left: `${left}%`, width: `${width}%` }}
                        title={`${s.energy_kwh.toFixed(1)} kWh`}
                      >
                        {s.energy_kwh.toFixed(0)} kWh
                      </div>
                    );
                  })}
                  <div
                    className="pointer-events-none absolute top-0 h-full w-0.5 bg-amber"
                    style={{ left: `${(hour / 23) * 100}%` }}
                  />
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </section>
  );
}
