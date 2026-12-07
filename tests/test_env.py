"""Environment invariant tests for ChargingEnv."""

from __future__ import annotations

import numpy as np
import pytest

from chargewise.config import load_config
from chargewise.env import ChargingEnv


def _run_episode(env: ChargingEnv, seed: int, policy: str = "full") -> dict:
    obs, info = env.reset(seed=seed)
    assert obs.shape == env.observation_space.shape
    rewards: list[float] = []
    powers: list[np.ndarray] = []
    for _ in range(24):
        if policy == "full":
            action = np.full(env.n_ports, 2, dtype=np.int64)
        elif policy == "off":
            action = np.zeros(env.n_ports, dtype=np.int64)
        else:
            action = env.action_space.sample()
        obs, reward, terminated, truncated, info = env.step(action)
        rewards.append(reward)
        powers.append(info["power_kw"].copy())
        if terminated:
            break
    assert terminated
    assert not truncated
    return {
        "rewards": rewards,
        "powers": powers,
        "steps": len(rewards),
        "info": info,
        "env": env,
    }


def test_episode_length_is_24() -> None:
    env = ChargingEnv()
    result = _run_episode(env, seed=0)
    assert result["steps"] == 24


def test_same_seed_same_day() -> None:
    env_a, env_b = ChargingEnv(), ChargingEnv()
    _, info_a = env_a.reset(seed=123)
    _, info_b = env_b.reset(seed=123)
    np.testing.assert_array_equal(info_a["prices"], info_b["prices"])
    assert info_a["sessions"] == info_b["sessions"]


def test_reward_is_non_positive() -> None:
    env = ChargingEnv()
    result = _run_episode(env, seed=7, policy="full")
    assert all(r <= 1e-12 for r in result["rewards"])


def test_station_limit_never_exceeded() -> None:
    cfg = load_config()
    limit = cfg["station"]["station_limit_kw"]
    env = ChargingEnv()
    # Force all ports full every hour — scaling must keep us under the site cap.
    result = _run_episode(env, seed=11, policy="full")
    for power in result["powers"]:
        assert float(np.sum(power)) <= limit + 1e-6


def test_empty_ports_receive_no_power() -> None:
    env = ChargingEnv()
    env.reset(seed=21)
    for _hour in range(24):
        action = np.full(env.n_ports, 2, dtype=np.int64)
        occupied = {
            p for p in range(env.n_ports) if env._active_session(p) is not None
        }
        _, _, terminated, _, info = env.step(action)
        for port in range(env.n_ports):
            if port not in occupied:
                assert info["power_kw"][port] == 0.0
        if terminated:
            break


def test_energy_delivered_never_exceeds_needed() -> None:
    env = ChargingEnv()
    env.reset(seed=33)
    needed = {
        (s.port, s.arrival, s.departure): s.energy_kwh for s in env.sessions
    }
    delivered = {k: 0.0 for k in needed}
    for _ in range(24):
        hour = env.hour
        action = np.full(env.n_ports, 2, dtype=np.int64)
        _, _, terminated, _, info = env.step(action)
        for port in range(env.n_ports):
            for s in env.sessions:
                if s.port == port and s.arrival <= hour < s.departure:
                    key = (s.port, s.arrival, s.departure)
                    delivered[key] += float(info["power_kw"][port])
        if terminated:
            break
    for key, got in delivered.items():
        assert got <= needed[key] + 1e-6


def test_unmet_penalty_applied_when_never_charging() -> None:
    env = ChargingEnv()
    result = _run_episode(env, seed=44, policy="off")
    total_energy = sum(s.energy_kwh for s in result["env"].sessions)
    assert result["info"]["episode_unmet_kwh"] == pytest.approx(total_energy, rel=1e-6)
    # Total return should include -unmet_penalty * energy (cost is 0 when off).
    assert sum(result["rewards"]) == pytest.approx(
        -env.unmet_penalty * total_energy, rel=1e-6
    )


def test_action_masks_empty_ports() -> None:
    env = ChargingEnv()
    env.reset(seed=55)
    mask = env.action_masks()
    assert mask.shape == (env.n_ports, 3)
    for port in range(env.n_ports):
        if env._active_session(port) is None:
            assert mask[port, 0]
            assert not mask[port, 1]
            assert not mask[port, 2]
