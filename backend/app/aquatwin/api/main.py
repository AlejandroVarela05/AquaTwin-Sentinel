"""API FastAPI del gemelo. Sirve el dashboard/3D y ejecuta EPANET 2.2 bajo demanda.

Arranque:  uvicorn aquatwin.api.main:app --port 8000   (o scripts/run_local.sh)
Todos los números que muestra el frontend salen de estos endpoints (resultados guardados o cálculos
EPANET en vivo); el frontend no contiene valores de simulación fijos.
"""
from __future__ import annotations

import csv
import io
import json
import logging
import os
import tempfile
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Optional

import yaml
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, JSONResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .. import MODEL_DIR, RESULTS_DIR, ROOT
from ..aquabot import PREDEFINED, answer
from ..decision import PlantState, recommend
from ..evaluation import admissible_now, kpis, pump_table
from ..network import SLIDE_IDS, ScenarioConfig, build_network
from ..params import is_param, iter_params, load_params
from ..provenance import run_metadata
from ..runner import epanet_version, run
from ..scenarios import timeseries

from . import vivo


@asynccontextmanager
async def lifespan(_app):
    """Con AQUATWIN_VIVO=1 arranca el gemelo en vivo (conector MQTT + ciclo del modelo). Sin él, la API
    sirve solo los resultados de los escenarios (modo análisis, el que usan las pruebas)."""
    g = None
    if os.environ.get("AQUATWIN_VIVO", "0") == "1":
        from ..live.connector import ConectorMQTT
        from ..live.engine import GemeloVivo
        logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(levelname)s %(message)s")
        g = GemeloVivo()
        g.arrancar(ConectorMQTT(g))
        vivo.GEMELO["g"] = g
    yield
    if g:
        g.detener()
        vivo.GEMELO["g"] = None


app = FastAPI(title="AquaTwin Sentinel API", version="1.1.0", lifespan=lifespan,
              description="Prototipo académico. No aprueba ni autoriza la operación de atracciones reales.")
app.include_router(vivo.router)
P = load_params()
WORK = Path(tempfile.mkdtemp(prefix="aquatwin_api_"))
SCEN = ["S00", "S01", "S02", "S03", "S04", "S05", "S06", "S07", "S08", "S09"]


def _json(path: Path):
    if not path.exists():
        raise HTTPException(404, f"No existe {path.relative_to(ROOT)}: ejecutad scripts/run_validation.py")
    return json.loads(path.read_text())


@app.get("/api/health")
def health():
    v = epanet_version()
    g = vivo.GEMELO["g"]
    return {"estado": "ok", "motor": f"EPANET {v // 10000}.{(v // 100) % 100}.{v % 100}", "modo_aquabot": "offline-determinista",
            "entorno": os.environ.get("AQUATWIN_ENTORNO", "desarrollo"),
            "gemelo_vivo": None if g is None else {"conector": bool(g.conector and g.conector.conectado), "activo": g.activo["estado"]}}


@app.get("/api/manifest")
def manifest():
    return _json(RESULTS_DIR / "manifest.json")


@app.get("/api/scenarios")
def scenarios():
    out = []
    for sid in SCEN:
        d = RESULTS_DIR / sid
        k = json.loads((d / "kpis.json").read_text()) if (d / "kpis.json").exists() else None
        f = json.loads((d / "ficha.json").read_text()) if (d / "ficha.json").exists() else {}
        out.append({"id": sid, "pregunta": f.get("pregunta"), "ejecutado": k is not None, "fecha": f.get("fecha_ejecucion"),
                    "disponibilidad": (k or {}).get("disponibilidad_servicio"), "energia_kWh": (k or {}).get("energia_kWh"),
                    "tiene_serie": (d / "timeseries.csv").exists()})
    return out


@app.get("/api/scenarios/{sid}")
def scenario(sid: str):
    sid = sid.upper()
    d = RESULTS_DIR / sid
    k = _json(d / "kpis.json")
    f = json.loads((d / "ficha.json").read_text()) if (d / "ficha.json").exists() else {}
    e = (d / "explicacion.md").read_text() if (d / "explicacion.md").exists() else ""
    figs = sorted(p.name for p in d.glob("*.png"))
    return {"id": sid, "kpis": k, "ficha": f, "explicacion": e, "figuras": [f"/results/{sid}/{x}" for x in figs],
            "ficheros": sorted(p.name for p in d.iterdir() if p.is_file())}


@app.get("/api/scenarios/{sid}/timeseries")
def scenario_ts(sid: str):
    f = RESULTS_DIR / sid.upper() / "timeseries.csv"
    if not f.exists():
        raise HTTPException(404, "Este escenario no tiene serie temporal (p. ej. S01 es diario y S09 comparativo)")
    rows = list(csv.DictReader(f.open()))
    cols = rows[0].keys()
    return {c: [r[c] if c in ("hora", "clase_dato") else float(r[c]) for r in rows] for c in cols}


