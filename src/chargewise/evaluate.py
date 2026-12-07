"""Evaluate charging methods on fixed synthetic test days.

Train and test seed spaces stay separate (see config.evaluation.test_seed_start).
"""

from __future__ import annotations

import json
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import numpy as np
from stable_baselines3 import PPO

from chargewise.baselines import rollout_heuristic
from chargewise.config import load_config, project_root
from chargewise.env import ChargingEnv
from chargewise.metrics import DayMetrics, compute_day_metrics, summarize_method
from chargewise.oracle import schedule_oracle
from chargewise.prices import HOURS_PER_DAY
from chargewise.sessions import CarSession


def day_seed(test_seed_start: int, day_index: int) -> int:
    return int(test_seed_start) + int(day_index)


def materialize_day(env: ChargingEnv, seed: int) -> tuple[np.ndarray, list[CarSession]]:
    """Reset env on ``seed`` and return (prices, sessions) for offline planners."""
    env.reset(seed=seed)
    return env.prices.copy(), list(env.sessions)


def load_ppo_model(model_path: Path | str | None = None) -> PPO:
    """Load a saved PPO zip from ``results/models/ppo.zip`` by default."""
    cfg = load_config()
    if model_path:
        path = Path(model_path)
    else:
        path = project_root() / cfg["training"]["model_dir"] / "ppo.zip"
    if not path.is_file():
        alt = path.with_suffix(".zip") if path.suffix != ".zip" else path
        if not alt.is_file():
            raise FileNotFoundError(
                f"PPO model not found at {path}. Train first: python -m chargewise.train"
            )
        path = alt
    return PPO.load(str(path))


def schedule_ppo(model: PPO, env: ChargingEnv, seed: int) -> np.ndarray:
    """Roll out a deterministic PPO policy for one seeded day; return kW schedule."""
    obs, _info = env.reset(seed=seed)
    for _ in range(HOURS_PER_DAY):
        action, _ = model.predict(obs, deterministic=True)
        obs, _reward, terminated, truncated, _info = env.step(action)
        if terminated or truncated:
            break
    return env.power_schedule.copy()


def schedule_for_method(
    method: str,
    prices: np.ndarray,
    sessions: Sequence[CarSession],
    env: ChargingEnv,
) -> np.ndarray:
    """Build a (24, n_ports) schedule for an offline / heuristic method (not PPO)."""
    name = method.lower()
    if name in {"asap", "cheapest", "edf"}:
        return rollout_heuristic(
            name,
            prices,
            sessions,
            n_ports=env.n_ports,
            max_rate_kw=env.max_rate_kw,
            station_limit_kw=env.station_limit_kw,
        )
    if name == "oracle":
        return schedule_oracle(
            prices,
            sessions,
            n_ports=env.n_ports,
            max_rate_kw=env.max_rate_kw,
            station_limit_kw=env.station_limit_kw,
            unmet_penalty=env.unmet_penalty,
        )
    raise ValueError(f"Unsupported offline method: {method} (use schedule_ppo for ppo)")


def evaluate_days(
    methods: Sequence[str],
    n_days: int,
    *,
    config: dict[str, Any] | None = None,
    test_seed_start: int | None = None,
    ppo_model: PPO | None = None,
    ppo_model_path: Path | str | None = None,
) -> dict[str, Any]:
    """Run methods on ``n_days`` fixed seeds; return per-day + summary structures."""
    cfg = config if config is not None else load_config()
    seed0 = int(
        test_seed_start
        if test_seed_start is not None
        else cfg["evaluation"]["test_seed_start"]
    )
    env = ChargingEnv(config=cfg)
    methods = [m.lower() for m in methods]
    model = ppo_model
    if "ppo" in methods and model is None:
        model = load_ppo_model(ppo_model_path)

    days: list[dict[str, Any]] = []
    schedules: dict[str, list[list[list[float]]]] = {m: [] for m in methods}
    metrics: dict[str, list[DayMetrics]] = {m: [] for m in methods}

    for day_index in range(n_days):
        seed = day_seed(seed0, day_index)
        prices, sessions = materialize_day(env, seed)
        day_entry: dict[str, Any] = {
            "day_index": day_index,
            "seed": seed,
            "prices": prices.tolist(),
            "sessions": [s.to_dict() for s in sessions],
            "metrics": {},
        }
        for method in methods:
            if method == "ppo":
                assert model is not None
                sched = schedule_ppo(model, env, seed)
            else:
                sched = schedule_for_method(method, prices, sessions, env)
            peaks = sched.sum(axis=1)
            if np.any(peaks > env.station_limit_kw + 1e-5):
                raise AssertionError(
                    f"{method} day {day_index} exceeds station limit: {peaks.max()}"
                )
            dm = compute_day_metrics(sched, prices, sessions, env.unmet_penalty)
            metrics[method].append(dm)
            schedules[method].append(sched.tolist())
            day_entry["metrics"][method] = dm.to_dict()
        days.append(day_entry)

    asap_obj = [m.objective for m in metrics["asap"]] if "asap" in metrics else None
    summary = {
        m: summarize_method(metrics[m], asap_objectives=asap_obj if m != "asap" else None)
        for m in methods
    }
    if "asap" in summary:
        summary["asap"]["pct_saving_vs_asap"] = {
            "mean": 0.0,
            "ci95_low": 0.0,
            "ci95_high": 0.0,
            "n": n_days,
        }

    return {
        "methods": methods,
        "n_days": n_days,
        "test_seed_start": seed0,
        "unmet_penalty": env.unmet_penalty,
        "days": days,
        "schedules": schedules,
        "summary": summary,
    }


