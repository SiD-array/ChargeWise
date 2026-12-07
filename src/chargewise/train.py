"""Train a PPO agent on synthetic ChargeWise days (Stable-Baselines3).

Training day seeds use ``training.train_day_seed_offset`` so they never collide
with the fixed evaluation seed block.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import gymnasium as gym
import numpy as np
from stable_baselines3 import PPO
from stable_baselines3.common.callbacks import BaseCallback
from stable_baselines3.common.monitor import Monitor
from stable_baselines3.common.vec_env import DummyVecEnv

from chargewise.config import load_config, project_root
from chargewise.env import ChargingEnv


class RandomDayWrapper(gym.Wrapper):
    """Map each episode to a fresh training-day seed (away from test seeds)."""

    def __init__(self, env: gym.Env, seed_offset: int, rank: int = 0):
        super().__init__(env)
        self.seed_offset = int(seed_offset)
        self.rank = int(rank)
        self._root_seed = 0
        self._episode = 0

    def reset(self, *, seed: int | None = None, options: dict[str, Any] | None = None):
        if seed is not None:
            self._root_seed = int(seed)
        day_seed = (
            self.seed_offset
            + self._root_seed * 100_003
            + self.rank * 10_007
            + self._episode
        )
        self._episode += 1
        return self.env.reset(seed=int(day_seed % (2**31 - 1)), options=options)


class LearningCurveCallback(BaseCallback):
    """Record rolling mean episode reward for the dashboard learning curve."""

    def __init__(self, save_path: Path, record_every: int = 4096, verbose: int = 0):
        super().__init__(verbose)
        self.save_path = Path(save_path)
        self.record_every = record_every
        self.history: list[dict[str, float]] = []

    def _on_step(self) -> bool:
        if self.num_timesteps % self.record_every != 0 and self.num_timesteps > 0:
            return True
        if len(self.model.ep_info_buffer) == 0:
            return True
        rewards = [ep["r"] for ep in self.model.ep_info_buffer]
        mean_r = float(np.mean(rewards))
        self.history.append(
            {"timesteps": int(self.num_timesteps), "mean_reward": mean_r}
        )
        return True

    def _on_training_end(self) -> None:
        self.save_path.parent.mkdir(parents=True, exist_ok=True)
        # Keep existing ablation block if present.
        payload: dict[str, Any] = {"curve": self.history, "ablation": None}
        if self.save_path.is_file():
            try:
                old = json.loads(self.save_path.read_text(encoding="utf-8"))
                if isinstance(old, dict) and "ablation" in old:
                    payload["ablation"] = old["ablation"]
            except json.JSONDecodeError:
                pass
        self.save_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def make_vec_env(
    config: dict[str, Any],
    n_envs: int,
    *,
    unmet_penalty: float | None = None,
    seed: int = 0,
) -> DummyVecEnv:
    """Create ``n_envs`` monitored training environments."""
    offset = int(config["training"]["train_day_seed_offset"])

    def _thunk(rank: int):
        def _init() -> gym.Env:
            env: gym.Env = ChargingEnv(config=config, unmet_penalty=unmet_penalty)
            env = RandomDayWrapper(env, seed_offset=offset, rank=rank)
            env = Monitor(env)
            return env

        return _init

    return DummyVecEnv([_thunk(i) for i in range(n_envs)])


def train_ppo(
    *,
    config: dict[str, Any] | None = None,
    total_timesteps: int | None = None,
    unmet_penalty: float | None = None,
    model_name: str = "ppo",
    save_curve: bool = True,
) -> tuple[PPO, Path]:
    """Train PPO and save ``results/models/{model_name}.zip``."""
    cfg = config if config is not None else load_config()
    tcfg = cfg["training"]
    root = project_root()

    def _resolve(path_str: str) -> Path:
        p = Path(path_str)
        return p if p.is_absolute() else root / p

    model_dir = _resolve(tcfg["model_dir"])
    model_dir.mkdir(parents=True, exist_ok=True)
    steps = int(total_timesteps if total_timesteps is not None else tcfg["total_timesteps"])
    n_envs = int(tcfg["n_envs"])
    seed = int(tcfg["seed"])
    penalty = float(
        unmet_penalty if unmet_penalty is not None else cfg["reward"]["unmet_penalty"]
    )

    vec_env = make_vec_env(cfg, n_envs, unmet_penalty=penalty, seed=seed)
    model = PPO(
        "MlpPolicy",
        vec_env,
        learning_rate=float(tcfg["learning_rate"]),
        n_steps=int(tcfg.get("n_steps", 512)),
        batch_size=int(tcfg.get("batch_size", 512)),
        n_epochs=10,
        gamma=float(tcfg.get("gamma", 0.995)),
        ent_coef=float(tcfg.get("ent_coef", 0.01)),
        policy_kwargs={"net_arch": {"pi": [256, 256], "vf": [256, 256]}},
        verbose=1 if save_curve else 0,
        seed=seed,
    )

    callbacks = []
    curve_path = _resolve(tcfg["learning_curve_path"])
    if save_curve:
        callbacks.append(
            LearningCurveCallback(curve_path, record_every=max(4096, n_envs * 256))
        )

    model.learn(total_timesteps=steps, callback=callbacks)
    out_path = model_dir / f"{model_name}.zip"
    model.save(str(out_path))
    vec_env.close()
    return model, out_path


def run_ablation(config: dict[str, Any] | None = None, timesteps: int = 100_000) -> dict[str, Any]:
    """Train short PPO runs at low vs high unmet_penalty; score on test days."""
    from chargewise.evaluate import day_seed, load_ppo_model, materialize_day, schedule_ppo
    from chargewise.metrics import compute_day_metrics

    cfg = config if config is not None else load_config()
    low = float(cfg["ablation"]["unmet_penalty_low"])
    high = float(cfg["ablation"]["unmet_penalty_high"])
    results: dict[str, Any] = {"timesteps": timesteps, "runs": {}}

    for label, penalty in [("low", low), ("high", high)]:
        print(f"Ablation train penalty={penalty} ({label}) for {timesteps} steps...")
        _model, path = train_ppo(
            config=cfg,
            total_timesteps=timesteps,
            unmet_penalty=penalty,
            model_name=f"ppo_ablation_{label}",
            save_curve=False,
        )
        del _model
        results["runs"][label] = {
            "unmet_penalty_train": penalty,
            "model_path": str(path),
        }

    n_days = int(cfg["evaluation"]["n_test_days"])
    seed0 = int(cfg["evaluation"]["test_seed_start"])
    for label, info in results["runs"].items():
        model = load_ppo_model(info["model_path"])
        env = ChargingEnv(config=cfg)
        objs: list[float] = []
        unmets: list[float] = []
        for i in range(n_days):
            seed = day_seed(seed0, i)
            prices, sessions = materialize_day(env, seed)
            sched = schedule_ppo(model, env, seed)
            m = compute_day_metrics(sched, prices, sessions, env.unmet_penalty)
            objs.append(m.objective)
            unmets.append(m.unmet_kwh)
        info["eval_objective_mean"] = float(np.mean(objs))
        info["eval_unmet_kwh_mean"] = float(np.mean(unmets))
        print(
            f"  ablation {label}: objective={info['eval_objective_mean']:.3f} "
            f"unmet={info['eval_unmet_kwh_mean']:.3f}"
        )

    root = project_root()
    curve_path = root / cfg["training"]["learning_curve_path"]
    if curve_path.is_file():
        payload = json.loads(curve_path.read_text(encoding="utf-8"))
        if not isinstance(payload, dict):
            payload = {"curve": payload, "ablation": None}
    else:
        payload = {"curve": [], "ablation": None}
    payload["ablation"] = results
    curve_path.parent.mkdir(parents=True, exist_ok=True)
    curve_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return results


def main() -> None:
    cfg = load_config()
    steps = int(cfg["training"]["total_timesteps"])
    print(f"Training PPO for {steps} timesteps...")
    _model, path = train_ppo(config=cfg, save_curve=True)
    print(f"Saved model to {path}")
    print("Running unmet_penalty ablation (100k steps each)...")
    run_ablation(config=cfg, timesteps=100_000)
    print("Done.")


if __name__ == "__main__":
    main()
