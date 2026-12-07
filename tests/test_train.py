"""Smoke tests for PPO training helpers (short runs only)."""

from pathlib import Path

from chargewise.config import load_config
from chargewise.env import ChargingEnv
from chargewise.evaluate import schedule_ppo
from chargewise.train import train_ppo


def test_train_ppo_short_and_rollout(tmp_path: Path, monkeypatch) -> None:
    cfg = load_config()
    # Redirect model + curve outputs into tmp.
    cfg = {
        **cfg,
        "training": {
            **cfg["training"],
            "model_dir": str(tmp_path / "models"),
            "learning_curve_path": str(tmp_path / "learning_curve.json"),
            "n_envs": 2,
        },
    }
    model, path = train_ppo(
        config=cfg,
        total_timesteps=1024,
        model_name="ppo_smoke",
        save_curve=True,
    )
    assert path.is_file()
    env = ChargingEnv(config=cfg)
    sched = schedule_ppo(model, env, seed=1_000_000)
    assert sched.shape == (24, env.n_ports)
    assert (tmp_path / "learning_curve.json").is_file()