def _honest_notes(result: dict[str, Any]) -> list[str]:
    """Generate short data-backed notes (e.g. win counts) for README/dashboard."""
    notes: list[str] = [
        "Prices and car sessions are synthetic.",
        "Oracle sees the full day offline — treat it as an upper bound only.",
    ]
    days = result.get("days", [])
    methods = result.get("methods", [])
    if "ppo" in methods and "cheapest" in methods and days:
        wins = sum(
            1
            for d in days
            if d["metrics"]["ppo"]["objective"] < d["metrics"]["cheapest"]["objective"] - 1e-9
        )
        notes.append(
            f"PPO beat Cheapest-hours on {wins} of {len(days)} test days (objective)."
        )
    if "ppo" in methods and "asap" in methods and days:
        wins = sum(
            1
            for d in days
            if d["metrics"]["ppo"]["objective"] < d["metrics"]["asap"]["objective"] - 1e-9
        )
        notes.append(f"PPO beat ASAP on {wins} of {len(days)} test days (objective).")
    return notes


def save_evaluation(result: dict[str, Any], results_dir: Path | str | None = None) -> Path:
    """Write summary.json, per_day.json, and schedules under results/."""
    cfg = load_config()
    root = project_root()
    out = Path(results_dir) if results_dir else root / cfg["evaluation"]["results_dir"]
    out.mkdir(parents=True, exist_ok=True)
    schedules_dir = out / "schedules"
    schedules_dir.mkdir(parents=True, exist_ok=True)

    summary_path = out / "summary.json"
    per_day_path = out / "per_day.json"
    honest_notes = _honest_notes(result)
    with summary_path.open("w", encoding="utf-8") as f:
        json.dump(
            {
                "methods": result["methods"],
                "n_days": result["n_days"],
                "test_seed_start": result["test_seed_start"],
                "unmet_penalty": result["unmet_penalty"],
                "summary": result["summary"],
                "honest_notes": honest_notes,
                "note": (
                    "Synthetic prices and sessions. Oracle is an offline upper bound."
                ),
            },
            f,
            indent=2,
        )
    with per_day_path.open("w", encoding="utf-8") as f:
        json.dump({"days": result["days"]}, f, indent=2)

    for method, sched_list in result["schedules"].items():
        path = schedules_dir / f"{method}.json"
        with path.open("w", encoding="utf-8") as f:
            json.dump({"method": method, "schedules": sched_list}, f)

    return out


def main() -> None:
    """CLI: evaluate all configured methods (including PPO if the model exists)."""
    cfg = load_config()
    methods = list(cfg["methods"])
    model_path = project_root() / cfg["training"]["model_dir"] / "ppo.zip"
    if "ppo" in methods and not model_path.is_file():
        print(f"PPO model missing at {model_path}; skipping ppo.")
        methods = [m for m in methods if m != "ppo"]
    n_days = int(cfg["evaluation"]["n_test_days"])
    print(f"Evaluating {methods} on {n_days} synthetic test days...")
    result = evaluate_days(methods, n_days=n_days, config=cfg)
    out = save_evaluation(result)
    print(f"Wrote results to {out}")
    for method, summ in result["summary"].items():
        obj = summ["objective"]
        print(
            f"  {method:10s} objective mean={obj['mean']:.3f} "
            f"[{obj['ci95_low']:.3f}, {obj['ci95_high']:.3f}]"
        )


if __name__ == "__main__":
    main()
