"""Tests for synthetic car session generation."""

import numpy as np

from chargewise.config import load_config
from chargewise.sessions import generate_day_sessions, sessions_active_at


def test_sessions_cover_all_ports_and_no_overlap() -> None:
    cfg = load_config()
    sessions = generate_day_sessions(
        np.random.default_rng(42),
        n_ports=cfg["station"]["n_ports"],
        max_rate_kw=cfg["station"]["max_rate_kw"],
        session_cfg=cfg["session"],
    )
    ports = {s.port for s in sessions}
    assert ports == set(range(cfg["station"]["n_ports"]))

    by_port: dict[int, list] = {}
    for s in sessions:
        by_port.setdefault(s.port, []).append(s)
    for port_sessions in by_port.values():
        ordered = sorted(port_sessions, key=lambda s: s.arrival)
        assert 1 <= len(ordered) <= 2
        for i in range(len(ordered) - 1):
            assert ordered[i].departure <= ordered[i + 1].arrival


def test_energy_is_feasible() -> None:
    cfg = load_config()
    max_rate = cfg["station"]["max_rate_kw"]
    factor = cfg["session"]["energy_feasibility_factor"]
    sessions = generate_day_sessions(
        np.random.default_rng(99),
        n_ports=4,
        max_rate_kw=max_rate,
        session_cfg=cfg["session"],
    )
    for s in sessions:
        assert s.energy_kwh <= factor * max_rate * s.dwell_hours() + 1e-9
        assert s.departure <= 24
        assert s.arrival < s.departure


def test_same_seed_same_sessions() -> None:
    cfg = load_config()
    kwargs = dict(
        n_ports=4,
        max_rate_kw=cfg["station"]["max_rate_kw"],
        session_cfg=cfg["session"],
    )
    a = generate_day_sessions(np.random.default_rng(5), **kwargs)
    b = generate_day_sessions(np.random.default_rng(5), **kwargs)
    assert [s.to_dict() for s in a] == [s.to_dict() for s in b]


def test_sessions_active_at() -> None:
    cfg = load_config()
    sessions = generate_day_sessions(
        np.random.default_rng(1),
        n_ports=4,
        max_rate_kw=11.0,
        session_cfg=cfg["session"],
    )
    for hour in range(24):
        active = sessions_active_at(sessions, hour)
        for port, s in active.items():
            assert s.port == port
            assert s.arrival <= hour < s.departure
