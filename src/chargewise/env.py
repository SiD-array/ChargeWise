"""Gymnasium EV charging station environment (one day = 24 hourly steps).

Action: MultiDiscrete([3] * n_ports) → off / 50% / 100% of per-port max rate.
If requested power exceeds the site limit, all ports are scaled down equally.
Empty ports are ignored (deliver 0 kW regardless of the discrete action).
"""

from __future__ import annotations

from typing import Any

import gymnasium as gym
import numpy as np
from gymnasium import spaces

from chargewise.config import load_config
from chargewise.prices import HOURS_PER_DAY, get_day_prices
from chargewise.sessions import CarSession, generate_day_sessions

# Observation layout: sin, cos, prices[24], then per port: occ, rem_e, hrs_left, last_lvl
_PORT_FEATS = 4


class ChargingEnv(gym.Env):
    """Single-station, single-day EV charging MDP."""

    metadata = {"render_modes": []}

    def __init__(self, config: dict[str, Any] | None = None, unmet_penalty: float | None = None):
        super().__init__()
        self.cfg = config if config is not None else load_config()
        station = self.cfg["station"]
        self.n_ports = int(station["n_ports"])
        self.max_rate_kw = float(station["max_rate_kw"])
        self.station_limit_kw = float(station["station_limit_kw"])
        self.action_levels = np.asarray(self.cfg["action"]["levels"], dtype=np.float64)
        self.unmet_penalty = float(
            unmet_penalty if unmet_penalty is not None else self.cfg["reward"]["unmet_penalty"]
        )
        self.energy_kwh_max = float(self.cfg["session"]["energy_kwh_max"])

        self.action_space = spaces.MultiDiscrete([len(self.action_levels)] * self.n_ports)
        obs_dim = 2 + HOURS_PER_DAY + self.n_ports * _PORT_FEATS
        self.observation_space = spaces.Box(
            low=-np.inf, high=np.inf, shape=(obs_dim,), dtype=np.float32
        )

        self._rng: np.random.Generator = np.random.default_rng()
        self.prices: np.ndarray = np.zeros(HOURS_PER_DAY, dtype=np.float64)
        self.sessions: list[CarSession] = []
        self.hour: int = 0
        self.remaining: dict[tuple[int, int, int], float] = {}
        self.last_level: np.ndarray = np.zeros(self.n_ports, dtype=np.float64)
        self.power_schedule: np.ndarray = np.zeros(
            (HOURS_PER_DAY, self.n_ports), dtype=np.float64
        )
        self.episode_cost: float = 0.0
        self.episode_unmet: float = 0.0

    def reset(
        self, *, seed: int | None = None, options: dict[str, Any] | None = None
    ) -> tuple[np.ndarray, dict[str, Any]]:
        super().reset(seed=seed)
        self._rng = np.random.default_rng(seed)
        opts = options or {}
        day_index = int(opts.get("day_index", 0))

        self.prices = get_day_prices(self._rng, self.cfg["prices"], day_index=day_index)
        self.sessions = generate_day_sessions(
            self._rng,
            n_ports=self.n_ports,
            max_rate_kw=self.max_rate_kw,
            session_cfg=self.cfg["session"],
        )
        # Key sessions by (port, arrival, departure) so two cars on one port are distinct.
        self.remaining = {
            (s.port, s.arrival, s.departure): float(s.energy_kwh) for s in self.sessions
        }
        self.hour = 0
        self.last_level[:] = 0.0
        self.power_schedule[:] = 0.0
        self.episode_cost = 0.0
        self.episode_unmet = 0.0
        return self._observe(), self._info(power=np.zeros(self.n_ports))

    def step(self, action: np.ndarray) -> tuple[np.ndarray, float, bool, bool, dict[str, Any]]:
        action = np.asarray(action, dtype=np.int64)
        power = self._requested_power(action)
        power = self._apply_station_limit(power)
        power = self._clip_to_remaining(power)

        energy = power  # 1 hour step → kWh == kW numerically
        price = float(self.prices[self.hour])
        cost = float(np.sum(energy) * price)
        reward = -cost

        for port in range(self.n_ports):
            sess = self._active_session(port)
            if sess is None:
                continue
            key = (sess.port, sess.arrival, sess.departure)
            self.remaining[key] = max(0.0, self.remaining[key] - float(energy[port]))

        # Departure penalties: cars whose departure == hour+1 leave after this step.
        unmet = 0.0
        next_hour = self.hour + 1
        for s in self.sessions:
            if s.departure == next_hour:
                key = (s.port, s.arrival, s.departure)
                left = self.remaining.get(key, 0.0)
                if left > 1e-9:
                    unmet += left
                    reward -= self.unmet_penalty * left

        self.power_schedule[self.hour] = power
        self.last_level = power / self.max_rate_kw
        self.episode_cost += cost
        self.episode_unmet += unmet
        self.hour = next_hour

        terminated = self.hour >= HOURS_PER_DAY
        truncated = False
        return self._observe(), float(reward), terminated, truncated, self._info(power=power)

    def _requested_power(self, action: np.ndarray) -> np.ndarray:
        power = np.zeros(self.n_ports, dtype=np.float64)
        for port in range(self.n_ports):
            if self._active_session(port) is None:
                continue  # empty ports ignored / masked
            level_idx = int(np.clip(action[port], 0, len(self.action_levels) - 1))
            power[port] = self.action_levels[level_idx] * self.max_rate_kw
        return power

    def _apply_station_limit(self, power: np.ndarray) -> np.ndarray:
        """Scale all ports down proportionally if site demand exceeds the limit."""
        total = float(np.sum(power))
        if total > self.station_limit_kw + 1e-9:
            power = power * (self.station_limit_kw / total)
        return power

    def _clip_to_remaining(self, power: np.ndarray) -> np.ndarray:
        out = power.copy()
        for port in range(self.n_ports):
            sess = self._active_session(port)
            if sess is None:
                out[port] = 0.0
                continue
            key = (sess.port, sess.arrival, sess.departure)
            out[port] = min(out[port], self.remaining[key])
        return out

    def _active_session(self, port: int) -> CarSession | None:
        for s in self.sessions:
            if s.port == port and s.arrival <= self.hour < s.departure:
                return s
        return None

    def _observe(self) -> np.ndarray:
        h = min(self.hour, HOURS_PER_DAY - 1)
        angle = 2.0 * np.pi * h / HOURS_PER_DAY
        price_norm = self.prices / (float(np.max(self.prices)) + 1e-9)
        feats: list[float] = [np.sin(angle), np.cos(angle), *price_norm.tolist()]
        for port in range(self.n_ports):
            sess = self._active_session(port) if self.hour < HOURS_PER_DAY else None
            if sess is None:
                feats.extend([0.0, 0.0, 0.0, float(self.last_level[port])])
            else:
                key = (sess.port, sess.arrival, sess.departure)
                rem = self.remaining[key]
                hrs_left = sess.departure - self.hour
                feats.extend(
                    [
                        1.0,
                        rem / self.energy_kwh_max,
                        hrs_left / HOURS_PER_DAY,
                        float(self.last_level[port]),
                    ]
                )
        return np.asarray(feats, dtype=np.float32)

    def _info(self, power: np.ndarray) -> dict[str, Any]:
        return {
            "hour": self.hour,
            "power_kw": power.copy(),
            "prices": self.prices.copy(),
            "episode_cost": self.episode_cost,
            "episode_unmet_kwh": self.episode_unmet,
            "sessions": [s.to_dict() for s in self.sessions],
        }

    def action_masks(self) -> np.ndarray:
        """Boolean mask (n_ports, n_levels): empty ports allow only 'off' (index 0)."""
        n_levels = len(self.action_levels)
        mask = np.ones((self.n_ports, n_levels), dtype=bool)
        for port in range(self.n_ports):
            if self._active_session(port) is None:
                mask[port, 1:] = False
        return mask
