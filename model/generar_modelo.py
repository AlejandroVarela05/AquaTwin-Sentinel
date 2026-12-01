"""Generador idempotente del modelo EPANET 2.2 de AquaTwin Sentinel.

1. Valida la procedencia de cada parámetro (model/parametros.yaml); si falta algo, se detiene.
2. Calcula el equilibrado de las válvulas TCV con P1 y los tres toboganes (model/equilibrado.yaml).
3. Escribe model/base_aquatwin.inp (cálculo instantáneo, 13:00) y model/base_aquatwin_eps.inp (jornada).
4. Ejecuta ambos con EPANET 2.2 y guarda los .rpt junto a ellos.
Ejecutarlo dos veces produce los mismos ficheros (salvo la fecha del informe .rpt).
Uso:  python model/generar_modelo.py
"""
from __future__ import annotations

import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend" / "app"))

from aquatwin.balancing import balance, save_balance  # noqa: E402
from aquatwin.network import ScenarioConfig  # noqa: E402
from aquatwin.params import load_params  # noqa: E402
from aquatwin.runner import run  # noqa: E402


def main() -> None:
    p = load_params(strict=True)
    work = Path(tempfile.mkdtemp(prefix="aquatwin_gen_"))
    res = balance(p, workdir=work)
    save_balance(res)
    print("Equilibrado TCV:", res["tcv_K"], "error máx", res["error_max_Ls"], "L/s en", res["iteraciones"], "iteraciones")
    for name, cfg in (("base_aquatwin", ScenarioConfig(scenario_id="BASE", duration_h=0.0, start_clock="13:00")),
                      ("base_aquatwin_eps", ScenarioConfig(scenario_id="BASE_EPS", duration_h=24.0, schedule=True))):
        r = run(p, cfg, work)
        shutil.copy(r.inp, ROOT / "model" / f"{name}.inp")
        shutil.copy(r.rpt, ROOT / "model" / f"{name}.rpt")
        q = {s: round(float(r.link_flow[b["riser"]].max()), 2) for s, b in r.net["branches"].items()}
        print(f"{name}.inp  avisos={len(r.warnings)} errores={len(r.errors)} caudales máx L/s={q}")
    shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    main()
