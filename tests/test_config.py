"""Smoke tests for config loading (Phase 0 scaffold)."""

from chargewise.config import load_config, project_root


def test_default_config_loads() -> None:
    cfg = load_config()
    assert cfg["station"]["n_ports"] == 4
    assert cfg["station"]["station_limit_kw"] == 30.0
    assert cfg["station"]["max_rate_kw"] == 11.0
    assert cfg["reward"]["unmet_penalty"] == 1.0
    assert cfg["evaluation"]["n_test_days"] == 100


def test_station_limit_is_binding() -> None:
    """Site limit must be less than 4 * per-port max so scheduling matters."""
    cfg = load_config()
    n = cfg["station"]["n_ports"]
    max_rate = cfg["station"]["max_rate_kw"]
    site = cfg["station"]["station_limit_kw"]
    assert site < n * max_rate


def test_project_root_contains_config() -> None:
    root = project_root()
    assert (root / "config" / "default.yaml").is_file()
    assert (root / "pyproject.toml").is_file()
