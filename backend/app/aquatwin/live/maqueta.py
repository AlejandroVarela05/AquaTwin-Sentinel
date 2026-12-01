"""Uso de la MAQUETA DIGITAL en los servicios: localizar en la jerarquía el elemento que señala el
diagnóstico y listar los tags y elementos relacionados (para la alerta, la recomendación y el 3D)."""
from __future__ import annotations

from functools import lru_cache

import yaml

from .. import ROOT

ESTRUCTURA = ROOT / "maqueta" / "estructura.yaml"
_CONTENEDORES = ("SITIO", "AREAS", "SISTEMAS", "EQUIPOS", "componentes")


@lru_cache(maxsize=1)
def indice() -> dict:
    """id -> {"ruta": [...], "tipo", "tags", "hijos"} recorriendo la jerarquía."""
    if not ESTRUCTURA.exists():
        return {}
    est = yaml.safe_load(ESTRUCTURA.read_text(encoding="utf-8"))
    out: dict = {}

    def walk(d: dict, ruta: list):
        for k, v in d.items():
            if not isinstance(v, dict):
                continue
            if k in _CONTENEDORES:
                walk(v, ruta)
            elif "tipo" in v:
                hijos = []
                for c in _CONTENEDORES:
                    if isinstance(v.get(c), dict):
                        hijos += list(v[c].keys())
                out[k] = {"ruta": ruta + [k], "tipo": v["tipo"], "tags": v.get("tags", []), "hijos": hijos,
                          "elemento_modelo": v.get("elemento_modelo")}
                walk(v, ruta + [k])
    walk(est, [])
    return out


def localizar(elemento: str | None) -> dict | None:
    if not elemento:
        return None
    idx = indice()
    e = idx.get(elemento)
    if e is None:  # puede ser un elemento del modelo EPANET (p. ej. J-HDR): buscamos quien lo referencia
        e = next((v for v in idx.values() if v.get("elemento_modelo") == elemento), None)
    if e is None:
        return None
    tags = set(e["tags"])
    for h in e["hijos"]:
        tags |= set(idx.get(h, {}).get("tags", []))
    return {"ruta": e["ruta"], "tipo": e["tipo"], "tags_relacionados": sorted(tags), "componentes": e["hijos"]}
