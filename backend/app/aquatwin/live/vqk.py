"""Mensaje V/Q/K con marca temporal (contrato de la interfaz activo -> gemelo).

    {"k": "FT-A", "v": 28.04, "q": "GOOD", "t": "2026-11-30T10:15:02.000Z", "u": "L/s", "seq": 1532,
     "src": "planta-sim-01"}

k = clave del tag (catálogo), v = valor (null si no hay señal), q = calidad en origen
(GOOD | UNCERTAIN | BAD, como en OPC UA), t = marca temporal UTC ISO 8601 en origen,
u = unidad, seq = número de secuencia del emisor (detecta pérdidas y duplicados), src = emisor.
El gemelo AÑADE su propia evaluación de calidad (qg, motivo) sin borrar la de origen.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone

CALIDADES = ("GOOD", "UNCERTAIN", "BAD")
_ORDEN = {"GOOD": 0, "UNCERTAIN": 1, "BAD": 2}


def ahora_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def parse_t(t: str) -> datetime:
    return datetime.fromisoformat(t.replace("Z", "+00:00"))


def peor(a: str, b: str) -> str:
    return a if _ORDEN[a] >= _ORDEN[b] else b


def construir(k: str, v, q: str, u: str, seq: int, src: str, t: str | None = None) -> bytes:
    assert q in CALIDADES
    return json.dumps({"k": k, "v": v, "q": q, "t": t or ahora_iso(), "u": u, "seq": seq, "src": src},
                      ensure_ascii=False).encode()


class MensajeInvalido(ValueError):
    pass


def validar(payload: bytes) -> dict:
    """Valida la estructura; si falla, el mensaje se guarda en el lago como «rechazado» y no se procesa."""
    try:
        m = json.loads(payload)
    except (ValueError, UnicodeDecodeError) as e:
        raise MensajeInvalido(f"JSON no válido: {e}") from e
    for campo in ("k", "v", "q", "t", "seq"):
        if campo not in m:
            raise MensajeInvalido(f"falta el campo {campo}")
    if m["q"] not in CALIDADES:
        raise MensajeInvalido(f"calidad desconocida {m['q']}")
    try:
        parse_t(m["t"])
    except ValueError as e:
        raise MensajeInvalido(f"marca temporal no ISO 8601: {m['t']}") from e
    if m["v"] is not None and not isinstance(m["v"], (int, float, bool)):
        raise MensajeInvalido("valor no numérico")
    return m
