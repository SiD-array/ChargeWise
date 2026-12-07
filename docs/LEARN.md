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

## How to run what exists today (Phase 0)

```bash
pip install -e ".[dev]"
pytest
ruff check src tests
```

More commands appear after each phase.
