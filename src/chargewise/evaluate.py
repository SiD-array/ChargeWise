"""Evaluate charging methods on fixed synthetic test days.

Train and test seed spaces stay separate (see config.evaluation.test_seed_start).
PPO evaluation is wired in Phase 3; Phase 2 covers heuristics + oracle.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any

import numpy as np

from chargewise.baselines import rollout_heuristic
from chargewise.config import load_config, project_root
from chargewise.env import ChargingEnv
from chargewise.metrics import DayMetrics, compute_day_metrics, summarize_method
from chargewise.oracle import schedule_oracle
from chargewise.sessions import CarSession

ScheduleFn = Callable[..., np.ndarray]


def day_seed(test_seed_start: int, day_index: int) -> int:
    return int(test_seed_start) + int(day_index)


def materialize_day(env: ChargingEnv, seed: int) -> tuple[np.ndarray, list[CarSession]]:
    """Reset env on ``seed`` and return (prices, sessions) for offline planners."""
    env.reset(seed=seed)
    return env.prices.copy(), list(env.sessions)


def schedule_for_method(
    method: str,
    prices: np.ndarray,
    sessions: Sequence[CarSession],
    env: ChargingEnv,
) -> np.ndarray:
    """Build a (24, n_ports) schedule for a named method (no PPO in Phase 2)."""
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
    raise ValueError(f"Unsupported method in Phase 2 evaluate: {method}")


def evaluate_days(
    methods: Sequence[str],
    n_days: int,
    *,
    config: dict[str, Any] | None = None,
    test_seed_start: int | None = None,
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
            sched = schedule_for_method(method, prices, sessions, env)
            # Sanity: never exceed station limit (numerical tolerance).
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
    with summary_path.open("w", encoding="utf-8") as f:
        json.dump(
            {
                "methods": result["methods"],
                "n_days": result["n_days"],
                "test_seed_start": result["test_seed_start"],
                "unmet_penalty": result["unmet_penalty"],
                "summary": result["summary"],
                "note": "Synthetic prices and sessions. Oracle is an offline upper bound.",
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
    """CLI: evaluate heuristics + oracle on config.evaluation.n_test_days."""
    cfg = load_config()
    methods = [m for m in cfg["methods"] if m != "ppo"]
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