@app.get("/api/network")
def network():
    """Geometría y topología (mismos IDs que el .inp, el P&ID y la escena 3D)."""
    net = build_network(P, ScenarioConfig())
    slides = {s: {**{k: (v["valor"] if is_param(v) else v) for k, v in P.raw["toboganes"][s].items()}, **net["branches"][s]} for s in SLIDE_IDS}
    return {"nodes": net["nodes"], "links": net["links"], "pumps": {k: {x: v[x] for x in ("id", "a", "b", "model", "sheet", "curve_q", "curve_h", "Q_bep", "eta_max")} for k, v in net["pumps"].items()},
            "curva_P3_mejora": build_network(P, ScenarioConfig(pump_models={"P1": "P1", "P2": "P3_mejora"}))["pumps"]["P2"]["curve_h"],
            "slides": slides, "datum": 100.0, "vaso": {"coords": P.v("vaso_R0.coords"), "superficie_m2": P.v("vaso_R0.superficie_lamina")}}


class SimRequest(BaseModel):
    modo: str = Field("instante", description="instante | jornada")
    p1: bool = True
    p2: bool = False
    p2_modelo: str = Field("P2", description="P2 (actual) | P3_mejora (alternativa B)")
    toboganes: dict = Field(default_factory=lambda: {s: True for s in SLIDE_IDS})
    factor_altura_p1: float = Field(1.0, ge=0.5, le=1.1)
    velocidad_p1: float = Field(1.0, ge=0.6, le=1.0)
    fuga_cm2: float = Field(0.0, ge=0.0, le=60.0)
    aislar_ramal_A: bool = False
    prefiltro_factor: float = Field(1.0, ge=1.0, le=100.0)
    rugosidad_mm: Optional[float] = Field(None, ge=0.0, le=1.0)
    fallo_p1_hora: Optional[str] = Field(None, pattern=r"^\d{1,2}:\d{2}$")
    arranque_p2_hora: Optional[str] = Field(None, pattern=r"^\d{1,2}:\d{2}$")


@app.post("/api/simulate")
def simulate(req: SimRequest):
    """Ejecuta EPANET con la configuración pedida, partiendo SIEMPRE del caso base (sin estado previo)."""
    if req.modo not in ("instante", "jornada"):
        raise HTTPException(422, "modo debe ser 'instante' o 'jornada'")
    bad = [s for s in req.toboganes if s not in SLIDE_IDS]
    if bad:
        raise HTTPException(422, f"Toboganes desconocidos: {bad}")
    cfg = ScenarioConfig(scenario_id="API", duration_h=24.0 if req.modo == "jornada" else 0.0, schedule=req.modo == "jornada",
                         pumps_on={"P1": req.p1, "P2": req.p2}, pump_models={"P1": "P1", "P2": req.p2_modelo},
                         pump_head_factor={"P1": req.factor_altura_p1, "P2": 1.0},
                         pump_eta_factor={"P1": 1 - 0.6 * (1 - req.factor_altura_p1), "P2": 1.0},
                         pump_speed={"P1": req.velocidad_p1, "P2": 1.0},
                         slides_open={s: bool(req.toboganes.get(s, True)) for s in SLIDE_IDS},
                         prefilter_k_factor=req.prefiltro_factor, roughness_mm=req.rugosidad_mm)
    if req.fuga_cm2 > 0:
        cfg.leak = {"area_cm2": req.fuga_cm2, "cd": 0.6, "start": "00:00"}
    if req.aislar_ramal_A:
        cfg.branch_isolate_at = {"A": "00:00"}
    if req.modo == "jornada":
        if req.fallo_p1_hora:
            cfg.pump_fail_at = {"P1": req.fallo_p1_hora}
        if req.arranque_p2_hora:
            cfg.pump_start_at = {"P2": req.arranque_p2_hora}
    try:
        r = run(P, cfg, WORK)
    except Exception as exc:  # error controlado: nunca devolvemos resultados inventados
        raise HTTPException(500, f"EPANET no pudo calcular esta configuración: {exc}")
    ts = timeseries(P, r)
    i = 0 if req.modo == "instante" else int((ts.t_h - 13.0).abs().idxmin())
    flows = {l: round(float(r.link_flow[l].iloc[i]), 3) for l in r.link_flow.columns}
    press = {n: round(float(r.node_pressure[n].iloc[i]), 3) for n in r.node_pressure.columns}
    pt = pump_table(P, r)
    pumps = {row.bomba: {"Q_Ls": round(row.Q_Ls, 2), "H_m": round(row.H_m, 2), "eta": round(row.eta_bomba, 3),
                         "P_elec_kW": round(row.P_elec_kW, 2), "en_marcha": bool(row.en_marcha)}
             for row in pt[abs(pt.t_h - ts.t_h.iloc[i]) < 1e-6].itertuples()}
    out = {"meta": run_metadata("API", None, {"configuracion": req.model_dump()}), "instante_h": 13.0 if req.modo == "instante" else float(ts.t_h.iloc[i]),
           "caudales_Ls": flows, "presiones_m": press, "bombas": pumps, "toboganes": admissible_now(P, r, i),
           "avisos": r.warnings, "clase_dato": "SIMULADO (EPANET 2.2)",
           "aviso": "«cumple_criterios_del_caso» no es una autorización de apertura."}
    if req.modo == "jornada":
        out["kpis"] = kpis(P, r)
        out["serie"] = {c: ts[c].round(3).tolist() for c in ("t_h", "Q_TBG-A", "Q_TBG-B", "Q_TBG-C", "Q_TOT", "P_HDR_m", "Pel_P1_kW", "Pel_P2_kW", "Q_fuga")}
    return out


