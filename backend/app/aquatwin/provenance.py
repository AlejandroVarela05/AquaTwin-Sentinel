"""Metadatos de ejecución: hash de parámetros, versión de EPANET, commit Git y fecha real."""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import subprocess

from . import MODEL_DIR, ROOT, __version__
from .runner import epanet_version


def params_hash() -> str:
    h = hashlib.sha256()
    for f in ("parametros.yaml", "equilibrado.yaml"):
        fp = MODEL_DIR / f
        if fp.exists():
            h.update(fp.read_bytes())
    return h.hexdigest()[:16]


def git_commit() -> str:
    try:
        out = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True, timeout=5)
        dirty = subprocess.run(["git", "status", "--porcelain"], cwd=ROOT, capture_output=True, text=True, timeout=5)
        c = out.stdout.strip() or "sin-commit"
        return c + ("-modificado" if dirty.stdout.strip() else "")
    except Exception:
        return "git-no-disponible"


def run_metadata(scenario_id: str, seed: int | None = None, extra: dict | None = None) -> dict:
    v = epanet_version()
    return {"scenario_id": scenario_id, "semilla": seed, "version_aquatwin": __version__,
            "hash_parametros": params_hash(), "motor": f"EPANET {v // 10000}.{(v // 100) % 100}.{v % 100} (libepanet de WNTR 1.5.0)",
            "commit_git": git_commit(), "fecha_ejecucion": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
            **(extra or {})}


def dump_json(obj, path) -> None:
    def conv(o):
        if hasattr(o, "item"):
            return o.item()
        if hasattr(o, "tolist"):
            return o.tolist()
        return str(o)
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False, default=conv))
