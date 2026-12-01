"""Rutas del gemelo EN VIVO (/api/vivo/*) y de los modelos encapsulados como servicio (/api/modelos/*).

Seguridad (roles por token «Authorization: Bearer <token>», tokens en config/secretos/credenciales.env):
  LECTOR   consulta estado, histórico, alertas y auditoría (en desarrollo, la lectura es abierta)
  OPERADOR además aplica recomendaciones y envía comandos al activo (lazo de retorno)
  ADMIN    además recarga la calibración del modelo
"""
from __future__ import annotations

import asyncio
import hmac
import json
import os

import numpy as np
from fastapi import APIRouter, Depends, Header, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from ..live.config import catalogo, entorno, secreto
from ..live.hydro import Fisica, Hidraulica, Operacion
from ..network import SLIDE_IDS, default_tcv_settings
from ..params import load_params

router = APIRouter()
GEMELO = {"g": None}
NIVEL = {"LECTOR": 1, "OPERADOR": 2, "ADMIN": 3}


def gemelo():
    g = GEMELO["g"]
    if g is None:
        raise HTTPException(503, "El gemelo en vivo no está arrancado (AQUATWIN_VIVO=1 y bróker/activo en marcha: scripts/arrancar_todo.sh)")
    return g


def _rol_de(auth: str | None) -> str | None:
    if not auth or not auth.lower().startswith("bearer "):
        return None
    tok = auth.split(" ", 1)[1].strip()
    for rol in ("ADMIN", "OPERADOR", "LECTOR"):
        ref = secreto(f"API_TOKEN_{rol}")
        if ref and hmac.compare_digest(tok, ref):
            return rol
    return None


def requiere(minimo: str):
    def dep(authorization: str | None = Header(default=None)) -> str:
        rol = _rol_de(authorization)
        if rol is None and minimo == "LECTOR" and not entorno().produccion:
            return "LECTOR(anónimo-desarrollo)"
        if rol is None:
            raise HTTPException(401, "Falta un token válido (Authorization: Bearer ...)")
        if NIVEL[rol] < NIVEL[minimo]:
            raise HTTPException(403, f"El rol {rol} no puede realizar esta acción (requiere {minimo})")
        return rol
    return dep


@router.get("/api/vivo/estado")
def vivo_estado(_r=Depends(requiere("LECTOR"))):
    return gemelo().foto()


@router.get("/api/vivo/stream")
async def vivo_stream(_r=Depends(requiere("LECTOR"))):
    """Suscripción del panel: Server-Sent Events con la foto del gemelo cada segundo."""
    g = gemelo()

    async def gen():
        while True:
            yield f"data: {json.dumps(g.foto(), ensure_ascii=False, default=str)}\n\n"
            await asyncio.sleep(1.0)
    return StreamingResponse(gen(), media_type="text/event-stream", headers={"Cache-Control": "no-cache"})


@router.get("/api/vivo/historico/{tag}")
def vivo_historico(tag: str, desde: str | None = None, hasta: str | None = None, limite: int = 2000, _r=Depends(requiere("LECTOR"))):
    if tag not in catalogo()["por_id"]:
        raise HTTPException(404, f"tag desconocido: {tag}")
    return {"tag": tag, "unidad": catalogo()["por_id"][tag]["unidad"], "lecturas": gemelo().lago.consultar(tag, desde, hasta, min(limite, 20000))}


@router.get("/api/vivo/catalogo")
def vivo_catalogo():
    c = catalogo()
    return {k: v for k, v in c.items() if k != "por_id"}


@router.get("/api/vivo/lago")
def vivo_lago(_r=Depends(requiere("LECTOR"))):
    return gemelo().lago.estadisticas()


@router.get("/api/vivo/auditoria")
def vivo_auditoria(_r=Depends(requiere("LECTOR"))):
    return gemelo().lago.leer_auditoria(100)


@router.post("/api/vivo/recomendacion/{rid}/aplicar")
def vivo_aplicar(rid: str, rol=Depends(requiere("OPERADOR"))):
    r = gemelo().aplicar_recomendacion(rid, rol)
    if not r["ok"]:
        raise HTTPException(409, r["motivo"])
    return r


class Comando(BaseModel):
    accion: str = Field(pattern="^(aplicar_configuracion|rearmar)$")
    bombas: list[str] = []
    toboganes: list[str] = []
    aislar_ramales: list[str] = []
    tcv_K: dict[str, float] = {}
    bomba: str | None = None
    confirmado_en_campo: bool = False


@router.post("/api/vivo/comandos")
def vivo_comando(c: Comando, rol=Depends(requiere("OPERADOR"))):
    r = gemelo().enviar_comando(c.model_dump(exclude_none=True), rol)
    if not r["ok"]:
        raise HTTPException(409, r["motivo"])
    return r


@router.post("/api/vivo/calibracion/recargar")
def vivo_recargar(_r=Depends(requiere("ADMIN"))):
    g = gemelo()
    g.recargar_calibracion()
    return {"ok": True, "modelo": g.cal["estado"]}


# --------------------------------------------------------------------- modelos encapsulados como servicio
_HID = {"h": None}


class Consulta(BaseModel):
    bombas: list[str] = ["P1"]
    toboganes: list[str] = list(SLIDE_IDS)
    ramales_aislados: list[str] = []
    fuga_cm2: float = Field(0.0, ge=0, le=60)
    calibrado: bool = True


@router.post("/api/modelos/hidraulico/estado")
def modelo_hidraulico(q: Consulta):
    """M-HID como servicio: estado permanente esperado para una configuración (EPANET 2.2)."""
    from ..live.engine import CAL_FILE
    import yaml
    p = load_params()
    fis = Fisica(fuga_cm2=q.fuga_cm2)
    if q.calibrado and CAL_FILE.exists():
        c = yaml.safe_load(CAL_FILE.read_text(encoding="utf-8"))["parametros"]
        p.set("boquillas.presion_residual_diseno", c["p_tobera_m"])
        fis = Fisica(rugosidad_mm=c["rugosidad_mm"], factor_altura_P1=c["factor_altura_P1"],
                     factor_rend_P1=1 - 0.6 * (1 - c["factor_altura_P1"]), p_tobera_m=c["p_tobera_m"], fuga_cm2=q.fuga_cm2)
    h = Hidraulica(p)
    op = Operacion(bombas=tuple(q.bombas), toboganes=tuple(q.toboganes), ramales_aislados=tuple(q.ramales_aislados), tcv_K=default_tcv_settings())
    return {"modelo": "M-HID", "calibrado": bool(q.calibrado and CAL_FILE.exists()), "estado": {k: round(v, 3) for k, v in h.estado(op, fis).items()}}


@router.get("/api/modelos/bomba/{ficha}/curva")
def modelo_bomba(ficha: str = "P1", q_max: float = 160.0):
    """M-BOMBA como servicio: curva H-Q y rendimiento del modelo de bomba (ajuste validado con el catálogo)."""
    from ..pump_model import modelo_bomba as mb
    try:
        m = mb(ficha)
    except KeyError as e:
        raise HTTPException(404, str(e)) from e
    qs = np.linspace(0, q_max, 33)
    return {"modelo": "M-BOMBA", "ficha": ficha, "coeficientes": m["coeficientes"], "validacion": m.get("validacion"),
            "curva": [{"Q_Ls": round(float(q), 1), "H_m": round(float(m["H"](q)), 2)} for q in qs if m["H"](q) > 0]}