class DecideRequest(BaseModel):
    bombas_disponibles: list = Field(default_factory=lambda: ["P2"])
    ramales_aislados: list = Field(default_factory=list)
    fuga_cm2: float = 0.0
    factor_altura_p1: float = 1.0
    sensores_ok: bool = True
    variador_p1: bool = False


@app.post("/api/decide")
def decide(req: DecideRequest):
    if not set(req.bombas_disponibles) <= {"P1", "P2"}:
        raise HTTPException(422, "bombas_disponibles solo admite P1 y P2")
    st = PlantState(pumps_available=tuple(req.bombas_disponibles), isolated_branches=tuple(req.ramales_aislados),
                    leak={"area_cm2": req.fuga_cm2, "cd": 0.6} if req.fuga_cm2 > 0 else None,
                    pump_head_factor={"P1": req.factor_altura_p1, "P2": 1.0}, sensors_ok=req.sensores_ok,
                    vfd_on=("P1",) if req.variador_p1 else (), speeds=(1.0, 0.97, 0.94, 0.91) if req.variador_p1 else (1.0,))
    if not req.bombas_disponibles:
        return {"decision": "PARADA / REVISIÓN POR PERSONAL COMPETENTE", "motivo": "No hay ninguna bomba disponible.", "opciones": []}
    return recommend(P, st, WORK, max_pumps=min(2, len(req.bombas_disponibles)))


class AskRequest(BaseModel):
    pregunta: str = Field(..., min_length=1, max_length=500)
    escenario: str = "S00"


@app.post("/api/aquabot")
def aquabot(req: AskRequest):
    g = vivo.GEMELO["g"]
    return answer(req.pregunta, req.escenario, foto_vivo=g.foto() if g else None, vivo_disponible=g is not None)


@app.get("/api/aquabot/preguntas")
def aquabot_q():
    return PREDEFINED


@app.get("/api/legal")
def legal():
    return list(csv.DictReader((ROOT / "legal" / "MATRIZ_NORMATIVA.csv").open()))


@app.get("/api/sources")
def sources():
    f = ROOT / "research" / "FUENTES.csv"
    return list(csv.DictReader(f.open())) if f.exists() else []


@app.get("/api/params")
def params():
    return [{"ruta": k, **{x: v.get(x) for x in ("valor", "unidad", "clase", "data_id", "fuente_id", "nota")}} for k, v in iter_params(P.raw)]


@app.get("/api/ai")
def ai():
    r = _json(ROOT / "ai" / "experiments" / "resultados_ia.json")
    return {"meta": r["meta"], "completa": r["config_completa"]["resumen"], "minima": r["config_minima"]["resumen"],
            "recall_por_clase": {m: v["recall_por_clase"] for m, v in r["config_completa"]["replica0"].items() if not m.startswith("_")},
            "importancias_M2": r["config_completa"]["replica0"]["_m2_importancias"], "ruido": r["sensibilidad_ruido"]}


@app.get("/api/analysis/{name}")
def analysis(name: str):
    if not name.replace("_", "").isalnum():
        raise HTTPException(400, "nombre inválido")
    return _json(RESULTS_DIR / "analisis" / f"{name}.json")


@app.get("/api/export/{sid}.csv")
def export_csv(sid: str):
    f = RESULTS_DIR / sid.upper() / "timeseries.csv"
    if not f.exists():
        raise HTTPException(404, "sin serie")
    return FileResponse(f, media_type="text/csv", filename=f"aquatwin_{sid.upper()}_timeseries.csv")


@app.get("/api/export/{sid}.json")
def export_json(sid: str):
    return JSONResponse(scenario(sid), headers={"Content-Disposition": f"attachment; filename=aquatwin_{sid.upper()}.json"})


@app.get("/api/model.inp", response_class=PlainTextResponse)
def model_inp():
    return (MODEL_DIR / "base_aquatwin.inp").read_text()


app.mount("/maqueta", StaticFiles(directory=ROOT / "maqueta"), name="maqueta")
app.mount("/results", StaticFiles(directory=RESULTS_DIR), name="results")
app.mount("/reports", StaticFiles(directory=ROOT / "reports"), name="reports")
app.mount("/", StaticFiles(directory=ROOT / "frontend", html=True), name="frontend")
