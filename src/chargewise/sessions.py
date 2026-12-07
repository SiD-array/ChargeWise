"""Synthetic EV charging sessions for one station-day.

Sessions are **synthetic** and always feasible: energy needed never exceeds
``feasibility_factor * max_rate_kw * dwell_hours``. Ports never overlap.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any

import numpy as np

HOURS_PER_DAY = 24


@dataclass(frozen=True)
class CarSession:
    """One car plugged into a single port for a contiguous dwell window."""

    port: int
    arrival: int  # inclusive hour index [0, 23]
    departure: int  # exclusive hour index; car leaves at this hour (1..24)
    energy_kwh: float

    def dwell_hours(self) -> int:
        return self.departure - self.arrival

    def to_dict(self) -> dict[str, int | float]:
        return asdict(self)


def _sample_session_on_port(
    rng: np.random.Generator,
    port: int,
    earliest: int,
    session_cfg: dict[str, Any],
    max_rate_kw: float,
) -> CarSession | None:
    """Sample one session that starts at or after ``earliest``. None if no room."""
    arr_min = int(session_cfg.get("arrival_hour_min", 0))
    arr_max = int(session_cfg.get("arrival_hour_max", 20))
    dwell_min = int(session_cfg.get("dwell_hours_min", 2))
    dwell_max = int(session_cfg.get("dwell_hours_max", 12))
    e_min = float(session_cfg.get("energy_kwh_min", 5.0))
    e_max = float(session_cfg.get("energy_kwh_max", 40.0))
    factor = float(session_cfg.get("energy_feasibility_factor", 0.9))

    start_lo = max(arr_min, earliest)
    start_hi = arr_max
    # Need at least dwell_min hours before end of day (departure <= 24).
    start_hi = min(start_hi, HOURS_PER_DAY - dwell_min)
    if start_lo > start_hi:
        return None

    arrival = int(rng.integers(start_lo, start_hi + 1))
    max_dwell = min(dwell_max, HOURS_PER_DAY - arrival)
    if max_dwell < dwell_min:
        return None
    dwell = int(rng.integers(dwell_min, max_dwell + 1))
    departure = arrival + dwell

    feasible_cap = factor * max_rate_kw * dwell
    hi = min(e_max, feasible_cap)
    lo = min(e_min, hi)
    if hi <= lo:
        energy = float(hi)
    else:
        energy = float(rng.uniform(lo, hi))

    return CarSession(port=port, arrival=arrival, departure=departure, energy_kwh=energy)


def generate_day_sessions(
    rng: np.random.Generator,
    n_ports: int,
    max_rate_kw: float,
    session_cfg: dict[str, Any] | None = None,
) -> list[CarSession]:
    """Generate 1–2 non-overlapping sessions per port for one day."""
    cfg = session_cfg or {}
    per_min = int(cfg.get("sessions_per_port_min", 1))
    per_max = int(cfg.get("sessions_per_port_max", 2))
    sessions: list[CarSession] = []

    for port in range(n_ports):
        n = int(rng.integers(per_min, per_max + 1))
        earliest = 0
        for _ in range(n):
            sess = _sample_session_on_port(rng, port, earliest, cfg, max_rate_kw)
            if sess is None:
                break
            sessions.append(sess)
            earliest = sess.departure  # next session starts after this one ends

    sessions.sort(key=lambda s: (s.port, s.arrival))
    return sessions


def sessions_active_at(
    sessions: list[CarSession],
    hour: int,
) -> dict[int, CarSession]:
    """Map port -> session for cars present during ``hour`` (arrival <= h < departure)."""
    active: dict[int, CarSession] = {}
    for s in sessions:
        if s.arrival <= hour < s.departure:
            active[s.port] = s
    return active
