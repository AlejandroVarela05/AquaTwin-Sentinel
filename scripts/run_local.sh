#!/usr/bin/env bash
# Arranca el backend FastAPI y sirve el dashboard 3D en http://127.0.0.1:8765
set -euo pipefail
cd "$(dirname "$0")/.."
PY=${PY:-.venv/bin/python}
[ -f results/manifest.json ] || "$PY" scripts/run_validation.py
exec "$PY" -m uvicorn --app-dir backend/app aquatwin.api.main:app --host 127.0.0.1 --port "${PORT:-8765}"
