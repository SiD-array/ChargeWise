"""Synthetic (and optional real) day-ahead electricity prices.

Default data is **synthetic**: night-cheap, morning bump, evening peak,
Gaussian noise, and rare spikes. Always label it as synthetic in docs/UI.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np

HOURS_PER_DAY = 24


def generate_synthetic_prices(
    rng: np.random.Generator,
    cfg: dict[str, Any] | None = None,
) -> np.ndarray:
    """Return shape (24,) prices in $/kWh for one day.

    Shape of the curve (deterministic skeleton) + noise/spikes from ``rng``.
    """
    p = cfg or {}
    base_night = float(p.get("base_night", 0.08))
    base_day = float(p.get("base_day", 0.14))
    morning_bump = float(p.get("morning_bump", 0.04))
    evening_peak = float(p.get("evening_peak", 0.12))
    noise_std = float(p.get("noise_std", 0.015))
    spike_prob = float(p.get("spike_prob", 0.04))
    spike_magnitude = float(p.get("spike_magnitude", 0.25))

    hours = np.arange(HOURS_PER_DAY, dtype=np.float64)
    # Smooth day/night blend: night ~0–5 and 22–23, day in between.
    day_weight = 0.5 + 0.5 * np.sin((hours - 6.0) / 24.0 * 2.0 * np.pi)
    prices = base_night + (base_day - base_night) * day_weight

    # Morning bump (~7–9) and evening peak (~17–20)
    prices += morning_bump * np.exp(-0.5 * ((hours - 8.0) / 1.2) ** 2)
    prices += evening_peak * np.exp(-0.5 * ((hours - 18.5) / 1.5) ** 2)

    prices += rng.normal(0.0, noise_std, size=HOURS_PER_DAY)
    spikes = rng.random(HOURS_PER_DAY) < spike_prob
    prices = prices + spikes * spike_magnitude * rng.uniform(0.5, 1.0, size=HOURS_PER_DAY)

    return np.clip(prices, 0.01, None).astype(np.float64)


def load_prices_from_csv(path: Path | str, day_index: int = 0) -> np.ndarray:
    """Optional adapter: load one 24-hour row/column from a CSV.

    Expects either a single column of length 24, or a matrix with 24 columns
    (one row = one day). Stretch goal — off by default in config.
    """
    import pandas as pd

    df = pd.read_csv(path, header=None)
    if df.shape == (HOURS_PER_DAY, 1):
        values = df.iloc[:, 0].to_numpy(dtype=np.float64)
    elif df.shape[1] == HOURS_PER_DAY:
        if day_index < 0 or day_index >= len(df):
            raise IndexError(f"day_index {day_index} out of range for {len(df)} rows")
        values = df.iloc[day_index].to_numpy(dtype=np.float64)
    else:
        raise ValueError(
            f"CSV must be 24x1 or Nx24 prices; got shape {df.shape} at {path}"
        )
    if values.shape != (HOURS_PER_DAY,):
        raise ValueError(f"Expected 24 prices, got shape {values.shape}")
    return values


def get_day_prices(
    rng: np.random.Generator,
    prices_cfg: dict[str, Any],
    day_index: int = 0,
) -> np.ndarray:
    """Dispatch to synthetic generator or CSV adapter based on config."""
    if prices_cfg.get("use_real_csv"):
        path = prices_cfg.get("real_csv_path")
        if not path:
            raise ValueError("prices.use_real_csv is true but real_csv_path is empty")
        return load_prices_from_csv(path, day_index=day_index)
    return generate_synthetic_prices(rng, prices_cfg)
