"""Pruebas del gemelo EN VIVO sin red: el simulador del activo y el gemelo se conectan en el mismo proceso
(planta.paso() -> gemelo.ingerir()), con la misma carga útil V/Q/K que viaja por MQTT."""
import json
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "simulador"))


@pytest.fixture()
def par(tmp_path):
    from planta import PlantaSimulada
    from aquatwin.live.engine import GemeloVivo
    from aquatwin.live.lake import Lago
    planta = PlantaSimulada(seed=11)
    g = GemeloVivo(lago=Lago(tmp_path))
    return planta, g


def _ciclos(planta, g, n, dt=2.0):
    t = datetime.now(timezone.utc)
    for _ in range(n):
        for tp, pl, rt in planta.paso(dt):
            g.ingerir(tp, pl, datetime.now(timezone.utc), retenido=False)
        g.activo = {"estado": "online", "t": t.isoformat(), "motivo": None}
        g.ciclo()


def test_vqk_rechaza_mensajes_mal_formados(tmp_path):
    from aquatwin.live import vqk
    with pytest.raises(vqk.MensajeInvalido):
        vqk.validar(b"no es json")
    with pytest.raises(vqk.MensajeInvalido):
        vqk.validar(json.dumps({"k": "FT-A", "v": 1, "q": "MAYBE", "t": "2026-11-30T10:00:00Z", "seq": 1}).encode())
    with pytest.raises(vqk.MensajeInvalido):
        vqk.validar(json.dumps({"k": "FT-A", "v": 1, "q": "GOOD", "t": "ayer", "seq": 1}).encode())
    m = vqk.validar(vqk.construir("FT-A", 28.0, "GOOD", "L/s", 1, "x"))
    assert m["k"] == "FT-A" and m["t"].endswith("Z")


def test_lago_guarda_en_bruto_antes_de_procesar_incluso_rechazados(par):
    _, g = par
    g.ingerir("aquapark/galicia/zona-toboganes/medidas/FT-A", b"{basura", datetime.now(timezone.utc))
    raw = list((g.lago.raiz / "raw").glob("*.jsonl"))
    assert raw and "rechazado" in raw[0].read_text()


def test_calidad_fuera_de_rango_y_dato_obsoleto(par):
    from aquatwin.live import vqk
    _, g = par
    now = datetime.now(timezone.utc)
    g.ingerir("x/medidas/FT-A", vqk.construir("FT-A", 999.0, "GOOD", "L/s", 1, "t"), now)
    assert g.actual["FT-A"]["q"] == "BAD" and g.actual["FT-A"]["motivo"] == "fuera_de_rango"
    g.ingerir("x/medidas/FT-B", vqk.construir("FT-B", 25.0, "GOOD", "L/s", 2, "t"), now - timedelta(seconds=30))
    cur = g._calidad_vigente(now)
    assert cur["FT-B"]["q"] == "BAD" and cur["FT-B"]["motivo"] == "dato_obsoleto"


def test_dato_reenviado_tras_corte_va_al_historico_sin_pisar_el_actual(par):
    from aquatwin.live import vqk
    _, g = par
    now = datetime.now(timezone.utc)
    g.ingerir("x/medidas/FT-A", vqk.construir("FT-A", 28.0, "GOOD", "L/s", 10, "t", vqk.ahora_iso()), now)
    viejo = (now - timedelta(seconds=60)).isoformat(timespec="milliseconds").replace("+00:00", "Z")
    g.ingerir("x/medidas/FT-A", vqk.construir("FT-A", 20.0, "GOOD", "L/s", 5, "t", viejo), now)
    assert g.actual["FT-A"]["v"] == 28.0
    h = g.lago.consultar("FT-A")
    assert any(l["retrasado"] and l["v"] == 20.0 for l in h)


