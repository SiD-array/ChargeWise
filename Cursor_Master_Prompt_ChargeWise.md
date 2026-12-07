# CURSOR MASTER PROMPT: ChargeWise (RL EV Charging Scheduler + Interactive Dashboard)

Paste everything below into Cursor (Agent mode). Put the "PROJECT RULES" section into `.cursor/rules/project.mdc` as well, so it stays active for the whole project.

---

## ROLE AND GOAL

You are a senior ML engineer and front-end engineer pairing with me. I am an MS Computer Science student who is **new to reinforcement learning (RL)**. We will build, **in one day**, a complete, honest, portfolio-quality project called **ChargeWise**:

> A reinforcement learning agent that schedules electric-vehicle (EV) charging to minimize electricity cost while making sure every car is charged before it leaves, plus an **interactive web dashboard** that explains the concept and shows how it works to people who know nothing about RL.

Why it matters (real-world): electricity prices change hourly and charging stations have limited power. Smart scheduling saves money and eases grid load. It is a small version of the scheduling and resource-allocation problems that RL is used for in industry (including manufacturing).

Target repository: `chargewise` (public GitHub, MIT license). Python 3.11 for ML. Vite + React + TypeScript for the dashboard.

---

## PROJECT RULES (also save as `.cursor/rules/project.mdc`)

1. **Honesty first.** Never fabricate, hard-code, or "round up" any result. Every number in the README, the dashboard, and the docs must be generated from files produced by actual runs (`results/*.json`). If the RL agent loses to a simple heuristic, say so plainly. That is an acceptable, credible result.
2. **Label synthetic data as synthetic.** The default electricity prices and car sessions are generated. Say so in the README and on the dashboard.
3. **Teach me as you build.** After each phase, give me: (a) a plain-English explanation of what was built and why, (b) the 3 concepts I must understand, (c) the exact commands to run it. Write docstrings and short comments for any non-obvious logic. Keep modules small (about 200 lines or fewer), use type hints.
4. **Work phase by phase.** At the end of each phase, run the tests, commit with a descriptive message, show me a summary, and **stop and wait for my "continue"**.
5. **Reproducible.** Fixed seeds, YAML config, pinned dependencies, deterministic evaluation days. Train days and test days must be separate.
6. **Quality bar.** `pytest` passing (at least 15 meaningful tests), `ruff` clean, GitHub Actions CI, Dockerfile. Many small, meaningful commits (not a single commit).
7. **Ask before big decisions** that change scope. Otherwise choose sensible defaults and document them.
8. **Time-box.** If something is taking too long, simplify and tell me. A working, honest, smaller project beats a broken ambitious one.

---

## THE PROBLEM (environment specification)

One simulated **day = 24 hourly steps**. A charging station has **4 ports**. Each port hosts 1 to 2 car sessions per day (non-overlapping), so there is never a rejected car.

- **Car session:** arrival hour `a` in [0, 20], dwell time in [2, 12] hours (departure at most hour 24), energy needed `E` kWh in [5, 40], capped so it is physically feasible (for example `E <= 0.9 * max_rate * dwell`).
- **Charger limits:** each port can deliver at most **11 kW**. The **whole station limit is 30 kW** (less than 4 x 11), so cars compete for power and scheduling matters.
- **Prices:** hourly price in $/kWh, **known for the whole day in advance** (like a day-ahead market). Generate realistic **synthetic** prices: cheap at night, morning bump, evening peak, random noise, and occasional spikes. Different random price curve each day. Also add an optional adapter that loads a real price CSV (stretch goal, off by default).
- **Action (each hour):** for each port choose a charge level: off, 50%, or 100% of max rate. Use `MultiDiscrete([3]*4)`. Empty ports are masked/ignored. If total requested power exceeds the 30 kW station limit, scale all requests down proportionally, and document this clearly.
- **Observation:** hour of day (sin/cos), the full 24-hour price vector (normalized), and for each port: occupied flag, remaining energy needed (normalized), hours until departure (normalized), last charge level.
- **Reward (per step):** minus the energy cost of that hour. At each car's departure, subtract a **penalty per unmet kWh** (`unmet_penalty`, set clearly higher than the typical price, in config). Document the trade-off between cost and unmet energy.
- **Episode:** one day. Use Gymnasium (`gymnasium` API), fully seeded.

---

## METHODS TO IMPLEMENT AND COMPARE

1. **ASAP:** charge every car as fast as possible on arrival.
2. **Cheapest-hours heuristic:** each car charges in the cheapest hours before its departure.
3. **EDF (earliest deadline first):** under the site limit, give power to the cars that leave soonest.
4. **Oracle (offline optimal):** a linear program (SciPy `linprog` with HiGHS) that knows every session in advance. It is an upper bound, not a fair competitor. Label it that way everywhere.
5. **PPO agent:** Stable-Baselines3 `PPO` (with `MultiDiscrete` actions). Train on a few thousand randomly generated days, 8 parallel environments, a few hundred thousand steps (CPU, minutes). Log the learning curve. Try one reward-weight ablation (`unmet_penalty` low vs high).

**Evaluation:** 100 fixed test days (seeds separate from training). Report, per method: total objective (cost + penalty), cost, unmet energy (kWh), % of cars fully charged, peak station load (kW), and **% saving vs ASAP**, each with mean and 95% confidence interval. Save per-day schedules for every method (needed for the dashboard).

---

## REPOSITORY STRUCTURE

