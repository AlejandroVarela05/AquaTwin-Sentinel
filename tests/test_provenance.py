"""Procedencia: ningún parámetro sin fuente, ninguna norma inaccesible presentada como verificada."""
import copy
import csv
import json
from pathlib import Path

import pandas as pd
import pytest
import yaml

from aquatwin.params import ProvenanceError, iter_params, validate

ROOT = Path(__file__).resolve().parents[1]
ALLOWED = {"APLICABLE_VERIFICADO", "APLICABLE_NO_VERIFICADO", "CONDICIONADO", "NO_APLICABLE_MOTIVADO",
           "NORMA_NO_ACCESIBLE", "FUERA_DEL_ALCANCE", "REQUIERE_INSPECCION_REAL"}


def raw():
    return yaml.safe_load((ROOT / "model" / "parametros.yaml").read_text())


def sources():
    return {r["fuente_id"]: r for r in csv.DictReader((ROOT / "research" / "FUENTES.csv").open())}


def test_todos_los_parametros_tienen_procedencia_y_fuente_registrada():
    assert validate(raw(), set(sources())) == []


def test_parametro_sin_fuente_bloquea():
    r = copy.deepcopy(raw())
    del r["toboganes"]["TBG-A"]["Q_min"]["fuente_id"]
    assert validate(r)
    from aquatwin.params import load_params
    p = ROOT / "tests" / "fixtures" / "_param_roto.yaml"
    p.write_text(yaml.safe_dump(r, allow_unicode=True))
    with pytest.raises(ProvenanceError):
        load_params(p)
    p.unlink()


def test_hipotesis_no_puede_ser_clase_A():
    r = copy.deepcopy(raw())
    r["boquillas"]["presion_residual_diseno"]["clase"] = "A"
    assert any("hipótesis" in e or "clase A" in e for e in validate(r))


def test_matriz_equipos_cubre_todos_los_data_id():
    m = pd.read_csv(ROOT / "research" / "MATRIZ_EQUIPOS.csv")
    ids = {p["data_id"] for _, p in iter_params(raw())}
    assert ids <= set(m.data_id), ids - set(m.data_id)


def test_fuentes_descargadas_tienen_hash_y_fecha():
    for sid, r in sources().items():
        if r["estado_verificacion"] == "VERIFICADA_DESCARGADA":
            assert len(r["sha256"]) == 64 and r["fecha_consulta"], sid
        if not r["url"]:
            assert r["estado_verificacion"] != "VERIFICADA_DESCARGADA", sid


def test_curva_lowara_extraida_coincide_con_lecturas_de_la_grafica():
    d = pd.read_csv(ROOT / "data" / "processed" / "lowara_ensc_4p50_qh.csv")
    p1 = d[d.modelo == "e-NSC 150-315/300"].set_index("Q_Ls").H_m
    assert p1[102.5] == pytest.approx(23.5)  # punto 84,2 % de la curva pág. 109 (~370 m3/h, ~23,5 m)
    assert p1[136.9] == pytest.approx(16.5)  # ~493 m3/h, ~16,5-17 m en la gráfica


def test_matriz_normativa_estados_validos_y_normas_de_pago_no_verificadas():
    rows = list(csv.DictReader((ROOT / "legal" / "MATRIZ_NORMATIVA.csv").open()))
    assert len(rows) >= 25
    for r in rows:
        assert r["estado"] in ALLOWED, r
        if r["estado"] == "APLICABLE_VERIFICADO":
            assert r["fuente_verificada"] and r["fuente_verificada"] != "Ninguna"
        if "UNE" in r["norma"] or "EN 1069" in r["norma"]:
            assert r["estado"] == "NORMA_NO_ACCESIBLE"


def test_ningun_umbral_atribuido_a_una_une():
    txt = (ROOT / "model" / "parametros.yaml").read_text()
    assert "UNE" not in txt and "EN 1069" not in txt


def test_derogacion_parcial_rd742_registrada_correctamente():
    rows = list(csv.DictReader((ROOT / "legal" / "MATRIZ_NORMATIVA.csv").open()))
    da3 = [r for r in rows if "adicional tercera" in r["articulo_apartado"].lower()]
    assert da3 and "952/2026" in da3[0]["texto_o_parafrasis_fiel"] and da3[0]["estado"] == "NO_APLICABLE_MOTIVADO"
    assert any(r["articulo_apartado"].startswith("Art. 2.2.a") and r["estado"] == "APLICABLE_VERIFICADO" for r in rows)
