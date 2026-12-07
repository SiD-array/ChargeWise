# ChargeWise

**Reinforcement learning for smart EV charging** — schedule when cars charge to cut electricity cost without leaving cars short before departure.

> **Synthetic data by default.** Prices and car sessions are generated. Every number in this README and the dashboard comes from actual runs (`results/*.json` → `dashboard/public/data/`), never hard-coded.

**Repo:** [github.com/SiD-array/ChargeWise](https://github.com/SiD-array/ChargeWise)  
**Live dashboard:** [https://dashboard-8vgh.vercel.app/](https://dashboard-8vgh.vercel.app/)

## Why this exists

Hourly electricity prices change, and stations have a site-wide power limit. Deciding *when* each car charges is a scheduling / resource-allocation problem — the same family of decisions RL is used for in industry. ChargeWise is a small, **honest**, portfolio-ready version with an interactive dashboard.

## Concept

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

- **4 ports**, **11 kW** each, **30 kW** site limit (binding).
- **Synthetic** day-ahead prices + 1–2 non-overlapping sessions per port.
- Methods: ASAP · Cheapest-hours · EDF · PPO · Oracle (offline LP, **unfair upper bound**).

## Results (100 synthetic test days)

From `results/summary.json`. Objective = electricity cost + `unmet_penalty`×unmet kWh (`unmet_penalty=1.0`).

| Method | Objective mean (95% CI) | Unmet kWh mean | % saving vs ASAP |
|--------|-------------------------|----------------|------------------|
| ASAP | 16.82 [15.90, 17.74] | 0.00 | 0% |
| Cheapest-hours | 13.70 [12.97, 14.44] | ~0.00 | ~18.0% |
| EDF | 16.82 [15.90, 17.74] | 0.00 | ~0% |
| **PPO** | **16.83 [15.92, 17.75]** | **0.07** | **~0%** |
| Oracle (unfair) | 13.69 [12.96, 14.42] | 0.00 | ~18.1% |

**Honest takeaway:** After 500k PPO steps (plus a short tune), the learned policy roughly matches ASAP/EDF and **does not beat cheapest-hours on any of 100 days (0/100)**. Cheapest ≈ Oracle. Ablation: low unmet penalty → more unmet energy than high penalty (`results/learning_curve.json`).

## Quick start

Requires **Python 3.11**.

```bash
py -3.11 -m venv .venv          # or: python3.11 -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate

pip install -r requirements.txt
pip install -e ".[dev]"

pytest
ruff check src tests
```

### Full pipeline (train → evaluate → export)

```bash
# macOS / Linux / Git Bash
bash scripts/run_all.sh

# Or step by step (any OS):
python -m chargewise.train
python -m chargewise.evaluate
python -m chargewise.export_dashboard
```

### Dashboard

```bash
cd dashboard
npm install
npm run dev      # http://localhost:5173
npm run build
```

### Docker

The image installs **CPU-only** PyTorch (much smaller than the CUDA wheel). Make sure Docker Desktop is running, then:

```bash
docker build -t chargewise .
docker run --rm chargewise        # runs pytest
```

If the build fails with a download timeout, retry the same `docker build` command — pip will resume what it can.

### Deploy dashboard to Vercel

See [docs/DEPLOY_VERCEL.md](docs/DEPLOY_VERCEL.md). Short version: import the GitHub repo on Vercel, set **Root Directory** to `dashboard`, build `npm run build`, output `dist`. Then paste the live URL into the top of this README.

## Project layout

```
config/default.yaml
src/chargewise/     # prices, sessions, env, baselines, oracle, train, evaluate, export
tests/
results/            # committed metrics, schedules, learning curve
dashboard/          # Vite + React + TS + Tailwind + ECharts
docs/LEARN.md
docs/INTERVIEW_QA.md
scripts/run_all.sh
Dockerfile
.github/workflows/ci.yml
```

## Docs

- [docs/LEARN.md](docs/LEARN.md) — plain-English RL primer for this project  
- [docs/INTERVIEW_QA.md](docs/INTERVIEW_QA.md) — 15 interview questions with honest answers  

## License

MIT — see [LICENSE](LICENSE).
