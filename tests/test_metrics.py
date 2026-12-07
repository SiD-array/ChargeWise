"""Unit tests for metrics with hand-computed examples."""

import numpy as np

from chargewise.metrics import (
    compute_day_metrics,
    mean_and_ci95,
    pct_saving_vs_baseline,
)
from chargewise.sessions import CarSession


def test_mean_and_ci95_hand_computed() -> None:
    # mean(1,3,5)=3; sample std=2; se=2/sqrt(3); half=1.96*se
    stats = mean_and_ci95([1.0, 3.0, 5.0])
    assert stats["mean"] == 3.0
    se = 2.0 / np.sqrt(3.0)
    assert abs(stats["ci95_low"] - (3.0 - 1.96 * se)) < 1e-9
    assert abs(stats["ci95_high"] - (3.0 + 1.96 * se)) < 1e-9


def test_pct_saving_vs_baseline() -> None:
    assert pct_saving_vs_baseline(80.0, 100.0) == 20.0
    assert pct_saving_vs_baseline(100.0, 100.0) == 0.0


def test_compute_day_metrics_hand_example() -> None:
    # One car on port 0: needs 10 kWh, present hours 0-1 (2 hours).
    # Schedule: 6 kW then 4 kW. Price 0.10 then 0.20.
    # cost = 6*0.1 + 4*0.2 = 1.4; unmet=0; peak=6
    prices = np.zeros(24)
    prices[0] = 0.10
    prices[1] = 0.20
    schedule = np.zeros((24, 4))
    schedule[0, 0] = 6.0
    schedule[1, 0] = 4.0
    sessions = [CarSession(port=0, arrival=0, departure=2, energy_kwh=10.0)]
    m = compute_day_metrics(schedule, prices, sessions, unmet_penalty=1.0)
    assert abs(m.cost - 1.4) < 1e-9
    assert m.unmet_kwh == 0.0
    assert abs(m.objective - 1.4) < 1e-9
    assert m.pct_fully_charged == 100.0
    assert m.peak_load_kw == 6.0
    assert m.energy_delivered_kwh == 10.0


def test_unmet_counts_in_objective() -> None:
    prices = np.ones(24) * 0.1
    schedule = np.zeros((24, 4))
    sessions = [CarSession(port=0, arrival=0, departure=2, energy_kwh=10.0)]
    m = compute_day_metrics(schedule, prices, sessions, unmet_penalty=2.0)
    assert m.cost == 0.0
    assert m.unmet_kwh == 10.0
    assert m.objective == 20.0
    assert m.pct_fully_charged == 0.0
