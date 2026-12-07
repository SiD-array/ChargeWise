"""Offline optimal charger schedule via linear programming.

This is an **upper bound / unfair competitor**: it sees every session and the
full day-ahead price vector before choosing continuous kW allocations.
Label it that way in the README, dashboard, and docs.
"""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np
from scipy.optimize import linprog

from chargewise.sessions import CarSession

HOURS_PER_DAY = 24


def schedule_oracle(
    prices: np.ndarray,
    sessions: Sequence[CarSession],
    n_ports: int,
    max_rate_kw: float,
    station_limit_kw: float,
    unmet_penalty: float,
) -> np.ndarray:
    """Minimize cost + unmet_penalty * unmet_kWh subject to rate and site limits.

    Decision variables (flattened):
      x[s, t] for each session s and hour t in its dwell window
      u[s] unmet energy for session s
    """
    prices = np.asarray(prices, dtype=np.float64)
    sessions = list(sessions)
    if not sessions:
        return np.zeros((HOURS_PER_DAY, n_ports), dtype=np.float64)

    # Index variables: contiguous x blocks per session, then unmet u.
    x_index: list[tuple[int, int, int]] = []  # (var_idx, session_idx, hour)
    for si, s in enumerate(sessions):
        for h in range(s.arrival, s.departure):
            x_index.append((len(x_index), si, h))
    n_x = len(x_index)
    n_u = len(sessions)
    n_vars = n_x + n_u

    c = np.zeros(n_vars, dtype=np.float64)
    for var_i, _si, h in x_index:
        c[var_i] = prices[h]
    for si in range(n_u):
        c[n_x + si] = unmet_penalty

    bounds: list[tuple[float | None, float | None]] = [(0.0, max_rate_kw)] * n_x
    bounds.extend([(0.0, None)] * n_u)

    a_eq: list[list[float]] = []
    b_eq: list[float] = []
    # Energy balance: sum_t x[s,t] + u[s] = E_s
    for si, s in enumerate(sessions):
        row = [0.0] * n_vars
        for var_i, s2, _h in x_index:
            if s2 == si:
                row[var_i] = 1.0
        row[n_x + si] = 1.0
        a_eq.append(row)
        b_eq.append(float(s.energy_kwh))

    a_ub: list[list[float]] = []
    b_ub: list[float] = []
    # Station limit each hour: sum of x delivering in that hour <= limit
    for h in range(HOURS_PER_DAY):
        row = [0.0] * n_vars
        any_var = False
        for var_i, _si, hh in x_index:
            if hh == h:
                row[var_i] = 1.0
                any_var = True
        if any_var:
            a_ub.append(row)
            b_ub.append(station_limit_kw)

    result = linprog(
        c,
        A_ub=np.asarray(a_ub) if a_ub else None,
        b_ub=np.asarray(b_ub) if a_ub else None,
        A_eq=np.asarray(a_eq),
        b_eq=np.asarray(b_eq),
        bounds=bounds,
        method="highs",
    )
    if not result.success:
        raise RuntimeError(f"Oracle LP failed: {result.message}")

    schedule = np.zeros((HOURS_PER_DAY, n_ports), dtype=np.float64)
    x = result.x[:n_x]
    for var_i, si, h in x_index:
        schedule[h, sessions[si].port] += float(x[var_i])
    return schedule
