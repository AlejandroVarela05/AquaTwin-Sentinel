"""Regenera TODO lo que citan la memoria, el dashboard y la presentación desde las simulaciones.

Uso:  python scripts/run_validation.py [--sin-ia]
Orden: extracción de curvas -> equilibrado -> modelo base .inp -> S00..S09 -> IA -> análisis -> manifiesto.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend" / "app"))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sin-ia", action="store_true", help="no reentrenar los modelos de IA (usa resultados guardados)")
    a = ap.parse_args()
    t0 = time.time()
    py = sys.executable
    subprocess.run([py, "-W", "ignore", str(ROOT / "scripts" / "extract_lowara_tables.py")], check=True)
    subprocess.run([py, "-W", "ignore", str(ROOT / "model" / "generar_modelo.py")], check=True)
    from aquatwin.params import load_params
    from aquatwin import scenarios as sc, scenarios_extra as sx, analysis as an
    from aquatwin.manifest import build_manifest
    p = load_params()
    for f in (sc.s00, sc.s02, sc.s03, sc.s04, sx.s01, sx.s05, sx.s06, sx.s07, sx.s08):
        print("escenario", f.__name__, flush=True)
        f(p)
    if not a.sin_ia:
        subprocess.run([py, "-W", "ignore", str(ROOT / "ai" / "experiments" / "run_ai_experiments.py")], check=True)
    sx.s09(p)
    print("análisis", flush=True)
    an.run_all(p)
    print("validación de M-BOMBA con el catálogo y maqueta digital", flush=True)
    from aquatwin import pump_model
    pump_model.guardar()
    import subprocess
    subprocess.run([sys.executable, str(ROOT / "maqueta" / "generar_maqueta.py")], check=True)
    # M-HID se calibra con el sistema en marcha: scripts/campana_calibracion.py (no forma parte de este lote)
    m = build_manifest()
    print(json.dumps({"escenarios": list(m["escenarios"]), "duracion_s": round(time.time() - t0, 1)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
