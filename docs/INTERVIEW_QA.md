# ChargeWise — Interview Q&A

Answers below match the **actual** evaluation in `results/summary.json` and `results/learning_curve.json` (100 synthetic test days, unmet penalty = $1/kWh). Update this file if you re-run training/eval and the story changes.

---

### 1. What problem does ChargeWise solve?

A small charging station with **4 ports** and a **30 kW site limit** must decide each hour how hard to charge plugged-in EVs. Electricity prices change hourly. The goal is to **minimize cost** while still finishing each car before it leaves. It is a tiny version of industrial scheduling / resource allocation.

### 2. Why reinforcement learning?

Charging is **sequential**: charging now uses cheap (or expensive) hours and shared capacity that later cars need. RL learns a **policy** from simulated days. We still compare to heuristics and an Oracle — RL is not assumed to win.

### 3. What is the environment, observation, action, and reward?

- **Environment:** Gymnasium day MDP, 24 hourly steps, synthetic prices + sessions.  
- **Observation:** hour (sin/cos), full day price vector, per-port occupancy / remaining energy / time left / last level.  
- **Action:** `MultiDiscrete([3]×4)` → off / 50% / 100% of 11 kW per port. Empty ports ignored; excess demand scaled to the 30 kW cap.  
- **Reward:** `−cost` each hour; at departure, `−unmet_penalty × unmet_kWh`.

### 4. Why is the station limit 30 kW if 4×11 = 44 kW?

So cars **compete**. Without a binding site limit, “charge whenever” is easier and scheduling matters less. The proportional scale-down when requests exceed 30 kW is documented in the env.

### 5. Why day-ahead prices known for the whole day?

It matches a simplified day-ahead market and lets fair offline methods (cheapest-hours, Oracle) use the same information. A real system would face forecast error — called out in Limitations.

### 6. Why compare ASAP, Cheapest, EDF, and Oracle?

Baselines answer: “Did we need RL?”  
- **ASAP** — greedy completion.  
- **Cheapest-hours** — price-aware greedy.  
- **EDF** — deadline-aware under the site cap.  
- **Oracle** — LP upper bound with full foresight and continuous kW (**unfair**).

### 7. What were the real results?

On 100 fixed test days (objective = cost + penalty × unmet):

| Method | Objective mean (approx.) |
|--------|---------------------------|
| Cheapest-hours | **13.70** |
| Oracle (unfair) | **13.69** |
| ASAP / EDF | **~16.82** |
| PPO | **~16.83** |

PPO roughly matched ASAP/EDF and **did not beat Cheapest** (0/100 days). Cheapest ≈ Oracle. See `results/summary.json`.

### 8. Why didn’t PPO beat the heuristics?

Cheapest-hours **directly** allocates the globally cheapest feasible slots under constraints. PPO must discover similar behavior via trial-and-error with **discrete** actions and a high unmet penalty that favors “finish cars” (ASAP-like) over fine cost timing. After 500k steps and a short tune, that gap remained — we report it honestly.

### 9. How did you design the reward? What was the ablation?

Default `unmet_penalty = 1.0` $/kWh ≫ typical prices (~0.08–0.30), so unfinished cars dominate the objective. Ablation (100k steps each): **low (0.3)** → higher unmet (~0.57 kWh mean); **high (1.0)** → much less unmet (~0.04 kWh). High penalty improves completion; it does not by itself invent cheapest-hour timing.

### 10. How do you keep train and test honest?

Training days use `train_day_seed_offset` (10_000+). Evaluation uses `test_seed_start = 1_000_000` for 100 fixed days. Seeds never overlap. Numbers in the README/dashboard come from exported JSON, not typed constants.

### 11. What does a 95% confidence interval mean here?

For each method we report the **sample mean** of a metric over 100 days and a normal-approx 95% CI for that mean (`mean ± 1.96·SE`). It quantifies uncertainty from a finite set of synthetic days — not a guarantee about the real grid.

### 12. Is the Oracle a fair competitor?

**No.** It solves a linear program with continuous power and full knowledge of all sessions and prices. We label it an **upper bound** everywhere (README, dashboard, docs).

### 13. Synthetic data — isn’t that a weakness?

It is a deliberate trade-off: reproducibility, no privacy issues, fast iteration. We label it **synthetic** on the README and dashboard. Stretch goal: optional real price CSV (off by default).

### 14. What would you change if you had another week?

Richer actions or continuous rates for the agent; curriculum / imitation from cheapest-hours; uncertain arrivals; multi-site; real tariffs; longer training with better exploration; maybe constrained RL or MPC hybrid. Also more diagnostics on *when* PPO matches ASAP vs when it defers.

### 15. How would you explain this project in 60 seconds?

“ChargeWise is a Gymnasium EV charging station where prices and cars are synthetic. I compare ASAP, cheapest-hours, EDF, PPO, and an unfair Oracle LP on 100 held-out days. Cheapest nearly matches the Oracle; PPO matched ASAP and did not beat cheapest — which I show in an interactive dashboard that only reads evaluation JSON. The point is honest RL experiment design, not a fake win.”
