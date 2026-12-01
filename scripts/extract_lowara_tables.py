"""Extrae de forma reproducible las curvas Q-H del catálogo oficial Lowara e-NSC (Xylem).

Fuente: data/raw/web/B02_LOWARA_ENSC_2015_DE.pdf (catálogo técnico e-NSC 50 Hz, ISO 9906:2012
grado 3B), página impresa 43: «Hydraulische Leistungstabelle bei 50 Hz, 4-polig», series 100-150.

Por qué no copiamos el texto sin más: al extraer texto del PDF se pierden las celdas vacías y los
valores de altura se desplazan de columna (lo comprobamos: la fila 150-315/300 parecía tener su
mejor rendimiento a 85 L/s, cuando la curva gráfica de la página 109 lo sitúa en ~103 L/s).
Por eso asignamos cada valor a la columna de caudal cuyo borde derecho está más próximo
(las cifras de la tabla están alineadas a la derecha). El resultado se contrasta en
tests/test_provenance.py con dos lecturas visuales de la curva de la página 109.

Salida: data/processed/lowara_ensc_4p50_qh.csv (clase A: dato documentado del fabricante).
"""
from __future__ import annotations

import csv
import hashlib
import sys
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parents[1]
PDF = ROOT / "data/raw/web/B02_LOWARA_ENSC_2015_DE.pdf"
OUT = ROOT / "data/processed/lowara_ensc_4p50_qh.csv"
PAGE_INDEX = 42  # página impresa 43
MODELS = {"125-250/110", "125-250/150", "150-250/300", "150-315/300", "150-315/370", "150-315/450"}


def num(s: str) -> float:
    return float(s.replace(",", "."))


def main() -> None:
    doc = pymupdf.open(PDF)
    words = doc[PAGE_INDEX].get_text("words")
    lines: dict[float, list] = {}
    for w in words:  # agrupamos por renglón con tolerancia de 1 pt (redondear y partía la fila 150-315/370)
        key = next((k for k in lines if abs(k - w[1]) <= 1.0), w[1])
        lines.setdefault(key, []).append(w)
    header_cols: list[tuple[float, float]] = []  # (x1 borde derecho, Q L/s)
    rows = []
    for y in sorted(lines):
        ws = sorted(lines[y], key=lambda w: w[0])
        tokens = [w[4] for w in ws]
        if "l/s" in tokens:
            i = tokens.index("l/s")
            header_cols = [(w[2], num(w[4])) for w in ws[i + 1:]]
            continue
        if not ws or ws[0][4] not in MODELS:
            continue
        model = ws[0][4]
        kw = num(ws[1][4])
        # columnas (1) Ø completo, (2) rendimiento hidráulico, (3) Ø recortado: x < 215
        meta = [w for w in ws[2:] if w[0] < 215]
        vals = [w for w in ws[2:] if w[0] >= 215]
        eta = next((num(w[4]) for w in meta if 150 <= w[0] < 185), None)
        diam = [num(w[4]) for w in meta if not (150 <= w[0] < 185)]
        for w in vals:
            x1 = w[2]
            col = min(header_cols, key=lambda c: abs(c[0] - x1))
            if abs(col[0] - x1) > 8:
                sys.exit(f"Valor {w[4]} de {model} sin columna clara (x1={x1:.1f})")
            rows.append({"modelo": f"e-NSC {model}", "P2_nominal_kW": kw,
                         "diametro_rodete_mm": diam[0] if diam else "",
                         "eta_hidraulico_max_pct": eta, "Q_Ls": col[1], "H_m": num(w[4]),
                         "fuente_id": "B02_LOWARA_ENSC_2015_DE", "pagina": 43,
                         "clase": "A", "nota": "Tabla 4 polos 50 Hz, ISO 9906:2012 grado 3B"})
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=list(rows[0]))
        wr.writeheader()
        wr.writerows(rows)
    sha = hashlib.sha256(PDF.read_bytes()).hexdigest()[:16]
    print(f"{len(rows)} puntos Q-H de {len({r['modelo'] for r in rows})} modelos -> {OUT} (pdf sha256 {sha}…)")


if __name__ == "__main__":
    main()
