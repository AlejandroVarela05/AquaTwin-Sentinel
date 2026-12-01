"""Carga y validación de parámetros con procedencia obligatoria.

Cada hoja «parámetro» del YAML es un diccionario con ``valor``, ``unidad``, ``clase`` (A/B/C),
``data_id`` y ``fuente_id``. Una fuente ``HIP_EQUIPO`` exige clase C y una nota que justifique la
hipótesis. Así evitamos números «huérfanos» en el modelo.
"""
from __future__ import annotations

import copy
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterator

import pandas as pd
import yaml

from . import DATA_DIR, MODEL_DIR

PARAM_FILE = MODEL_DIR / "parametros.yaml"
CURVES_CSV = DATA_DIR / "processed" / "lowara_ensc_4p50_qh.csv"
REQUIRED = ("valor", "unidad", "clase", "data_id", "fuente_id")


class ProvenanceError(ValueError):
    """Parámetro sin procedencia suficiente: bloquea la generación del modelo."""


def is_param(node: Any) -> bool:
    return isinstance(node, dict) and "valor" in node


def iter_params(tree: Any, prefix: str = "") -> Iterator[tuple[str, dict]]:
    """Recorre el árbol y devuelve (ruta, parámetro) para cada hoja con ``valor``."""
    if is_param(tree):
        yield prefix, tree
        return
    if isinstance(tree, dict):
        for k, v in tree.items():
            yield from iter_params(v, f"{prefix}.{k}" if prefix else str(k))


def validate(tree: dict, known_sources: set[str] | None = None) -> list[str]:
    """Devuelve la lista de errores de procedencia (vacía si todo es trazable)."""
    errors = []
    for path, p in iter_params(tree):
        missing = [k for k in REQUIRED if k not in p or p[k] in (None, "")]
        if missing:
            errors.append(f"{path}: faltan {missing}")
            continue
        if p["clase"] not in ("A", "B", "C"):
            errors.append(f"{path}: clase inválida {p['clase']}")
        if p["fuente_id"] == "HIP_EQUIPO" and (p["clase"] != "C" or not p.get("nota")):
            errors.append(f"{path}: una hipótesis del equipo debe ser clase C y llevar nota justificativa")
        if p["clase"] == "A" and p["fuente_id"] == "HIP_EQUIPO":
            errors.append(f"{path}: un dato clase A no puede venir de una hipótesis")
        if known_sources is not None and p["fuente_id"] not in known_sources | {"HIP_EQUIPO"}:
            errors.append(f"{path}: fuente_id {p['fuente_id']} no está en research/FUENTES.csv")
    return errors


@dataclass
class Params:
    raw: dict

    def v(self, dotted: str) -> Any:
        node: Any = self.raw
        for k in dotted.split("."):
            node = node[k]
        return node["valor"] if is_param(node) else node

    def copy(self) -> "Params":
        return Params(copy.deepcopy(self.raw))

    def set(self, dotted: str, value: Any) -> None:
        """Modifica un valor (solo para escenarios/sensibilidad; nunca se guarda en el YAML base)."""
        node: Any = self.raw
        keys = dotted.split(".")
        for k in keys[:-1]:
            node = node[k]
        if is_param(node[keys[-1]]):
            node[keys[-1]]["valor"] = value
        else:
            node[keys[-1]] = value

    @property
    def slides(self) -> list[str]:
        return list(self.raw["toboganes"].keys())


def load_params(path: Path = PARAM_FILE, strict: bool = True) -> Params:
    raw = yaml.safe_load(Path(path).read_text())
    errs = validate(raw)
    if errs and strict:
        raise ProvenanceError("Parámetros sin procedencia:\n" + "\n".join(errs))
    return Params(raw)


def load_curve(model_name: str) -> pd.DataFrame:
    """Puntos Q-H (L/s, m) de un modelo de bomba del catálogo extraído (clase A)."""
    df = pd.read_csv(CURVES_CSV)
    sel = df[df["modelo"] == model_name].sort_values("Q_Ls")
    if sel.empty:
        raise KeyError(f"Curva {model_name} no encontrada en {CURVES_CSV}")
    return sel[["Q_Ls", "H_m"]].reset_index(drop=True)
