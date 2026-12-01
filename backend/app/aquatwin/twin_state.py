"""Cálculo rápido de un estado estacionario con EPANET (con caché) para sensores e IA.

En nuestra red el vaso es de carga constante y los toboganes tienen caudal estable: entre dos eventos el
sistema está en régimen permanente. Por eso podemos generar telemetría combinando estados instantáneos
de EPANET (uno por configuración) en lugar de repetir una EPS por cada minuto.
"""
from __future__ import annotations

import json
import tempfile
from functools import lru_cache
from pathlib import Path

from .network import SLIDE_IDS, ScenarioConfig
from .params import Params, load_params
from .runner import run
from .scenarios import timeseries

_P: Params | None = None
_WORK = Path(tempfile.mkdtemp(prefix="aquatwin_state_"))
VARS = ["Q_TOT", "Q_TBG-A", "Q_TBG-B", "Q_TBG-C", "P_ASP_m", "P_HDR_m", "P_MAN_m", "P_A1_m", "P_B1_m", "P_C1_m",
        "Pel_P1_kW", "Pel_P2_kW", "Q_P1", "Q_P2", "H_P1_m", "H_P2_m", "Q_fuga"]


def params() -> Params:
    global _P
    if _P is None:
        _P = load_params()
    return _P


@lru_cache(maxsize=4096)
def _state(key: str) -> dict:
    k = json.loads(key)
    cfg = ScenarioConfig(scenario_id="ST", duration_h=0.0,
                         pumps_on={"P1": "P1" in k["pumps"], "P2": "P2" in k["pumps"]},
                         pump_head_factor={"P1": k.get("hf", 1.0), "P2": 1.0},
                         pump_eta_factor={"P1": k.get("ef", 1.0), "P2": 1.0},
                         slides_open={s: s in k["slides"] for s in SLIDE_IDS},
                         prefilter_k_factor=k.get("pf", 1.0), roughness_mm=k.get("eps"))
    if k.get("leak", 0) > 0:
        cfg.leak = {"area_cm2": k["leak"], "cd": 0.6, "start": "00:00"}
    r = run(params(), cfg, _WORK)
    row = timeseries(params(), r).iloc[0]
    return {v: float(row[v]) for v in VARS}


def steady_state(pumps=("P1",), slides=SLIDE_IDS, hf=1.0, ef=1.0, leak=0.0, pf=1.0, eps=None) -> dict:
    key = json.dumps({"pumps": sorted(pumps), "slides": sorted(slides), "hf": round(hf, 4), "ef": round(ef, 4),
                      "leak": round(leak, 3), "pf": round(pf, 3), "eps": eps}, sort_keys=True)
    return dict(_state(key))
