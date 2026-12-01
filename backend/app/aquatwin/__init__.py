"""AquaTwin Sentinel: gemelo digital académico de la zona de tres toboganes de un parque ficticio.

Paquete núcleo. EPANET 2.2 (librería oficial incluida en WNTR 1.5.0) es el único motor hidráulico de
referencia; el resto de módulos (sensores, IA, decisiones, AquaBot, 3D) consumen sus resultados.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
MODEL_DIR = ROOT / "model"
RESULTS_DIR = ROOT / "results"
DATA_DIR = ROOT / "data"
SCEN_DIR = ROOT / "scenarios"

__version__ = "1.0.0"
