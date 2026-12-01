"""Configuración del gemelo en vivo: catálogo de tags, entorno (desarrollo/producción) y credenciales.

Las credenciales NUNCA están en el repositorio: `scripts/configurar_credenciales.py` las genera en
`config/secretos/` (excluido de Git) y cada proceso las lee de variables de entorno o de ese fichero.
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import yaml

from .. import ROOT

CATALOGO = ROOT / "config" / "catalogo_tags.yaml"
SECRETOS = Path(os.environ.get("AQUATWIN_SECRETOS", ROOT / "config" / "secretos"))
LAGO = Path(os.environ.get("AQUATWIN_LAGO", ROOT / "data" / "lake"))


@lru_cache(maxsize=1)
def catalogo() -> dict:
    with open(CATALOGO, encoding="utf-8") as f:
        c = yaml.safe_load(f)
    c["por_id"] = {t["id"]: t for t in c["tags"]}
    return c


def topic(tag_id: str) -> str:
    c = catalogo()
    return f"{c['raiz_topicos']}/{c['por_id'][tag_id]['clase']}/{tag_id}"


def topics_sistema() -> dict:
    r = catalogo()["raiz_topicos"]
    return {"estado_activo": f"{r}/sistema/estado", "comando": f"{r}/comandos/solicitud",
            "respuesta": f"{r}/comandos/respuesta", "fallos": f"{r}/simulacion/fallos",
            "todas_medidas": f"{r}/+/+"}


def _leer_env_fichero() -> dict:
    out = {}
    f = SECRETOS / "credenciales.env"
    if f.exists():
        for line in f.read_text(encoding="utf-8").splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.split("=", 1)
                out[k.strip()] = v.strip()
    return out


def secreto(nombre: str, defecto: str | None = None) -> str | None:
    """Variable de entorno > config/secretos/credenciales.env > valor por defecto."""
    return os.environ.get(nombre) or _leer_env_fichero().get(nombre) or defecto


@dataclass
class Entorno:
    nombre: str
    mqtt_host: str
    mqtt_port: int
    mqtt_tls: bool
    mqtt_ca: str | None

    @property
    def produccion(self) -> bool:
        return self.nombre == "produccion"


def entorno() -> Entorno:
    nombre = os.environ.get("AQUATWIN_ENTORNO", "desarrollo")
    tls = os.environ.get("MQTT_TLS", "1" if nombre == "produccion" else "0") == "1"
    return Entorno(nombre=nombre, mqtt_host=os.environ.get("MQTT_HOST", "127.0.0.1"),
                   mqtt_port=int(os.environ.get("MQTT_PORT", "8883" if tls else "1883")), mqtt_tls=tls,
                   mqtt_ca=os.environ.get("MQTT_CA", str(SECRETOS / "ca.crt") if tls else None))
