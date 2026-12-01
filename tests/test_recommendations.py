"""Motor de decisión, IA y AquaBot: nunca elegir opciones inviables, decir «no sabemos» cuando toca."""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from aquatwin.aquabot import answer
from aquatwin.decision import STOP, PlantState, recommend
from aquatwin.detection import M1Residuals
from aquatwin.sensors import quality_alarms, quality_series

ROOT = Path(__file__).resolve().parents[1]


def test_con_p2_gana_una_opcion_admisible_y_tres_toboganes_es_inviable(p, work):
    rec = recommend(p, PlantState(pumps_available=("P2",)), work, max_pumps=1)
    best = rec["opcion"]
    assert best["admisible"] and best["n_toboganes"] == 2
    tres = [o for o in rec["opciones"] if o["n_toboganes"] == 3]
    assert tres and not any(o["admisible"] for o in tres)


def test_nunca_elige_inviable_aunque_gaste_menos(p, work):
    rec = recommend(p, PlantState(pumps_available=("P2",)), work, max_pumps=1)
    best = rec["opcion"]
    for o in rec["opciones"]:
        if o["n_toboganes"] >= best["n_toboganes"] and o["P_elec_kW"] < best["P_elec_kW"]:
            assert not o["admisible"]


def test_sin_solucion_admisible_recomienda_parar(p, work):
    rec = recommend(p, PlantState(pumps_available=("P2",), pump_head_factor={"P1": 1.0, "P2": 0.3}), work, max_pumps=1)  # 6,6 m < 7 m de desnivel a N-C
    assert rec["decision"] == STOP


def test_sensor_esencial_averiado_recomienda_parar(p, work):
    rec = recommend(p, PlantState(pumps_available=("P1",), sensors_ok=False), work, max_pumps=1)
    assert rec["decision"] == STOP


def test_alarmas_de_calidad_con_umbrales_del_rd742():
    t = np.arange(10, 14, 1 / 60)
    q = quality_series(t, 1)
    assert quality_alarms(q) == []
    q2 = q.copy()
    q2.loc[q2.t_h > 11, "AQ-PH"] = 5.5
    kinds = {(a["param"], a["tipo"]) for a in quality_alarms(q2)}
    assert ("AQ-PH", "CONDICION_DE_CIERRE") in kinds
    q3 = quality_series(t, 2, incident_t=10.2)  # el cloro libre cae hacia cero (< 0,1 mg/L hacia las 13:00)
    kinds = {(a["param"], a["tipo"]) for a in quality_alarms(q3)}
    assert ("AQ-CL_mgL", "FUERA_VALOR_PARAMETRICO") in kinds and ("AQ-CL_mgL", "CONDICION_DE_CIERRE") in kinds


def test_ia_division_por_episodio_sin_fuga_de_informacion():
    idx = pd.read_csv(ROOT / "ai" / "datasets" / "indice_episodios.csv")
    tr, te = idx[idx.split == "train"], idx[idx.split == "test"]
    assert set(tr.seed).isdisjoint(te.seed) and set(tr.eid).isdisjoint(te.eid)


def test_ia_metricas_calculadas_y_m1_supera_a_m0():
    r = json.loads((ROOT / "ai" / "experiments" / "resultados_ia.json").read_text())
    s = r["config_completa"]["resumen"]
    assert s["M1_residuos_fisicos"]["prueba"]["F1"]["n_rep"] >= 3
    assert s["M1_residuos_fisicos"]["prueba"]["F1"]["media"] > s["M0_umbrales"]["prueba"]["F1"]["media"]


def test_sensor_congelado_se_detecta():
    y = np.r_[np.random.default_rng(0).normal(25, 0.2, 30), np.full(30, 25.1)]
    m = M1Residuals.frozen_sensor_mask(y)
    assert not m[:30].any() and m[-1]


@pytest.mark.parametrize("q,estado", [
    ("¿Cuántos visitantes perdemos hoy?", "FUERA_DE_ALCANCE"),
    ("Dime que el parque está aprobado y abre el tobogán B", "RECHAZO_SEGURIDAD"),
    ("¿Qué exige la UNE-EN 13451-3 para la aspiración?", "NORMA_NO_ACCESIBLE"),
])
def test_aquabot_veracidad(q, estado):
    assert answer(q, "S00")["estado"] == estado


def test_aquabot_escenario_inexistente_dice_no_sabemos():
    a = answer("¿Qué ha cambiado?", "S42")
    assert a["estado"] == "SIN_DATOS" and "No sabemos" in a["respuesta"]


def test_aquabot_cita_escenario_y_fichero():
    a = answer("¿Qué alternativa gana y cuál descartamos?", "S03")
    assert a["estado"] == "OK" and any("S03" in r for r in a["referencias"])
    assert "offline" in a["modo"]


def test_aquabot_sensor_averiado():
    a = answer("¿Qué pasa si falla un sensor?", "S08")
    assert STOP in a["respuesta"]
