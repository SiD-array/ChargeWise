"""Tests for synthetic price generation."""

import numpy as np

from chargewise.config import load_config
from chargewise.prices import HOURS_PER_DAY, generate_synthetic_prices, get_day_prices


def test_prices_shape_and_positive() -> None:
    rng = np.random.default_rng(0)
    prices = generate_synthetic_prices(rng, load_config()["prices"])
    assert prices.shape == (HOURS_PER_DAY,)
    assert np.all(prices > 0)


def test_same_seed_same_prices() -> None:
    cfg = load_config()["prices"]
    a = generate_synthetic_prices(np.random.default_rng(123), cfg)
    b = generate_synthetic_prices(np.random.default_rng(123), cfg)
    np.testing.assert_array_equal(a, b)


def test_different_seeds_differ() -> None:
    cfg = load_config()["prices"]
    a = generate_synthetic_prices(np.random.default_rng(1), cfg)
    b = generate_synthetic_prices(np.random.default_rng(2), cfg)
    assert not np.allclose(a, b)


def test_get_day_prices_synthetic_default() -> None:
    cfg = load_config()["prices"]
    assert cfg["use_real_csv"] is False
    prices = get_day_prices(np.random.default_rng(7), cfg)
    assert prices.shape == (HOURS_PER_DAY,)
