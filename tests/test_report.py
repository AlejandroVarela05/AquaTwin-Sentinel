"""Informe: los KPI del PDF coinciden con los resultados y no hay marcadores sin resolver."""
import json
import re
from pathlib import Path

import pypdf

ROOT = Path(__file__).resolve().parents[1]


def pdf_text(name):
    return "\n".join(p.extract_text() for p in pypdf.PdfReader(ROOT / "reports" / name).pages)


def test_memoria_contiene_kpis_del_manifiesto():
    txt = re.sub(r"\s+", " ", pdf_text("MEMORIA_FINAL.pdf"))
    v = json.loads((ROOT / "reports" / "valores_informe.json").read_text())
    k = json.loads((ROOT / "results" / "S00" / "kpis.json").read_text())
    assert v["qP1"] == f"{k['punto_P1']['Q_Ls']:.1f}".replace(".", ",")
    for key in ("qP1", "hP1", "pelP1", "s3_disp", "m1_f1", "s4_qf", "recirc", "perd"):
        assert v[key] in txt, key
    assert "<<FALTA" not in txt and "{{" not in txt


def test_informe_no_presenta_aprobaciones():
    txt = pdf_text("MEMORIA_FINAL.pdf").lower()
    assert "parque aprobado" not in txt and "certificamos" not in txt
    assert "sí, con condiciones" in txt


def test_resumen_y_decisiones_generados():
    for f in ("RESUMEN_EJECUTIVO.pdf", "INFORME_DECISIONES.pdf"):
        assert len(pypdf.PdfReader(ROOT / "reports" / f).pages) >= 1


def test_presentacion_existe_y_tiene_notas():
    from pptx import Presentation
    p = Presentation(ROOT / "presentation" / "AquaTwin_Presentacion.pptx")
    assert len(p.slides) >= 10
    assert all(s.has_notes_slide and s.notes_slide.notes_text_frame.text for s in p.slides)
