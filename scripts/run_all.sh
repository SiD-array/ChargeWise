#!/usr/bin/env bash
# Full pipeline: train → evaluate → export dashboard JSON.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

echo "==> ChargeWise run_all"
echo "    Project root: $ROOT"

if [[ ! -f "config/default.yaml" ]]; then
  echo "ERROR: config/default.yaml missing" >&2
  exit 1
fi

echo "==> pytest"
pytest -q

echo "==> ruff"
ruff check src tests

echo "==> train PPO (+ unmet_penalty ablation)"
python -m chargewise.train

echo "==> evaluate all methods on fixed test days"
python -m chargewise.evaluate

if [[ -f "src/chargewise/export_dashboard.py" ]]; then
  echo "==> export dashboard JSON"
  python -m chargewise.export_dashboard
else
  echo "==> export_dashboard.py not present yet (Phase 4); skipping"
fi

echo "run_all complete."
