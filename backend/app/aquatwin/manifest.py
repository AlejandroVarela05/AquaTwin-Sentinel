"""Manifiesto de resultados: índice único que leen la memoria, el dashboard y AquaBot."""
from __future__ import annotations

import hashlib
import json

from . import RESULTS_DIR, ROOT
from .provenance import dump_json, run_metadata

SCEN = ["S00", "S01", "S02", "S03", "S04", "S05", "S06", "S07", "S08", "S09"]


def build_manifest() -> dict:
    m = run_metadata("MANIFIESTO")
    m["escenarios"] = {}
    for sid in SCEN:
        d = RESULTS_DIR / sid
        if not (d / "kpis.json").exists():
            m["escenarios"][sid] = {"estado": "NO EJECUTADO"}
            continue
        files = sorted(p.name for p in d.iterdir() if p.is_file())
        k = json.loads((d / "kpis.json").read_text())
        f = json.loads((d / "ficha.json").read_text()) if (d / "ficha.json").exists() else {}
        m["escenarios"][sid] = {"estado": "EJECUTADO", "pregunta": f.get("pregunta"), "fecha": f.get("fecha_ejecucion"),
                                "hash_parametros": f.get("hash_parametros"), "motor": f.get("motor"),
                                "ficheros": files,
                                "sha256_kpis": hashlib.sha256((d / "kpis.json").read_bytes()).hexdigest()[:16],
                                "kpis_clave": {x: k.get(x) for x in ("disponibilidad_servicio", "energia_kWh", "horas_tobogan_fuera_ventana",
                                                                     "Q_total_medio_Ls", "P_elec_media_marcha_kW") if x in k},
                                "explicacion": (d / "explicacion.md").read_text().strip() if (d / "explicacion.md").exists() else None}
    ia = ROOT / "ai" / "experiments" / "resultados_ia.json"
    m["ia"] = "ai/experiments/resultados_ia.json" if ia.exists() else "NO EJECUTADO"
    an = RESULTS_DIR / "analisis"
    m["analisis"] = sorted(p.name for p in an.glob("*.json")) if an.exists() else []
    dump_json(m, RESULTS_DIR / "manifest.json")
    return m
