"""Schema and sanity tests for dashboard JSON exports."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from chargewise.config import load_config, project_root
from chargewise.export_dashboard import (
    REQUIRED_FILES,
    build_exports,
    export_dashboard,
    validate_exports,
)


def test_build_and_validate_from_results() -> None:
    results = project_root() / "results"
    if not (results / "summary.json").is_file():
        pytest.skip("results/summary.json missing — run evaluate first")
    payloads = build_exports(results_dir=results)
    errors = validate_exports(payloads)
    assert errors == [], errors


def test_export_writes_all_files(tmp_path: Path) -> None:
    results = project_root() / "results"
    if not (results / "summary.json").is_file():
        pytest.skip("results/summary.json missing — run evaluate first")
    out = export_dashboard(results_dir=results, out_dir=tmp_path / "data")
    for name in REQUIRED_FILES:
        path = out / name
        assert path.is_file(), name
        payload = json.loads(path.read_text(encoding="utf-8"))
        assert payload is not None


def test_config_schema_fields() -> None:
    results = project_root() / "results"
    if not (results / "summary.json").is_file():
        pytest.skip("results/summary.json missing")
    cfg_export = build_exports(results_dir=results)["config.json"]
    cfg = load_config()
    assert cfg_export["n_ports"] == cfg["station"]["n_ports"]
    assert cfg_export["station_limit_kw"] == cfg["station"]["station_limit_kw"]
    assert cfg_export["data_label"] == "synthetic"
    assert "oracle_note" in cfg_export


def test_validate_catches_station_limit_violation() -> None:
    results = project_root() / "results"
    if not (results / "summary.json").is_file():
        pytest.skip("results/summary.json missing")
    payloads = build_exports(results_dir=results)
    # Inject an impossible hour on day 0 / asap.
    method = payloads["config.json"]["methods"][0]
    payloads["schedules.json"]["schedules"][method][0][0] = [20.0, 20.0, 20.0, 20.0]
    errors = validate_exports(payloads)
    assert any("station limit" in e for e in errors)


def test_validate_catches_overcharge() -> None:
    results = project_root() / "results"
    if not (results / "summary.json").is_file():
        pytest.skip("results/summary.json missing")
    payloads = build_exports(results_dir=results)
    days = payloads["days.json"]["days"]
    method = payloads["config.json"]["methods"][0]
    # Find a session and dump huge power in its window.
    session = days[0]["sessions"][0]
    port = session["port"]
    h = session["arrival"]
    payloads["schedules.json"]["schedules"][method][0][h][port] = 999.0
    # Also bump station limit in config so only overcharge triggers.
    payloads["config.json"]["station_limit_kw"] = 10_000.0
    errors = validate_exports(payloads)
    assert any("delivered" in e and "need" in e for e in errors)
