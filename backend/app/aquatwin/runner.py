"""Ejecución de EPANET 2.2 (librería oficial incluida en WNTR) y lectura de resultados.

No usamos el simulador propio de WNTR (WNTRSimulator) como motor de referencia: ejecutamos el
.inp con la librería EPANET 2.2 mediante su toolkit, guardamos el informe .rpt y el binario .out,
y leemos el binario con el lector de WNTR. Así el número que mostramos es el que da EPANET.
"""
from __future__ import annotations

import ctypes
import re
import tempfile
import threading
import time
from dataclasses import dataclass
from pathlib import Path

import pandas as pd
from wntr.epanet import toolkit
from wntr.epanet.io import BinFile

from .network import ScenarioConfig, write_inp
from .params import Params


@dataclass
class RunResult:
    cfg: ScenarioConfig
    net: dict
    inp: Path
    rpt: Path
    out: Path
    node_pressure: pd.DataFrame  # m, índice en horas
    node_head: pd.DataFrame
    node_demand: pd.DataFrame  # L/s (incluye caudal de emisores)
    link_flow: pd.DataFrame  # L/s
    link_velocity: pd.DataFrame  # m/s
    link_headloss: pd.DataFrame  # m/km en tuberías; m en bombas/válvulas (convención EPANET)
    link_status: pd.DataFrame
    link_setting: pd.DataFrame
    warnings: list[str]
    errors: list[str]
    epanet_version: int
    runtime_s: float

    @property
    def times_h(self):
        return self.node_pressure.index.to_numpy()


def epanet_version() -> int:
    en = toolkit.ENepanet()
    v = ctypes.c_int()
    en.ENlib.ENgetversion(ctypes.byref(v))
    return v.value


def parse_report(rpt: Path) -> tuple[list[str], list[str]]:
    txt = rpt.read_text(errors="replace") if rpt.exists() else ""
    warnings = [l.strip() for l in txt.splitlines() if re.search(r"WARNING", l, re.I)]
    # Con todas las bombas paradas, la red aguas abajo de las retenciones queda sin fuente: EPANET avisa de
    # nudos desconectados/presiones negativas. Es esperable (no hay flujo) y lo marcamos para no confundirlo.
    errors = [l.strip() for l in txt.splitlines() if re.search(r"Error \d+", l)]
    return warnings, errors


# El toolkit de EPANET 2.2 que usamos (API heredada EN*, un proyecto global por biblioteca) NO admite llamadas
# simultáneas desde varios hilos. En el gemelo en vivo coinciden el ciclo, el hilo de recomendación y la API:
# serializamos cada ejecución completa (también protege los ficheros temporales del directorio de trabajo).
# Detectado al ejecutar las pruebas en Linux ARM64 (Docker), donde la carrera abortaba el proceso.
_EPANET_LOCK = threading.RLock()


def run(p: Params, cfg: ScenarioConfig, workdir: Path | None = None, keep: bool = True) -> RunResult:
    """Genera el .inp del escenario, lo ejecuta con EPANET 2.2 y devuelve tablas de resultados (un hilo cada vez)."""
    with _EPANET_LOCK:
        return _run(p, cfg, workdir, keep)


def _run(p: Params, cfg: ScenarioConfig, workdir: Path | None = None, keep: bool = True) -> RunResult:
    workdir = Path(workdir) if workdir else Path(tempfile.mkdtemp(prefix="aquatwin_"))
    workdir.mkdir(parents=True, exist_ok=True)
    inp, rpt, out = workdir / f"{cfg.scenario_id}.inp", workdir / f"{cfg.scenario_id}.rpt", workdir / f"{cfg.scenario_id}.out"
    net = write_inp(p, cfg, inp)
    t0 = time.perf_counter()
    en = toolkit.ENepanet()
    errors: list[str] = []
    try:
        en.ENopen(str(inp), str(rpt), str(out))
        en.ENsolveH()
        en.ENsaveH()
        en.ENreport()
    except Exception as exc:  # guardamos el error real; nunca inventamos resultados
        errors.append(repr(exc))
    finally:
        try:
            en.ENclose()
        except Exception:
            pass
    runtime = time.perf_counter() - t0
    warnings, rpt_errors = parse_report(rpt)
    errors += rpt_errors
    if errors and not out.exists():
        raise RuntimeError(f"EPANET falló en {cfg.scenario_id}: {errors}")
    res = BinFile().read(str(out))
    idx = res.node["pressure"].index / 3600.0

    def fix(df):
        df = df.copy()
        df.index = idx
        return df

    # WNTR convierte las unidades del binario a SI (m3/s); pasamos caudales a L/s para el informe.
    return RunResult(
        cfg=cfg, net=net, inp=inp, rpt=rpt, out=out,
        node_pressure=fix(res.node["pressure"]), node_head=fix(res.node["head"]),
        node_demand=fix(res.node["demand"]) * 1000.0,
        link_flow=fix(res.link["flowrate"]) * 1000.0, link_velocity=fix(res.link["velocity"]),
        link_headloss=fix(res.link["headloss"]), link_status=fix(res.link["status"]),
        link_setting=fix(res.link["setting"]),
        warnings=warnings, errors=errors, epanet_version=epanet_version(), runtime_s=runtime,
    )