```
chargewise/
  README.md  LICENSE  pyproject.toml  requirements.txt  Dockerfile
  config/default.yaml
  src/chargewise/
    prices.py  sessions.py  env.py  baselines.py  oracle.py
    train.py  evaluate.py  metrics.py  export_dashboard.py
  tests/                      (env invariants, baselines, oracle, metrics, export schema)
  scripts/                    (run_all.sh: train, evaluate, export)
  results/                    (generated JSON + figures; committed)
  dashboard/                  (Vite + React + TypeScript + Tailwind + ECharts + Framer Motion)
  docs/LEARN.md  docs/INTERVIEW_QA.md
  .github/workflows/ci.yml
```

---

## DASHBOARD SPECIFICATION (static site, deploys to Vercel, reads precomputed JSON)

Goal: a visitor with no RL background understands the idea in 60 seconds and can explore results. Dark, polished, responsive (phone and desktop), keyboard accessible, color-blind-safe palette, smooth but tasteful animation.

Sections, in order:

1. **Hero:** one-sentence concept plus a small looping animation (price curve moving, cars plugging in).
2. **The problem, interactive:** a 24-hour price chart and a timeline of car sessions (arrival to departure, energy needed). Hour slider and play button. Show a live running cost counter.
3. **Strategy playground:** pick a test day (dropdown and "random day" button), then pick two strategies to compare side by side (ASAP, Cheapest, EDF, PPO, Oracle). Show stacked charging power per car per hour with the price line overlaid, cumulative cost lines, unmet-energy indicators, and summary cards. Step-through and play controls shared by both panels.
4. **Results explorer:** bar/box charts of cost and total objective across all 100 test days with confidence intervals, "% saving vs ASAP", and a win-rate table. Include the honest note cards generated from the data (for example "PPO beat X on N of 100 days").
5. **How the agent learns:** learning curve (reward vs training steps), a plain-English panel for **observation, action, reward**, and the reward-weight ablation result.
6. **Limitations and next steps:** synthetic data, single station, known prices, what a real system would add. Links to the repo and docs.

**Data contract (generated by `export_dashboard.py`, written to `dashboard/public/data/`):**
- `config.json`: ports, rate limits, station limit, unmet penalty.
- `days.json`: for each test day: `prices[24]`, `sessions[{port, arrival, departure, energy_kwh}]`.
- `schedules.json`: `schedules[strategy][day] = number[24][4]` (kW per port per hour).
- `metrics.json`: per-day metrics for each strategy, plus `summary[strategy]` with mean and 95% CI.
- `learning_curve.json`: `[{timesteps, mean_reward}]`, plus ablation results.
Validate the exports with a test (schema and sanity checks such as energy delivered <= energy needed and station limit never exceeded). The dashboard must contain **no hard-coded results**.

---

## PHASES (suggested time budget for one day)

| Phase | Work | Time |
|---|---|---|
| 0 | Repo scaffold, config, CI skeleton, README stub, `docs/LEARN.md` first draft | 20 min |
| 1 | Prices, sessions, environment, tests for environment rules | 1 h 15 min |
| 2 | Baselines (ASAP, Cheapest, EDF) and Oracle LP, evaluation and metrics code, tests | 1 h 15 min |
| 3 | PPO training, learning curve, one reward ablation, full 100-day evaluation | 1 h 30 min |
| 4 | `export_dashboard.py` and schema tests | 30 min |
| 5 | Dashboard (sections 1 to 6) | 2 h 30 min |
| 6 | README with generated results, Dockerfile, CI green, `docs/INTERVIEW_QA.md`, Vercel deploy, final review | 45 min |

**Phase 3 rule:** if PPO does not match the best heuristic, spend at most 30 minutes tuning (reward scaling, observation, learning rate, training length), then **report whatever the honest result is** and move on.

---

## TESTS (minimum)

- Environment: energy delivered never exceeds energy needed; station limit never exceeded; empty ports receive no power; reward is non-positive; same seed gives the same day; episode length is 24.
- Baselines: ASAP delivers the most energy earliest; Cheapest never charges outside the car's window; EDF respects the station limit.
- Oracle: cost is less than or equal to every other method's cost on the same day (when all methods fully charge).
- Metrics: unit tests with hand-computed small examples.
- Export: JSON files exist, match the schema, and satisfy sanity checks.

---

## DOCUMENTATION DELIVERABLES

- `README.md`: problem, concept diagram (Mermaid), how to run, results table **generated from `results/summary.json`**, limitations, link to the live dashboard.
- `docs/LEARN.md`: plain-English RL primer written for me (agent, environment, state, action, reward, policy, PPO, why masking or constraints, why compare to baselines, what a confidence interval means).
- `docs/INTERVIEW_QA.md`: 15 likely interview questions about this project with honest answers based on the real results (for example: why PPO, how was the reward designed, why did or didn't RL beat the heuristics, what would you change).

---

## DEFINITION OF DONE

- `pytest` and `ruff` pass locally and in CI; Docker image builds and runs the tests.
- One command (`scripts/run_all.sh`) regenerates training, evaluation, and dashboard data.
- Dashboard builds with no errors, works on mobile and desktop, deployed to Vercel, and every number on it comes from the JSON files.
- README and dashboard state the real results, including any case where PPO did not win.
- I can explain every module in my own words (use `docs/LEARN.md` and `docs/INTERVIEW_QA.md` to confirm).

**Start now with Phase 0. Before writing code, restate the plan in 10 lines, list any assumptions you are making, then proceed. Stop at the end of Phase 0 and wait for my "continue".**
