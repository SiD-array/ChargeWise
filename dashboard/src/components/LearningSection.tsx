import ReactECharts from "echarts-for-react";
import { useMemo } from "react";
import type { ConfigData, LearningCurveData } from "../types";

interface Props {
  learningCurve: LearningCurveData;
  config: ConfigData;
}

export function LearningSection({ learningCurve, config }: Props) {
  const curveOption = useMemo(() => {
    const xs = learningCurve.curve.map((p) => p.timesteps);
    const ys = learningCurve.curve.map((p) => Number(p.mean_reward.toFixed(3)));
    return {
      backgroundColor: "transparent",
      grid: { left: 56, right: 16, top: 24, bottom: 40 },
      xAxis: {
        type: "category",
        data: xs,
        name: "Timesteps",
        axisLabel: {
          color: "#c5d0db",
          formatter: (v: string) => `${Math.round(Number(v) / 1000)}k`,
        },
      },
      yAxis: {
        type: "value",
        name: "Mean episode reward",
        axisLabel: { color: "#c5d0db" },
        splitLine: { lineStyle: { color: "#1c2733" } },
      },
      series: [
        {
          type: "line",
          data: ys,
          symbol: "none",
          lineStyle: { color: "#f0a202", width: 2 },
          areaStyle: { color: "rgba(240,162,2,0.12)" },
        },
      ],
      tooltip: {
        trigger: "axis",
        backgroundColor: "#141c26",
        borderColor: "#1c2733",
        textStyle: { color: "#e8eef4" },
      },
    };
  }, [learningCurve.curve]);

  const ablation = learningCurve.ablation;

  return (
    <section id="learning" className="section-pad">
      <p className="text-sm uppercase tracking-[0.2em] text-amber">How the agent learns</p>
      <h2 className="mt-2 font-display text-3xl font-semibold sm:text-4xl">
        PPO practice, then a reward-weight check
      </h2>
      <p className="mt-3 max-w-2xl muted">
        Reward rises toward zero as the policy stops leaving cars short and avoids the worst
        expensive hours. Data from <span className="font-mono">learning_curve.json</span>.
      </p>

      <div className="panel mt-6 p-4">
        <h3 className="font-display text-lg">Learning curve</h3>
        <ReactECharts option={curveOption} style={{ height: 320 }} />
      </div>

      <div className="mt-6 grid gap-4 md:grid-cols-3">
        <article className="panel p-4">
          <h3 className="font-display text-lg text-teal">Observation</h3>
          <p className="mt-2 text-sm muted">
            What the agent sees each hour: time of day (sin/cos), the full 24-hour price vector, and
            per port — occupied?, remaining energy, hours until departure, last charge level.
          </p>
        </article>
        <article className="panel p-4">
          <h3 className="font-display text-lg text-amber">Action</h3>
          <p className="mt-2 text-sm muted">
            For each of {config.n_ports} ports: off, 50%, or 100% of {config.max_rate_kw} kW. If the
            site would exceed {config.station_limit_kw} kW, requests are scaled down together.
          </p>
        </article>
        <article className="panel p-4">
          <h3 className="font-display text-lg text-coral">Reward</h3>
          <p className="mt-2 text-sm muted">
            Each hour: minus energy cost. When a car leaves short: minus{" "}
            <span className="font-mono text-foam">{config.unmet_penalty}</span> × unmet kWh. High
            penalty pushes “finish the car” over “chase the cheapest hour.”
          </p>
        </article>
      </div>

      {ablation && (
        <div className="panel mt-6 p-4">
          <h3 className="font-display text-lg">Reward-weight ablation</h3>
          <p className="mt-2 text-sm muted">
            Same short training budget ({ablation.timesteps.toLocaleString()} steps), two unmet
            penalties. Evaluated on the fixed test days with the default scoring penalty.
          </p>
          <div className="mt-4 overflow-x-auto">
            <table className="w-full min-w-[420px] text-left text-sm">
              <thead>
                <tr className="border-b border-mist/10 text-mist/70">
                  <th className="py-2 pr-3">Train penalty</th>
                  <th className="py-2 pr-3">Eval objective mean</th>
                  <th className="py-2 pr-3">Eval unmet kWh mean</th>
                </tr>
              </thead>
              <tbody>
                {Object.entries(ablation.runs).map(([label, run]) => (
                  <tr key={label} className="border-b border-mist/5">
                    <td className="py-2 pr-3">
                      {label}{" "}
                      <span className="font-mono text-mist/70">
                        ({run.unmet_penalty_train})
                      </span>
                    </td>
                    <td className="py-2 pr-3 font-mono">
                      {run.eval_objective_mean.toFixed(3)}
                    </td>
                    <td className="py-2 pr-3 font-mono">
                      {run.eval_unmet_kwh_mean.toFixed(3)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </section>
  );
}
