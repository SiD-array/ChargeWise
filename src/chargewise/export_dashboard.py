"""Export evaluation artifacts into ``dashboard/public/data/`` for the static UI.

The dashboard must never hard-code results — it only reads these JSON files.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np

from chargewise.config import load_config, project_root
from chargewise.prices import HOURS_PER_DAY

REQUIRED_FILES = (
    "config.json",
    "days.json",
    "schedules.json",
    "metrics.json",
    "learning_curve.json",
)


def _read_json(path: Path) -> Any:
    with path.open(encoding="utf-8") as f:
        return json.load(f)


def _write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)


def _load_schedules(results_dir: Path, methods: list[str]) -> dict[str, list[Any]]:
    """Merge per-method schedule files into schedules[strategy][day]."""
    out: dict[str, list[Any]] = {}
    sched_dir = results_dir / "schedules"
    for method in methods:
        path = sched_dir / f"{method}.json"
        if not path.is_file():
            raise FileNotFoundError(f"Missing schedule file for {method}: {path}")
        payload = _read_json(path)
        schedules = payload.get("schedules", payload)
        if not isinstance(schedules, list):
            raise ValueError(f"Expected list of day schedules in {path}")
        out[method] = schedules
    return out


def build_exports(
    *,
    config: dict[str, Any] | None = None,
    results_dir: Path | None = None,
) -> dict[str, Any]:
    """Build the five dashboard payloads from ``results/`` artifacts."""
    cfg = config if config is not None else load_config()
    root = project_root()
    results = results_dir if results_dir is not None else root / cfg["evaluation"]["results_dir"]

    summary = _read_json(results / "summary.json")
    per_day = _read_json(results / "per_day.json")
    methods = list(summary["methods"])
    days_raw = per_day["days"]
    n_days = int(summary["n_days"])
    if len(days_raw) != n_days:
        raise ValueError(f"per_day has {len(days_raw)} days but summary.n_days={n_days}")

    station = cfg["station"]
    config_json = {
        "n_ports": int(station["n_ports"]),
        "max_rate_kw": float(station["max_rate_kw"]),
        "station_limit_kw": float(station["station_limit_kw"]),
        "unmet_penalty": float(summary.get("unmet_penalty", cfg["reward"]["unmet_penalty"])),
        "action_levels": list(cfg["action"]["levels"]),
        "n_test_days": n_days,
        "methods": methods,
        "data_label": "synthetic",
        "oracle_note": "Oracle is an offline upper bound, not a fair competitor.",
        "honest_notes": list(summary.get("honest_notes", [])),
    }

    days_json = {
        "days": [
            {
                "day_index": int(d["day_index"]),
                "seed": int(d["seed"]),
                "prices": list(d["prices"]),
                "sessions": list(d["sessions"]),
            }
            for d in days_raw
        ]
    }

    schedules = _load_schedules(results, methods)
    for method, sched_list in schedules.items():
        if len(sched_list) != n_days:
            raise ValueError(f"{method} has {len(sched_list)} schedules, expected {n_days}")

    metrics_json = {
        "per_day": {
            method: [d["metrics"][method] for d in days_raw] for method in methods
        },
        "summary": summary["summary"],
        "honest_notes": list(summary.get("honest_notes", [])),
    }

    curve_path = results / "learning_curve.json"
    if curve_path.is_file():
        raw_curve = _read_json(curve_path)
    else:
        raw_curve = {"curve": [], "ablation": None}

    if isinstance(raw_curve, list):
        curve = raw_curve
        ablation = None
    else:
        curve = list(raw_curve.get("curve", []))
        ablation = raw_curve.get("ablation")

    # Drop absolute local model paths from ablation for portable dashboard JSON.
    if isinstance(ablation, dict) and "runs" in ablation:
        clean_runs = {}
        for label, info in ablation["runs"].items():
            clean_runs[label] = {
                k: v for k, v in info.items() if k != "model_path"
            }
        ablation = {**ablation, "runs": clean_runs}

    learning_curve_json = {
        "curve": curve,
        "ablation": ablation,
    }

    return {
        "config.json": config_json,
        "days.json": days_json,
        "schedules.json": {"schedules": schedules},
        "metrics.json": metrics_json,
        "learning_curve.json": learning_curve_json,
    }


def validate_exports(
    payloads: dict[str, Any],
    *,
    station_limit_kw: float | None = None,
) -> list[str]:
    """Return a list of validation error strings (empty => OK)."""
    errors: list[str] = []
    for name in REQUIRED_FILES:
        if name not in payloads:
            errors.append(f"missing payload {name}")
    if errors:
        return errors

    config = payloads["config.json"]
    days = payloads["days.json"]["days"]
    schedules = payloads["schedules.json"]["schedules"]
    metrics = payloads["metrics.json"]
    curve = payloads["learning_curve.json"]

    n_ports = int(config["n_ports"])
    limit = float(
        station_limit_kw if station_limit_kw is not None else config["station_limit_kw"]
    )
    methods = list(config["methods"])
    n_days = len(days)

    if n_days != int(config["n_test_days"]):
        errors.append("config.n_test_days does not match len(days)")

    for d in days:
        if len(d["prices"]) != HOURS_PER_DAY:
            errors.append(f"day {d['day_index']} prices length != 24")
            break

    for method in methods:
        if method not in schedules:
            errors.append(f"schedules missing method {method}")
            continue
        if len(schedules[method]) != n_days:
            errors.append(f"schedules[{method}] length != n_days")
        if method not in metrics["per_day"]:
            errors.append(f"metrics.per_day missing {method}")
        if method not in metrics["summary"]:
            errors.append(f"metrics.summary missing {method}")

    # Sanity: station limit + energy delivered <= needed
    for method, sched_list in schedules.items():
        for day_index, sched in enumerate(sched_list):
            arr = np.asarray(sched, dtype=np.float64)
            if arr.shape != (HOURS_PER_DAY, n_ports):
                errors.append(
                    f"{method} day {day_index} schedule shape {arr.shape} "
                    f"!= ({HOURS_PER_DAY}, {n_ports})"
                )
                continue
            peaks = arr.sum(axis=1)
            if np.any(peaks > limit + 1e-4):
                errors.append(
                    f"{method} day {day_index} exceeds station limit "
                    f"({float(peaks.max()):.4f} > {limit})"
                )
            sessions = days[day_index]["sessions"]
            for s in sessions:
                port = int(s["port"])
                arrival = int(s["arrival"])
                departure = int(s["departure"])
                need = float(s["energy_kwh"])
                delivered = float(arr[arrival:departure, port].sum())
                if delivered > need + 1e-3:
                    errors.append(
                        f"{method} day {day_index} port {port} delivered "
                        f"{delivered:.4f} > need {need:.4f}"
                    )

    if "curve" not in curve or not isinstance(curve["curve"], list):
        errors.append("learning_curve.curve must be a list")
    for point in curve.get("curve", [])[:5]:
        if "timesteps" not in point or "mean_reward" not in point:
            errors.append("learning_curve points need timesteps and mean_reward")
            break

    return errors


def export_dashboard(
    *,
    config: dict[str, Any] | None = None,
    results_dir: Path | str | None = None,
    out_dir: Path | str | None = None,
) -> Path:
    """Build, validate, and write dashboard JSON files. Returns output directory."""
    cfg = config if config is not None else load_config()
    root = project_root()
    results = Path(results_dir) if results_dir else root / cfg["evaluation"]["results_dir"]
    dest = Path(out_dir) if out_dir else root / cfg["export"]["dashboard_data_dir"]

    payloads = build_exports(config=cfg, results_dir=results)
    errors = validate_exports(payloads)
    if errors:
        raise ValueError("Dashboard export validation failed:\n- " + "\n- ".join(errors[:20]))

    dest.mkdir(parents=True, exist_ok=True)
    for name, payload in payloads.items():
        _write_json(dest / name, payload)
    return dest


def main() -> None:
    dest = export_dashboard()
    print(f"Exported dashboard data to {dest}")
    for name in REQUIRED_FILES:
        print(f"  OK {name}")


if __name__ == "__main__":
    main()
