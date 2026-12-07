# ChargeWise

**Reinforcement learning for smart EV charging** — schedule when cars charge to cut electricity cost without leaving anyone short of energy before departure.

> **Synthetic data by default.** Electricity prices and car sessions are generated for reproducible experiments. Results shown in this README and the dashboard come from actual evaluation runs (`results/*.json`), never hard-coded.

## Why this exists

Hourly electricity prices change, and charging stations have a site-wide power limit. Deciding *when* each car charges is a scheduling / resource-allocation problem — the same family of decisions RL is used for in industry (including manufacturing). ChargeWise is a small, honest, portfolio-ready version of that idea with an interactive dashboard anyone can explore.

## Status

| Phase | Description | Status |
|-------|-------------|--------|
| 0 | Repo scaffold, config, CI, docs stub | done |
| 1 | Prices, sessions, Gymnasium environment | done |
| 2 | Baselines + Oracle LP + metrics | done |
| 3 | PPO training + 100-day evaluation | done |
| 4 | Dashboard data export | done |
| 5 | Interactive React dashboard | done |
| 6 | Polish, Docker, deploy, interview Q&A | pending |

## Concept (preview)

```mermaid
flowchart LR
  subgraph Day["One day = 24 hourly steps"]
    P[Day-ahead prices]
    S[Car sessions on 4 ports]
    A[Action: off / 50% / 100% per port]
    R[Reward: -cost - unmet penalty]
  end
  P --> Env[ChargeWise Env]
  S --> Env
  Env --> A
  A --> R
  Agent[PPO / heuristics / Oracle] --> A
```

## Methods compared

1. **ASAP** — charge as soon as a car arrives  
2. **Cheapest-hours** — fill the cheapest hours before departure  
3. **EDF** — earliest deadline first under the site power limit  
4. **Oracle** — offline LP upper bound (not a fair competitor; labeled as such)  
5. **PPO** — Stable-Baselines3 agent trained on synthetic days  

## Quick start (after Phase 0)

Requires **Python 3.11** (not 3.12+ for pinned torch/SB3 wheels on Windows).

```bash
# Prefer the 3.11 launcher on Windows if multiple Pythons are installed:
py -3.11 -m venv .venv
# macOS / Linux (with python3.11 on PATH):
# python3.11 -m venv .venv

# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
pip install -e ".[dev]"

pytest
ruff check src tests
```

Full pipeline (train → evaluate → export dashboard data) will live in `scripts/run_all.sh` after later phases.

## Project layout

```
chargewise/
  config/default.yaml       # seeds, station limits, reward, train/eval
  src/chargewise/           # environment, baselines, train, evaluate, export
  tests/
  results/                  # generated metrics & schedules (committed)
  dashboard/                # Vite + React + TypeScript (Phase 5)
  docs/LEARN.md             # plain-English RL primer
  docs/INTERVIEW_QA.md      # interview prep (Phase 6)
```

## Results

**Synthetic** prices and sessions. Numbers from actual runs (`results/summary.json`, 100 fixed test days). **Oracle is an offline upper bound**, not a fair competitor.

| Method | Objective mean (95% CI) | Unmet kWh mean | % saving vs ASAP |
|--------|-------------------------|----------------|------------------|
| ASAP | 16.82 [15.90, 17.74] | 0.00 | 0% |
| Cheapest-hours | 13.70 [12.97, 14.44] | ~0.00 | ~18.0% |
| EDF | 16.82 [15.90, 17.74] | 0.00 | ~0% |
| **PPO** | **16.83 [15.92, 17.75]** | **0.07** | **~0% (does not beat ASAP)** |
| Oracle (unfair) | 13.69 [12.96, 14.42] | 0.00 | ~18.1% |

**Honest takeaway:** After 500k PPO steps (and a short hyperparameter tune), the learned policy roughly matches ASAP/EDF on objective and **does not beat the cheapest-hours heuristic** on any of the 100 test days (0/100). Cheapest ≈ Oracle here. Ablation (`results/learning_curve.json`): training with a **low** unmet penalty leaves more unmet energy than training with a **high** penalty.

Objective = electricity cost + `unmet_penalty` × unmet kWh. Regenerate with `python -m chargewise.train` then `python -m chargewise.evaluate`.

## License

MIT — see [LICENSE](LICENSE).

## Dashboard

Interactive static site (Vite + React + TypeScript). **All numbers load from** `dashboard/public/data/*.json` — nothing is hard-coded.

```bash
cd dashboard
npm install
npm run dev      # http://localhost:5173
npm run build    # production build in dashboard/dist
```

## Learn more

- [docs/LEARN.md](docs/LEARN.md) — RL concepts for this project  
- Live dashboard — _link added after Vercel deploy (Phase 6)_
