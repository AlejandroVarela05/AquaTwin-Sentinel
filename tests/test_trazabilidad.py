"""Trazabilidad completa en ambos sentidos: capacidad -> requisito -> componente -> prueba."""
import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
R = yaml.safe_load((ROOT / "docs" / "cap7" / "requisitos.yaml").read_text(encoding="utf-8"))
TESTS = set(re.findall(r"^def (test_\w+)", "\n".join(p.read_text(encoding="utf-8") for p in (ROOT / "tests").glob("test_*.py")), re.M))
E2E = set(re.findall(r"(E2E-0\d)", (ROOT / "scripts" / "prueba_extremo_a_extremo.py").read_text(encoding="utf-8")))


def test_entre_20_y_40_requisitos_con_id_unico_prioridad_y_metodo():
    ids = [q["id"] for q in R["requisitos"]]
    assert 20 <= len(ids) <= 40 and len(ids) == len(set(ids))
    for q in R["requisitos"]:
        assert q["prio"] in ("I", "D") and q["metodo"] in ("P", "E", "A", "N") and q["criterio"] and q["pruebas"]


def test_cada_requisito_deriva_de_una_capacidad_y_se_asigna_a_componentes():
    for q in R["requisitos"]:
        assert q["cap"] in R["capacidades"]
        assert q["comp"] and all(c in R["componentes"] for c in q["comp"])


def test_sin_capacidades_ni_componentes_huerfanos():
    caps = {q["cap"] for q in R["requisitos"]}
    comps = {c for q in R["requisitos"] for c in q["comp"]}
    assert caps == set(R["capacidades"]) and comps == set(R["componentes"])


def test_toda_prueba_referenciada_existe():
    for q in R["requisitos"]:
        for ref in q["pruebas"]:
            if ref.startswith("test_"):
                assert ref in TESTS, (q["id"], ref)
            elif ref.startswith("E2E-"):
                assert ref in E2E, (q["id"], ref)
            elif not ref.startswith("PENDIENTE"):
                assert ref.startswith("docs/evidencias/"), (q["id"], ref)
