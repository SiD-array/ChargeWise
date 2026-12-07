import { motion } from "framer-motion";
import { useMemo } from "react";
import type { Day } from "../types";

interface Props {
  day: Day;
}

/** Full-bleed hero: brand + one sentence + looping price/car animation. */
export function Hero({ day }: Props) {
  const path = useMemo(() => pricePath(day.prices, 640, 180), [day.prices]);

  return (
    <header className="relative min-h-[100svh] overflow-hidden border-b border-mist/10">
      <div className="absolute inset-0 bg-[linear-gradient(120deg,rgba(20,28,38,0.2),transparent_40%),repeating-linear-gradient(90deg,rgba(197,208,219,0.03)_0_1px,transparent_1px_48px)]" />

      <div className="section-pad relative flex min-h-[100svh] flex-col justify-center gap-10 pt-24">
        <div className="max-w-3xl">
          <p className="font-display text-4xl font-semibold tracking-tight text-foam sm:text-6xl md:text-7xl">
            ChargeWise
          </p>
          <h1 className="mt-5 max-w-2xl font-display text-xl font-medium leading-snug text-mist sm:text-2xl">
            An RL agent schedules EV charging to cut electricity cost — without leaving cars short
            before they leave.
          </h1>
          <p className="mt-4 max-w-xl text-base text-mist/70">
            Synthetic day-ahead prices and car sessions. Explore how heuristics and PPO compare on
            100 fixed test days.
          </p>
          <div className="mt-8 flex flex-wrap gap-3">
            <a className="btn-primary" href="#problem">
              See the problem
            </a>
            <a className="btn" href="#playground">
              Compare strategies
            </a>
          </div>
        </div>

        <div className="panel relative overflow-hidden p-4 sm:p-6" aria-hidden="true">
          <div className="mb-3 flex items-center justify-between text-xs uppercase tracking-[0.2em] text-mist/60">
            <span>Day-ahead price signal</span>
            <span className="font-mono text-teal">live loop</span>
          </div>
          <svg viewBox="0 0 640 200" className="h-40 w-full sm:h-48" role="img">
            <defs>
              <linearGradient id="priceFill" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor="#2ec4b6" stopOpacity="0.35" />
                <stop offset="100%" stopColor="#2ec4b6" stopOpacity="0" />
              </linearGradient>
            </defs>
            <motion.path
              d={`${path} L 640 200 L 0 200 Z`}
              fill="url(#priceFill)"
              initial={{ opacity: 0.4 }}
              animate={{ opacity: [0.35, 0.55, 0.35] }}
              transition={{ duration: 4, repeat: Infinity, ease: "easeInOut" }}
            />
            <motion.path
              d={path}
              fill="none"
              stroke="#2ec4b6"
              strokeWidth="2.5"
              strokeLinecap="round"
              initial={{ opacity: 0.45 }}
              animate={{ opacity: [0.45, 1, 0.45] }}
              transition={{ duration: 6, repeat: Infinity, ease: "easeInOut" }}
            />
            {day.sessions.slice(0, 4).map((s, i) => {
              const x1 = (s.arrival / 23) * 640;
              const x2 = ((s.departure - 1) / 23) * 640;
              const y = 150 + (i % 4) * 8;
              return (
                <motion.g key={`${s.port}-${s.arrival}`}>
                  <motion.line
                    x1={x1}
                    x2={x2}
                    y1={y}
                    y2={y}
                    stroke="#f0a202"
                    strokeWidth="3"
                    strokeLinecap="round"
                    initial={{ opacity: 0.3 }}
                    animate={{ opacity: [0.35, 1, 0.35] }}
                    transition={{ duration: 3, delay: i * 0.4, repeat: Infinity }}
                  />
                  <motion.circle
                    cx={x1}
                    cy={y}
                    r="4"
                    fill="#f0a202"
                    animate={{ cx: [x1, Math.min(x2, x1 + 40), x1] }}
                    transition={{ duration: 3.5, delay: i * 0.35, repeat: Infinity }}
                  />
                </motion.g>
              );
            })}
          </svg>
          <p className="mt-2 text-xs text-mist/55">
            Amber ticks = cars plugging in across the day (synthetic sample day).
          </p>
        </div>
      </div>
    </header>
  );
}

function pricePath(prices: number[], width: number, height: number): string {
  const max = Math.max(...prices, 0.01);
  const min = Math.min(...prices);
  const span = Math.max(max - min, 0.01);
  return prices
    .map((p, i) => {
      const x = (i / Math.max(prices.length - 1, 1)) * width;
      const y = height - ((p - min) / span) * (height * 0.75) - 20;
      return `${i === 0 ? "M" : "L"} ${x.toFixed(1)} ${y.toFixed(1)}`;
    })
    .join(" ");
}
