#!/usr/bin/env bash
# Full pipeline: train → evaluate → export dashboard JSON.
# Implemented incrementally across phases. Phase 0: smoke checks only.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

echo "==> ChargeWise run_all (Phase 0 scaffold)"
echo "    Project root: $ROOT"

if [[ ! -f "config/default.yaml" ]]; then
  echo "ERROR: config/default.yaml missing" >&2
  exit 1
fi

echo "==> Running pytest"
pytest -q

echo "==> Running ruff"
ruff check src tests

echo "Phase 0 OK. Train / evaluate / export hooks land in later phases."