def test_activo_desconectado_marca_todo_bad_y_suspende_diagnostico(par):
    planta, g = par
    _ciclos(planta, g, 3)
    g.ingerir("aquapark/galicia/zona-toboganes/sistema/estado", json.dumps({"estado": "offline", "motivo": "LWT"}).encode(), datetime.now(timezone.utc))
    g.ciclo()
    cur = g._calidad_vigente(datetime.now(timezone.utc))
    assert all(a["q"] == "BAD" and a["motivo"] == "activo_desconectado" for a in cur.values())
    assert g.diagnostico["estado"] == "sin_datos_fiables"
    assert any(a["id"] == "activo_offline" for a in g._alertas_activas.values())


def test_operacion_normal_sin_falsas_alarmas(par):
    planta, g = par
    _ciclos(planta, g, 40)
    assert g.diagnostico["estado"] == "normal", g.diagnostico
    assert not g._alertas_activas


def test_fuga_ramal_A_se_diagnostica_y_se_estima(par):
    planta, g = par
    _ciclos(planta, g, 10)
    planta.inyectar({"tipo": "fuga_ramal_A", "area_cm2": 20})
    _ciclos(planta, g, 15)
    assert g.diagnostico["estado"] == "fuga_ramal_A", g.diagnostico
    real = planta.verdad_actual()["Q_fuga"]
    est = g.estimaciones["fuga"]["caudal_fuga_estimado_Ls"]
    assert abs(est - real) / real < 0.25, (est, real)
    assert g.diagnostico["maqueta"]["ruta"][-1] == "RAMAL-A"  # la maqueta localiza el elemento


def test_sensor_congelado_se_detecta_por_calidad(par):
    planta, g = par
    _ciclos(planta, g, 5)
    planta.inyectar({"tipo": "sensor", "tag": "FT-B", "modo": "congelado"})
    _ciclos(planta, g, 20)
    assert g.actual["FT-B"]["motivo"] == "posible_congelado"
    assert "sensor_FT-B" in g._alertas_activas


def test_disparo_P1_genera_recomendacion_y_el_lazo_la_ejecuta(par):
    planta, g = par
    _ciclos(planta, g, 3)
    planta.inyectar({"tipo": "disparo_bomba", "bomba": "P1"})
    _ciclos(planta, g, 2)
    t0 = time.time()
    while (g.recomendacion is None or g._reco_en_curso) and time.time() - t0 < 60:
        time.sleep(0.2)
    r = g.recomendacion
    assert r and r["decision"] == "OPERAR CON CONDICIONES" and r["comando"]["bombas"] == ["P2"]
    assert len(r["comando"]["toboganes"]) == 2  # P2 sola no sostiene los tres toboganes
    ack = planta.aplicar_comando({**r["comando"], "id": "t1"})
    assert ack["resultado"] == "EJECUTADO"
    _ciclos(planta, g, 3)
    for s in r["comando"]["toboganes"]:
        m = g.estimaciones["margen_ventana_Ls"][s]
        assert m["margen"] >= 0, (s, m)


def test_enclavamientos_del_activo(par):
    planta, _ = par
    planta.inyectar({"tipo": "disparo_bomba", "bomba": "P1"})
    ack = planta.aplicar_comando({"id": "x", "accion": "aplicar_configuracion", "bombas": ["P1"], "toboganes": ["TBG-A"]})
    assert ack["resultado"] == "RECHAZADO" and "enclavamiento" in ack["motivo"]
    assert planta.aplicar_comando({"id": "y", "accion": "rearmar", "bomba": "P1"})["resultado"] == "RECHAZADO"
    assert planta.aplicar_comando({"id": "z", "accion": "rearmar", "bomba": "P1", "confirmado_en_campo": True})["resultado"] == "EJECUTADO"
    assert planta.aplicar_comando({"id": "w", "accion": "abrir_compuerta"})["resultado"] == "RECHAZADO"


def test_calidad_agua_alerta_al_responsable(par):
    planta, g = par
    _ciclos(planta, g, 2)
    planta.inyectar({"tipo": "dosificadora_parada"})
    _ciclos(planta, g, 60, dt=4.0)
    al = [a for a in g._alertas_activas.values() if "AT-CL" in a["id"]]
    assert al and al[0]["destinatario"] == "Responsable de calidad del agua"


