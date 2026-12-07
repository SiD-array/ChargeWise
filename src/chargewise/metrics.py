"""Day-level and aggregate metrics for charging schedules.

Every public number in the README/dashboard must eventually come from these
computations over real schedules — never hand-typed.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import asdict, dataclass
from typing import Any

import numpy as np

from chargewise.sessions import CarSession

HOURS_PER_DAY = 24


@dataclass(frozen=True)
class DayMetrics:
    """Metrics for one method on one day."""

    cost: float
    unmet_kwh: float
    objective: float  # cost + unmet_penalty * unmet_kwh
    pct_fully_charged: float
    peak_load_kw: float
    energy_delivered_kwh: float
    n_cars: int
    n_fully_charged: int

    def to_dict(self) -> dict[str, float | int]:
        return asdict(self)


def compute_day_metrics(
    schedule: np.ndarray,
    prices: np.ndarray,
    sessions: Sequence[CarSession],
    unmet_penalty: float,
    *,
    fully_charged_tol: float = 1e-3,
) -> DayMetrics:
    """Score a (24, n_ports) kW schedule against prices and sessions."""
    schedule = np.asarray(schedule, dtype=np.float64)
    prices = np.asarray(prices, dtype=np.float64)
    assert schedule.shape[0] == HOURS_PER_DAY
    assert prices.shape == (HOURS_PER_DAY,)

    cost = float(np.sum(schedule.sum(axis=1) * prices))
    peak = float(np.max(schedule.sum(axis=1))) if schedule.size else 0.0

    unmet_total = 0.0
    delivered_total = 0.0
    n_full = 0
    for s in sessions:
        delivered = float(np.sum(schedule[s.arrival : s.departure, s.port]))
        delivered_total += delivered
        unmet = max(0.0, float(s.energy_kwh) - delivered)
        unmet_total += unmet
        if unmet <= fully_charged_tol:
            n_full += 1

    n_cars = len(sessions)
    pct = (100.0 * n_full / n_cars) if n_cars else 100.0
    objective = cost + float(unmet_penalty) * unmet_total
    return DayMetrics(
        cost=cost,
        unmet_kwh=unmet_total,
        objective=objective,
        pct_fully_charged=pct,
        peak_load_kw=peak,
        energy_delivered_kwh=delivered_total,
        n_cars=n_cars,
        n_fully_charged=n_full,
    )


def mean_and_ci95(values: Sequence[float]) -> dict[str, float]:
    """Sample mean and normal-approx 95% CI for the mean."""
    arr = np.asarray(values, dtype=np.float64)
    n = len(arr)
    if n == 0:
        return {"mean": float("nan"), "ci95_low": float("nan"), "ci95_high": float("nan"), "n": 0}
    mean = float(np.mean(arr))
    if n == 1:
        return {"mean": mean, "ci95_low": mean, "ci95_high": mean, "n": 1}
    se = float(np.std(arr, ddof=1) / np.sqrt(n))
    half = 1.96 * se
    return {"mean": mean, "ci95_low": mean - half, "ci95_high": mean + half, "n": n}


def pct_saving_vs_baseline(value: float, baseline: float) -> float:
    """Percent saving of ``value`` vs ``baseline`` (positive => cheaper/better objective)."""
    if abs(baseline) < 1e-12:
        return 0.0
    return float(100.0 * (baseline - value) / baseline)


def summarize_method(
    day_metrics: Sequence[DayMetrics],
    asap_objectives: Sequence[float] | None = None,
) -> dict[str, Any]:
    """Aggregate per-day metrics into means + 95% CIs (and optional % saving vs ASAP)."""
    keys = ["cost", "unmet_kwh", "objective", "pct_fully_charged", "peak_load_kw"]
    summary: dict[str, Any] = {}
    for key in keys:
        vals = [float(getattr(m, key)) for m in day_metrics]
        summary[key] = mean_and_ci95(vals)

    if asap_objectives is not None:
        savings = [
            pct_saving_vs_baseline(m.objective, asap_obj)
            for m, asap_obj in zip(day_metrics, asap_objectives, strict=True)
        ]
        summary["pct_saving_vs_asap"] = mean_and_ci95(savings)
    return summary
