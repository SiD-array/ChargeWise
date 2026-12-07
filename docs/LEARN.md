# ChargeWise LEARN — plain-English RL primer

This note is written for someone new to reinforcement learning. It grows as we build the project. After each phase you will get three “must understand” concepts; those land here too.

---

## The one-sentence idea

An **agent** tries actions in an **environment**, gets a **reward** (score) each step, and updates its **policy** (decision rule) so future rewards get better — like trial-and-error with a memory of what worked.

In ChargeWise the environment is a simulated charging station for one day. The agent decides how hard to charge each plugged-in car every hour.

---

## Core vocabulary (Phase 0)

| Term | Everyday meaning | In ChargeWise |
|------|------------------|---------------|
| **Environment** | The world / game rules | 4 charging ports, 24 hours, prices, cars |
| **State / observation** | What the agent can “see” right now | Hour, prices, each port’s remaining energy & time left |
| **Action** | What the agent chooses | Per port: off, half power, or full power |
| **Reward** | Instant score for that choice | Negative cost of electricity; big penalty if a car leaves short |
| **Episode** | One full playthrough | One day (24 steps) |
| **Policy** | The strategy mapping observations → actions | Heuristics we code by hand, or a neural net trained with PPO |
| **Baseline** | A simple strategy we already understand | ASAP, cheapest hours, EDF |
| **Oracle** | Unfair “perfect information” solver | Linear program that sees the whole day; upper bound only |

---

## Why electricity scheduling is an RL-shaped problem

- Decisions are **sequential**: charging now uses cheap hours but may block capacity later.
- There is a **shared constraint**: the station can deliver at most 30 kW even though 4 × 11 kW = 44 kW if everyone ran full blast.
- The **goal is multi-part**: pay less for power *and* finish every car before it leaves.
- We can **simulate** many days cheaply, which is what RL needs for practice.

We still compare against simple heuristics. If the learned policy does not beat them, that is an honest result — and often a useful engineering lesson.

---

## Synthetic data (read this twice)

Default prices and car arrivals are **generated with random seeds**, not pulled from a real utility. That keeps experiments reproducible and free of privacy issues. The dashboard and README must always say “synthetic.” An optional real-price CSV loader is a stretch goal and stays off by default.

---

## What a confidence interval means (preview)

When we evaluate on 100 fixed test days, we report a **mean** and a **95% confidence interval**. Roughly: if we repeated the whole experiment many times with new random days, about 95% of those means would fall near that interval. It is *not* a guarantee that the true world mean sits inside the interval — it quantifies uncertainty from our finite sample of days.

---

## Roadmap of concepts by phase

| Phase | You will meet |
|-------|----------------|
| 0 | Project layout, config, honesty rules |
| 1 | Gymnasium API, observation/action/reward design, constraints |
| 2 | Heuristics vs optimization (LP), metrics, fair comparison |
| 3 | PPO, training loops, learning curves, ablations |
| 4–5 | Exporting results so a UI never lies |
| 6 | Explaining results in interviews |

---

## Phase 1 — the environment as a game

ChargeWise wraps one simulated day in the **Gymnasium** API (`reset` / `step`):

- **`reset(seed=...)`** builds a new synthetic day (prices + car sessions) and returns the first observation.
- **`step(action)`** applies charging for one hour, returns `(observation, reward, terminated, truncated, info)`.
- After **24 steps** the episode ends (`terminated=True`).

### Constraints you will see in code

1. **Per-port max rate** (11 kW) — a car cannot charge harder than the plug allows.
2. **Station limit** (30 kW) — if everyone asks for full power, we **scale all requests down proportionally**. That shared bottleneck is why scheduling matters.
3. **No overcharge** — delivered energy is clipped to remaining need.
4. **Empty ports ignored** — discrete actions on empty plugs deliver 0 kW (also exposed as `action_masks()`).

### Reward trade-off

Each hour: `reward = - (energy_kWh * price)`.  
When a car **departs** still short: subtract `unmet_penalty * unmet_kWh`.  
Because `unmet_penalty` (default $1/kWh) is much higher than typical prices (~$0.08–$0.30), finishing cars usually beats chasing the cheapest hour.

---

## Phase 2 — baselines, oracle, and fair scoring

Before trusting a learned policy, compare it to strategies you can explain:

| Method | Idea | Fair? |
|--------|------|-------|
| **ASAP** | Charge flat-out from arrival | Yes — simple heuristic |
| **Cheapest-hours** | Fill each car's cheapest dwell hours | Yes — may clash on the site limit |
| **EDF** | Under the 30 kW cap, serve earliest departures first | Yes |
| **Oracle** | Linear program that sees the whole day | **No** — offline upper bound only |

**Metrics (per day):** electricity `cost`, `unmet_kwh`, `objective = cost + unmet_penalty * unmet`, `% cars fully charged`, `peak_load_kw`.  
Over many days we report **mean ± 95% CI**, and **% saving vs ASAP** on the objective.

---

## Phase 3 — PPO in plain English

**PPO** (Proximal Policy Optimization) is an on-policy RL algorithm: the agent acts, collects a batch of experience, then nudges its neural-net policy in a direction that improves expected return — but only a little (“proximal”), so training stays stable.

In ChargeWise:

- **Policy input** = observation (hour, prices, per-port remaining energy / time left).
- **Policy output** = discrete charge level per port (off / 50% / 100%).
- **Learning curve** = mean episode reward vs training steps (`results/learning_curve.json`).
- **Ablation** = retrain with a lower vs higher `unmet_penalty` to see the cost-vs-completion trade-off.

**Why RL might lose to a heuristic here:** the cheapest-hours rule *directly* uses the day-ahead prices with a global greedy plan. PPO must discover that behavior from trial-and-error under a harsh unmet penalty, with only discrete actions. That is a real outcome worth reporting, not a failure of honesty.

---

## Phase 4 — why export JSON at all?

The dashboard is a **static site**: it cannot re-run Python. So we **export** every number the UI needs into `dashboard/public/data/*.json`.

That enforces the honesty rule: if a chart shows “PPO saved 18%”, that value must exist in `metrics.json` from a real evaluation — the React app is not allowed to invent it.

Sanity checks on export (and in tests): schedule shape, station limit never exceeded, energy delivered ≤ energy needed.

---

## Phase 5 — reading results without inventing them

The React dashboard is a **viewer**. It fetches JSON from `/data/` and draws charts. If PPO lost, the UI shows that loss. That is intentional: portfolio demos that only show wins are easy to spot.

Keyboard: skip link, focus rings, range sliders, and buttons are usable without a mouse.

---

## Phase 6 — telling the story without spinning it

Interviewers care whether you can explain **why PPO lost** as clearly as a win. Use [INTERVIEW_QA.md](INTERVIEW_QA.md). The Definition of Done is: tests green, Docker runs pytest, dashboard builds from JSON only, and you can walk every module in your own words.

---

## How to run the finished project

```bash
pip install -e ".[dev]"
pytest
ruff check src tests
bash scripts/run_all.sh   # train + evaluate + export (slow; needs GPU-less CPU time)

cd dashboard && npm install && npm run dev
```
