"""Tests for ASAP, cheapest-hours, and EDF heuristics."""

import numpy as np

from chargewise.baselines import schedule_asap, schedule_cheapest, schedule_edf
from chargewise.config import load_config
from chargewise.env import ChargingEnv
from chargewise.metrics import compute_day_metrics


def _day(seed: int = 0):
    env = ChargingEnv()
    env.reset(seed=seed)
    return env


def test_asap_delivers_energy_earliest() -> None:
    """ASAP cumulative energy at early hours should dominate cheapest's."""
    env = _day(10)
    asap = schedule_asap(env.sessions, env.n_ports, env.max_rate_kw, env.station_limit_kw)
    cheap = schedule_cheapest(
        env.prices, env.sessions, env.n_ports, env.max_rate_kw, env.station_limit_kw
    )
    # Compare cumulative delivered energy over the first 6 hours.
    asap_early = float(asap[:6].sum())
    cheap_early = float(cheap[:6].sum())
    assert asap_early >= cheap_early - 1e-6


def test_cheapest_never_charges_outside_window() -> None:
    """Power on a port only when some car is present (never into an empty plug)."""
    env = _day(20)
    sched = schedule_cheapest(
        env.prices, env.sessions, env.n_ports, env.max_rate_kw, env.station_limit_kw
    )
    for hour in range(24):
        for port in range(env.n_ports):
            if sched[hour, port] <= 1e-12:
                continue
            present = any(
                s.port == port and s.arrival <= hour < s.departure for s in env.sessions
            )
            assert present, (hour, port)


def test_edf_respects_station_limit() -> None:
    cfg = load_config()
    limit = cfg["station"]["station_limit_kw"]
    env = _day(30)
    sched = schedule_edf(env.sessions, env.n_ports, env.max_rate_kw, env.station_limit_kw)
    assert np.max(sched.sum(axis=1)) <= limit + 1e-6


def test_heuristics_respect_port_max_and_no_overcharge() -> None:
    env = _day(40)
    for name, sched in [
        ("asap", schedule_asap(env.sessions, env.n_ports, env.max_rate_kw, env.station_limit_kw)),
        (
            "cheapest",
            schedule_cheapest(
                env.prices, env.sessions, env.n_ports, env.max_rate_kw, env.station_limit_kw
            ),
        ),
        ("edf", schedule_edf(env.sessions, env.n_ports, env.max_rate_kw, env.station_limit_kw)),
    ]:
        assert np.max(sched) <= env.max_rate_kw + 1e-6, name
        for s in env.sessions:
            delivered = float(sched[s.arrival : s.departure, s.port].sum())
            assert delivered <= s.energy_kwh + 1e-5, name


def test_edf_prefers_earlier_deadline_when_contending() -> None:
    """Two cars, one leaves sooner — EDF should fill the urgent car first."""
    from chargewise.sessions import CarSession

    sessions = [
        CarSession(port=0, arrival=0, departure=3, energy_kwh=20.0),
        CarSession(port=1, arrival=0, departure=10, energy_kwh=20.0),
    ]
    # Station limit allows only one full port (11 kW).
    sched = schedule_edf(sessions, n_ports=2, max_rate_kw=11.0, station_limit_kw=11.0)
    assert sched[0, 0] >= sched[0, 1] - 1e-9
    m = compute_day_metrics(sched, np.ones(24) * 0.1, sessions, unmet_penalty=1.0)
    assert m.unmet_kwh >= 0.0