def test_gemelo_no_lee_la_verdad_oculta_del_activo():
    """El gemelo debe estimar los parámetros del activo calibrando, no leyéndolos."""
    for f in (ROOT / "backend").rglob("*.py"):
        assert "verdad_oculta" not in f.read_text(encoding="utf-8"), f


def test_api_vivo_exige_roles():
    from fastapi.testclient import TestClient
    from aquatwin.api.main import app
    from aquatwin.live.config import secreto
    c = TestClient(app)
    body = {"accion": "aplicar_configuracion", "bombas": ["P1"], "toboganes": ["TBG-A"]}
    assert c.post("/api/vivo/comandos", json=body).status_code == 401
    if secreto("API_TOKEN_LECTOR"):
        assert c.post("/api/vivo/comandos", json=body, headers={"Authorization": f"Bearer {secreto('API_TOKEN_LECTOR')}"}).status_code == 403
    assert c.post("/api/vivo/comandos", json=body, headers={"Authorization": "Bearer inventado"}).status_code == 401


def test_catalogo_coherente_con_sensores_virtuales():
    from aquatwin.live.config import catalogo
    from aquatwin.sensors import SENSORS
    cat = catalogo()["por_id"]
    for sid, s in SENSORS.items():
        assert sid.replace("FT", "FT") in cat
        assert cat[sid]["unidad"] == s["unidad"] and cat[sid]["variable_modelo"] == s["var"]
        assert cat[sid]["sigma_rel"] == s["sigma_rel"] and cat[sid]["sigma_abs"] == s["sigma_abs"]


def test_maqueta_glb_ids_y_tags_coinciden():
    import struct
    from aquatwin.live.config import catalogo
    from aquatwin.network import ScenarioConfig, build_network
    from aquatwin.params import load_params
    b = (ROOT / "maqueta" / "zona_toboganes.glb").read_bytes()
    n = struct.unpack("<I", b[12:16])[0]
    nodes = {x["name"]: x.get("extras", {}) for x in json.loads(b[20:20 + n])["nodes"]}
    net = build_network(load_params(), ScenarioConfig())
    for lid in net["links"]:
        assert lid in nodes
    for t in catalogo()["tags"]:
        if t["clase"] == "medidas" and not t["id"].startswith("AT-"):
            assert t["id"] in nodes and t["id"] in nodes[t["id"]]["tags"]
    assert "FT-A" in nodes["TBG-A"]["tags"] and nodes["P1"]["padre"] == "SALA-BOMBAS"


def test_m_bomba_validada_con_datos_reales_de_catalogo():
    from aquatwin.pump_model import CRITERIO_ERROR_MAX_PCT, validar
    v = validar()["familias"]["e-NSC 150-315"]["afinidad_generalizada"]["validacion"]
    assert v["n"] == 9 and v["error_max_pct"] <= CRITERIO_ERROR_MAX_PCT and v["R2"] > 0.99


def test_m_hid_calibrado_cumple_criterios_en_validacion_independiente():
    d = json.loads((ROOT / "results" / "validacion_modelos" / "m_hid_calibracion_validacion.json").read_text())
    cal = {c for c, v in d["configuraciones"].items() if v["grupo"] == "calibracion"}
    val = {c for c, v in d["configuraciones"].items() if v["grupo"] == "validacion"}
    assert cal and val and not (cal & val)
    assert d["acepta_global"] is True
    assert all(d["calibrado_validacion"][t]["RMSE"] < d["nominal_validacion"][t]["RMSE"] for t in ("FT-A", "FT-B", "FT-TOT"))


def test_transmisor_en_cero_de_escala_no_se_marca_congelado(par):
    """Tobogán C cerrado: FT-C repite 0 (mínimo de escala) y NO es un sensor congelado; un valor distinto de 0
    repetido 20 veces sí lo es."""
    from aquatwin.live import vqk
    _, g = par
    now = datetime.now(timezone.utc)
    for i in range(20):
        g.ingerir("x/medidas/FT-C", vqk.construir("FT-C", 0.0, "GOOD", "L/s", i, "t"), now)
        g.ingerir("x/medidas/FT-B", vqk.construir("FT-B", 24.5, "GOOD", "L/s", 100 + i, "t2"), now)
    assert g.actual["FT-C"]["q"] == "GOOD" and g.actual["FT-C"]["motivo"] is None
    assert g.actual["FT-B"]["motivo"] == "posible_congelado"


