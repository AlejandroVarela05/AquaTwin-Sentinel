"""API: endpoints, errores controlados y coherencia de IDs entre .inp, API y escena 3D."""
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from aquatwin.api.main import app

ROOT = Path(__file__).resolve().parents[1]
c = TestClient(app)


def test_health_motor_epanet():
    r = c.get("/api/health").json()
    assert r["motor"] == "EPANET 2.2.0"


def test_ids_de_red_coinciden_con_el_inp():
    net = c.get("/api/network").json()
    inp = (ROOT / "model" / "base_aquatwin.inp").read_text()
    for nid in net["nodes"]:
        assert f" {nid} " in inp
    for lid in net["links"]:
        assert f" {lid} " in inp
    assert set(net["slides"]) == {"TBG-A", "TBG-B", "TBG-C"}


def test_simulate_instante_coincide_con_caso_base():
    r = c.post("/api/simulate", json={}).json()
    assert r["toboganes"]["TBG-B"]["Q_Ls"] == pytest.approx(25.0, abs=0.1)
    assert r["clase_dato"].startswith("SIMULADO")


def test_simulate_parar_p1_cambia_resultado():
    r = c.post("/api/simulate", json={"p1": False, "p2": True}).json()
    assert r["bombas"]["P2"]["en_marcha"] and not r["toboganes"]["TBG-B"]["cumple_criterios_del_caso"]


def test_simulate_jornada_devuelve_kpis_y_serie():
    r = c.post("/api/simulate", json={"modo": "jornada", "fallo_p1_hora": "14:00"}).json()
    assert len(r["serie"]["t_h"]) == 289 and r["kpis"]["disponibilidad_servicio"] < 1.0


@pytest.mark.parametrize("body", [{"modo": "otro"}, {"factor_altura_p1": 3}, {"toboganes": {"TBG-Z": True}}, {"fallo_p1_hora": "mañana"}])
def test_entradas_invalidas_dan_error_controlado(body):
    assert c.post("/api/simulate", json=body).status_code == 422


def test_escenario_inexistente_404():
    assert c.get("/api/scenarios/S77").status_code == 404


def test_decide_y_aquabot():
    d = c.post("/api/decide", json={"bombas_disponibles": ["P2"]}).json()
    assert d["opcion"]["admisible"]
    assert c.post("/api/decide", json={"bombas_disponibles": []}).json()["decision"].startswith("PARADA")
    a = c.post("/api/aquabot", json={"pregunta": "¿Por qué baja la presión?", "escenario": "S04"}).json()
    assert a["estado"] == "OK"


def test_frontend_y_figuras_servidos():
    assert c.get("/").status_code == 200 and "AquaTwin" in c.get("/").text
    assert c.get("/results/S00/S00_caudales.png").status_code == 200
    assert c.get("/public/vendor/three/three.module.js").status_code == 200


def test_frontend_no_contiene_resultados_fijos():
    js = (ROOT / "frontend" / "src" / "app.js").read_text() + (ROOT / "frontend" / "src" / "scene3d.js").read_text()
    for literal in ("103.1", "28.03", "25.04", "50.03", "285.9"):
        assert literal not in js
