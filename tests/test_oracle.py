"""Tests for the offline Oracle LP (unfair upper bound)."""

import numpy as np

from chargewise.baselines import schedule_asap, schedule_cheapest, schedule_edf
from chargewise.env import ChargingEnv
from chargewise.metrics import compute_day_metrics
from chargewise.oracle import schedule_oracle
from chargewise.sessions import CarSession


def test_oracle_respects_limits_and_energy() -> None:
    env = ChargingEnv()
    env.reset(seed=50)
    sched = schedule_oracle(
        env.prices,
        env.sessions,
        env.n_ports,
        env.max_rate_kw,
        env.station_limit_kw,
        env.unmet_penalty,
    )
    assert np.max(sched.sum(axis=1)) <= env.station_limit_kw + 1e-5
    assert np.max(sched) <= env.max_rate_kw + 1e-5
    for s in env.sessions:
        delivered = float(sched[s.arrival : s.departure, s.port].sum())
        assert delivered <= s.energy_kwh + 1e-4


def test_oracle_cost_leq_others_when_all_fully_charge() -> None:
    """On days where every method finishes every car, oracle cost is minimal."""
    env = ChargingEnv()
    found = False
    for seed in range(200):
        env.reset(seed=seed)
        prices, sessions = env.prices, env.sessions
        kwargs = dict(
            n_ports=env.n_ports,
            max_rate_kw=env.max_rate_kw,
            station_limit_kw=env.station_limit_kw,
        )
        schedules = {
            "asap": schedule_asap(sessions, **kwargs),
            "cheapest": schedule_cheapest(prices, sessions, **kwargs),
            "edf": schedule_edf(sessions, **kwargs),
            "oracle": schedule_oracle(
                prices, sessions, unmet_penalty=env.unmet_penalty, **kwargs
            ),
        }
        metrics = {
            name: compute_day_metrics(sched, prices, sessions, env.unmet_penalty)
            for name, sched in schedules.items()
        }
        if all(m.unmet_kwh <= 1e-3 for m in metrics.values()):
            found = True
            oracle_cost = metrics["oracle"].cost
            for name, m in metrics.items():
                if name == "oracle":
                    continue
                assert oracle_cost <= m.cost + 1e-3, (seed, name, oracle_cost, m.cost)
            break
    assert found, "Could not find a fully-charged day in seeds 0..199"


def test_oracle_beats_naive_on_hand_instance() -> None:
    """Cheap night hour vs expensive day — oracle should charge at night."""
    prices = np.ones(24) * 1.0
    prices[0] = 0.05
    prices[1] = 0.05
    sessions = [CarSession(port=0, arrival=0, departure=4, energy_kwh=10.0)]
    sched = schedule_oracle(
        prices,
        sessions,
        n_ports=1,
        max_rate_kw=11.0,
        station_limit_kw=30.0,
        unmet_penalty=1.0,
    )
    # Should put essentially all energy in hours 0–1.
    assert sched[0, 0] + sched[1, 0] >= 10.0 - 1e-4
    assert sched[2, 0] + sched[3, 0] <= 1e-4
    m = compute_day_metrics(sched, prices, sessions, unmet_penalty=1.0)
    assert m.unmet_kwh <= 1e-4
    assert abs(m.cost - 10.0 * 0.05) < 1e-3