def test_recomendacion_aplicada_no_se_vuelve_a_proponer(par):
    planta, g = par
    _ciclos(planta, g, 3)
    planta.inyectar({"tipo": "disparo_bomba", "bomba": "P1"})
    _ciclos(planta, g, 2)
    t0 = time.time()
    while (g.recomendacion is None or g._reco_en_curso) and time.time() - t0 < 60:
        time.sleep(0.2)
    r = g.recomendacion
    planta.aplicar_comando({**r["comando"], "id": "x"})
    g.recomendacion["estado"] = "aplicada"  # lo que hace la respuesta EJECUTADO del activo
    _ciclos(planta, g, 4)
    t0 = time.time()
    while g._reco_en_curso and time.time() - t0 < 60:
        time.sleep(0.2)
    time.sleep(0.5)
    assert g.recomendacion["estado"] == "aplicada" and g.recomendacion["id"] == r["id"]


def test_aquabot_responde_sobre_el_estado_en_vivo_con_cita(par):
    from aquatwin.aquabot import answer
    planta, g = par
    _ciclos(planta, g, 5)
    planta.inyectar({"tipo": "fuga_ramal_A", "area_cm2": 20})
    _ciclos(planta, g, 15)
    g.activo = {"estado": "online", "t": None, "motivo": None}
    r = answer("¿Qué está pasando ahora en la planta?", foto_vivo=g.foto(), vivo_disponible=True)
    assert r["intencion"] == "vivo" and r["estado"] == "OK" and "/api/vivo/estado" in r["referencias"][0]
    assert "fuga" in r["respuesta"].lower() and "L/s" in r["respuesta"]
    sin = answer("¿Qué está pasando ahora?", vivo_disponible=False)
    assert sin["estado"] == "SIN_DATOS"


def test_epanet_admite_llamadas_concurrentes_desde_varios_hilos():
    """Ciclo, recomendación y API llaman a EPANET a la vez: no debe abortar ni mezclar resultados."""
    import threading
    from aquatwin.live.hydro import Fisica, Hidraulica, Operacion
    from aquatwin.params import load_params
    ref = Hidraulica(load_params()).estado(Operacion(), Fisica(fuga_cm2=7.0))["Q_fuga"]
    errores, res = [], []

    def tarea():
        try:
            h = Hidraulica(load_params())
            for a in (3.0, 7.0, 11.0):
                res.append((a, h.estado(Operacion(), Fisica(fuga_cm2=a))["Q_fuga"]))
        except Exception as e:  # noqa: BLE001
            errores.append(e)
    hs = [threading.Thread(target=tarea) for _ in range(6)]
    for h in hs:
        h.start()
    for h in hs:
        h.join()
    assert not errores and len(res) == 18
    assert all(abs(q - ref) < 1e-9 for a, q in res if a == 7.0)


def test_mensajes_reenviados_tras_un_corte_no_cuentan_como_perdidos(par):
    from aquatwin.live import vqk
    _, g = par
    now = datetime.now(timezone.utc)
    viejo = (now - timedelta(seconds=40)).isoformat(timespec="milliseconds").replace("+00:00", "Z")
    for i in range(1, 6):
        g.ingerir("x/medidas/FT-A", vqk.construir("FT-A", 28.0 + i / 100, "GOOD", "L/s", i, "planta"), now)
    for i in range(6, 11):  # guardados durante el corte y reenviados con su hora original
        g.ingerir("x/medidas/FT-A", vqk.construir("FT-A", 28.0, "GOOD", "L/s", i, "planta", viejo), now)
    g.ingerir("x/medidas/FT-A", vqk.construir("FT-A", 28.1, "GOOD", "L/s", 11, "planta"), now)
    assert g.perdidos == 0
    g.ingerir("x/medidas/FT-A", vqk.construir("FT-A", 28.1, "GOOD", "L/s", 15, "planta"), now)
    assert g.perdidos == 3  # un hueco real sí se cuenta
