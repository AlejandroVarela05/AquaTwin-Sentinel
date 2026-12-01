"""Estado hidráulico en régimen permanente para una configuración operativa (EPANET 2.2, con caché).

Lo usan dos procesos distintos con PARÁMETROS distintos:
  * el simulador del activo, con sus parámetros ocultos (fichero propio del simulador), y
  * el gemelo, con los parámetros nominales o calibrados (model/parametros.yaml + calibración).
Así el gemelo no comparte por construcción los parámetros del activo: debe calibrarse con sus datos.
"""
from __future__ import annotations

import json
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

from ..network import SLIDE_IDS, ScenarioConfig, default_tcv_settings
from ..params import Params
from ..runner import run
from ..scenarios import timeseries

VARS = ["Q_TOT", "Q_TBG-A", "Q_TBG-B", "Q_TBG-C", "P_ASP_m", "P_HDR_m", "P_A1_m", "P_B1_m", "P_C1_m",
        "Pel_P1_kW", "Pel_P2_kW", "Q_P1", "Q_P2", "H_P1_m", "H_P2_m", "Q_fuga"]
BRANCH = {"TBG-A": "A", "TBG-B": "B", "TBG-C": "C"}


@dataclass
class Operacion:
    """Configuración operativa leída de los tags de estado (o mandada por un comando)."""
    bombas: tuple = ("P1",)
    toboganes: tuple = tuple(SLIDE_IDS)
    ramales_aislados: tuple = ()
    tcv_K: dict = field(default_factory=default_tcv_settings)

    def clave(self) -> str:
        return json.dumps({"b": sorted(self.bombas), "t": sorted(self.toboganes), "a": sorted(self.ramales_aislados),
                           "k": {k: round(v, 2) for k, v in sorted(self.tcv_K.items())}}, sort_keys=True)


@dataclass
class Fisica:
    """Parámetros físicos (los del activo son ocultos; los del gemelo, nominales o calibrados)."""
    rugosidad_mm: float | None = None
    factor_altura_P1: float = 1.0
    factor_rend_P1: float = 1.0
    p_tobera_m: float | None = None
    factor_prefiltro: float = 1.0
    fuga_cm2: float = 0.0

    def clave(self) -> str:
        return json.dumps({k: (round(v, 5) if isinstance(v, float) else v) for k, v in self.__dict__.items()}, sort_keys=True)


class Hidraulica:
    def __init__(self, p: Params, cache_max: int = 512):
        self.p = p
        self._cache: dict[str, dict] = {}
        self._max = cache_max
        self._work = Path(tempfile.mkdtemp(prefix="aquatwin_live_"))

    def estado(self, op: Operacion, fis: Fisica) -> dict:
        key = op.clave() + "|" + fis.clave()
        if key in self._cache:
            return dict(self._cache[key])
        cfg = ScenarioConfig(scenario_id="LIVE", duration_h=0.0,
                             pumps_on={"P1": "P1" in op.bombas, "P2": "P2" in op.bombas},
                             pump_head_factor={"P1": fis.factor_altura_P1, "P2": 1.0},
                             pump_eta_factor={"P1": fis.factor_rend_P1, "P2": 1.0},
                             slides_open={s: s in op.toboganes for s in SLIDE_IDS},
                             branch_isolate_at={b: "00:00" for b in op.ramales_aislados},
                             tcv_settings=dict(op.tcv_K), prefilter_k_factor=fis.factor_prefiltro,
                             roughness_mm=fis.rugosidad_mm, nozzle_pressure_m=fis.p_tobera_m)
        if fis.fuga_cm2 > 0:
            cfg.leak = {"area_cm2": fis.fuga_cm2, "cd": 0.6, "start": "00:00"}
        r = run(self.p, cfg, self._work, keep=False)
        row = timeseries(self.p, r).iloc[0]
        out = {v: float(row[v]) for v in VARS}
        if not op.bombas:  # sin bombas: caudales nulos (las válvulas de retención impiden el retroceso)
            for v in ("Q_TOT", "Q_TBG-A", "Q_TBG-B", "Q_TBG-C", "Q_P1", "Q_P2", "Pel_P1_kW", "Pel_P2_kW", "Q_fuga"):
                out[v] = max(0.0, out[v]) if v == "Q_fuga" else 0.0 if abs(out[v]) < 1e-6 else out[v]
        if len(self._cache) >= self._max:
            self._cache.pop(next(iter(self._cache)))
        self._cache[key] = out
        return dict(out)
