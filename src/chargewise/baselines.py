"""Heuristic charging policies: ASAP, cheapest-hours, and EDF.

All return a continuous power schedule of shape (24, n_ports) in kW, already
respecting per-port max rate, the station limit, and no overcharge.
"""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np

from chargewise.sessions import CarSession

HOURS_PER_DAY = 24
SessionKey = tuple[int, int, int]  # port, arrival, departure


def _keys(sessions: Sequence[CarSession]) -> dict[SessionKey, CarSession]:
    return {(s.port, s.arrival, s.departure): s for s in sessions}


def _scale_to_limit(power: np.ndarray, station_limit_kw: float) -> np.ndarray:
    total = float(np.sum(power))
    if total > station_limit_kw + 1e-9:
        return power * (station_limit_kw / total)
    return power


def schedule_asap(
    sessions: Sequence[CarSession],
    n_ports: int,
    max_rate_kw: float,
    station_limit_kw: float,
) -> np.ndarray:
    """Charge every active car as hard as possible from arrival onward."""
    remaining = {k: float(s.energy_kwh) for k, s in _keys(sessions).items()}
    schedule = np.zeros((HOURS_PER_DAY, n_ports), dtype=np.float64)

    for hour in range(HOURS_PER_DAY):
        power = np.zeros(n_ports, dtype=np.float64)
        for key, s in _keys(sessions).items():
            if not (s.arrival <= hour < s.departure):
                continue
            if remaining[key] <= 1e-12:
                continue
            power[s.port] = min(max_rate_kw, remaining[key])
        power = _scale_to_limit(power, station_limit_kw)
        for key, s in _keys(sessions).items():
            if s.arrival <= hour < s.departure and power[s.port] > 0:
                give = min(power[s.port], remaining[key])
                power[s.port] = give
                remaining[key] -= give
        schedule[hour] = power
    return schedule


def schedule_cheapest(
    prices: np.ndarray,
    sessions: Sequence[CarSession],
    n_ports: int,
    max_rate_kw: float,
    station_limit_kw: float,
) -> np.ndarray:
    """Greedy: fill the globally cheapest feasible (session, hour) slots first.

    Respects per-port max rate and the station limit while allocating, so we
    do not plan independently and then smash into the site cap.
    """
    remaining = {k: float(s.energy_kwh) for k, s in _keys(sessions).items()}
    schedule = np.zeros((HOURS_PER_DAY, n_ports), dtype=np.float64)
    hourly_load = np.zeros(HOURS_PER_DAY, dtype=np.float64)

    slots: list[tuple[float, int, SessionKey, CarSession]] = []
    for key, s in _keys(sessions).items():
        for h in range(s.arrival, s.departure):
            slots.append((float(prices[h]), h, key, s))
    # Cheapest first; stable tie-break by hour then port.
    slots.sort(key=lambda t: (t[0], t[1], t[3].port))

    for _price, hour, key, s in slots:
        if remaining[key] <= 1e-12:
            continue
        room_station = station_limit_kw - hourly_load[hour]
        room_port = max_rate_kw - schedule[hour, s.port]
        give = min(remaining[key], room_station, room_port)
        if give <= 1e-12:
            continue
        schedule[hour, s.port] += give
        hourly_load[hour] += give
        remaining[key] -= give
    return schedule

def schedule_edf(
    sessions: Sequence[CarSession],
    n_ports: int,
    max_rate_kw: float,
    station_limit_kw: float,
) -> np.ndarray:
    """Earliest-deadline-first: under the site cap, serve cars that leave soonest."""
    remaining = {k: float(s.energy_kwh) for k, s in _keys(sessions).items()}
    schedule = np.zeros((HOURS_PER_DAY, n_ports), dtype=np.float64)

    for hour in range(HOURS_PER_DAY):
        active = [
            (key, s)
            for key, s in _keys(sessions).items()
            if s.arrival <= hour < s.departure and remaining[key] > 1e-12
        ]
        # Earliest departure first; tie-break by port for determinism.
        active.sort(key=lambda ks: (ks[1].departure, ks[1].port))
        budget = station_limit_kw
        power = np.zeros(n_ports, dtype=np.float64)
        for key, s in active:
            if budget <= 1e-12:
                break
            give = min(max_rate_kw, remaining[key], budget)
            power[s.port] = give
            remaining[key] -= give
            budget -= give
        schedule[hour] = power
    return schedule


def rollout_heuristic(
    name: str,
    prices: np.ndarray,
    sessions: Sequence[CarSession],
    n_ports: int,
    max_rate_kw: float,
    station_limit_kw: float,
) -> np.ndarray:
    """Dispatch by heuristic name: asap | cheapest | edf."""
    key = name.lower()
    if key == "asap":
        return schedule_asap(sessions, n_ports, max_rate_kw, station_limit_kw)
    if key == "cheapest":
        return schedule_cheapest(prices, sessions, n_ports, max_rate_kw, station_limit_kw)
    if key == "edf":
        return schedule_edf(sessions, n_ports, max_rate_kw, station_limit_kw)
    raise ValueError(f"Unknown heuristic: {name}")
