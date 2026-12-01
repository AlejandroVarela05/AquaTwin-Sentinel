"""Genera tests/fixtures/regresion.json con valores clave del modelo (solo cuando cambiamos el modelo a
propósito y lo documentamos en docs/REGISTRO_EJECUCION.md)."""
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend" / "app"))
from aquatwin.network import ScenarioConfig  # noqa: E402
from aquatwin.params import load_params  # noqa: E402
from aquatwin.runner import epanet_version, run  # noqa: E402

p = load_params()
w = Path(tempfile.mkdtemp())
r = run(p, ScenarioConfig(scenario_id="REG"), w)
fx = {"epanet_version": epanet_version(),
      "Q_Ls": {l: round(float(r.link_flow[l].iloc[0]), 3) for l in ("T-A2", "T-B2", "T-C2", "T-COL", "P1", "BP-01")},
      "P_m": {n: round(float(r.node_pressure[n].iloc[0]), 3) for n in ("J-HDR", "J-ASP", "N-A", "N-B", "N-C")}}
rl = run(p, ScenarioConfig(scenario_id="REGL", leak={"area_cm2": 20.0, "cd": 0.6, "start": "00:00"}), w)
fx["fuga20_Q_LK"] = round(float(rl.link_flow["LK-A"].iloc[0]), 3)
r2 = run(p, ScenarioConfig(scenario_id="REG2", pumps_on={"P1": False, "P2": True}), w)
fx["solo_P2_Q_Ls"] = {l: round(float(r2.link_flow[l].iloc[0]), 3) for l in ("T-A2", "T-B2", "T-C2")}
(ROOT / "tests" / "fixtures" / "regresion.json").write_text(json.dumps(fx, indent=2))
print(fx)
