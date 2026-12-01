"""Escenarios: resultados persistidos, trazabilidad, reinicio y reproducibilidad."""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from aquatwin.network import ScenarioConfig
from aquatwin.runner import run
from aquatwin.sensors import CONFIG_COMPLETA, generate

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results"
SCEN = ["S00", "S01", "S02", "S03", "S04", "S05", "S06", "S07", "S08", "S09"]


@pytest.mark.parametrize("sid", SCEN)
def test_cada_escenario_tiene_ficha_kpis_y_explicacion(sid):
    d = RES / sid
    k = json.loads((d / "kpis.json").read_text())
    f = json.loads((d / "ficha.json").read_text())
    assert f["motor"].startswith("EPANET 2.2") and f["hash_parametros"] and f["fecha_ejecucion"]
    assert (d / "explicacion.md").read_text().strip()
    txt = json.dumps(k).lower()
    assert "parque_aprobado" not in txt and '"apto"' not in txt


@pytest.mark.parametrize("sid", ["S00", "S02", "S03", "S04", "S05", "S06", "S07", "S08"])
def test_escenarios_eps_guardan_inp_rpt_y_serie(sid):
    d = RES / sid
    assert (d / f"{sid}.inp").exists() and (d / f"{sid}.rpt").exists()
    ts = pd.read_csv(d / "timeseries.csv")
    assert len(ts) == 289 and {"Q_TBG-A", "Q_TBG-B", "Q_TBG-C", "P_HDR_m"} <= set(ts.columns)


def test_manifiesto_coincide_con_kpis():
    m = json.loads((RES / "manifest.json").read_text())
    for sid in ("S00", "S03", "S04"):
        k = json.loads((RES / sid / "kpis.json").read_text())
        assert m["escenarios"][sid]["kpis_clave"]["disponibilidad_servicio"] == k["disponibilidad_servicio"]
        assert m["escenarios"][sid]["kpis_clave"]["energia_kWh"] == k["energia_kWh"]


def test_un_fallo_no_queda_puesto_para_el_siguiente(p, work):
    run(p, ScenarioConfig(scenario_id="F1", pumps_on={"P1": False, "P2": True}, leak={"area_cm2": 20, "start": "00:00"}), work)
    r = run(p, ScenarioConfig(scenario_id="F2"), work)  # configuración nueva = caso base
    assert float(r.link_flow["T-B2"].iloc[0]) == pytest.approx(25.0, abs=0.1)
    assert float(r.link_flow["LK-A"].iloc[0]) == pytest.approx(0.0, abs=1e-6)


def test_reproducibilidad_misma_configuracion_mismo_resultado(p, work):
    a = run(p, ScenarioConfig(scenario_id="R1"), work).link_flow.iloc[0]
    b = run(p, ScenarioConfig(scenario_id="R2"), work).link_flow.iloc[0]
    assert np.allclose(a.to_numpy(), b.to_numpy())


def test_sensores_misma_semilla_mismas_lecturas():
    t = np.arange(10.5, 12, 1 / 60)
    truth = pd.DataFrame({"t_h": t, **{v: np.full(len(t), 10.0) for v in ("Q_TOT", "Q_TBG-A", "Q_TBG-B", "Q_TBG-C", "P_ASP_m", "P_HDR_m", "P_A1_m", "P_B1_m", "P_C1_m", "Pel_P1_kW", "Pel_P2_kW")}})
    a, la = generate(truth, 42, CONFIG_COMPLETA)
    b, _ = generate(truth, 42, CONFIG_COMPLETA)
    c, _ = generate(truth, 43, CONFIG_COMPLETA)
    assert a.equals(b) and not a.equals(c)
    assert set(la["FT-A"]) == {"SINTETICO_CON_RUIDO"}


def test_s03_respaldo_mejora_la_disponibilidad_frente_a_s02():
    s02 = json.loads((RES / "S02" / "kpis.json").read_text())
    s03 = json.loads((RES / "S03" / "kpis.json").read_text())
    assert s03["disponibilidad_servicio"] > s02["disponibilidad_servicio"]
    assert s03["horas_tobogan_fuera_ventana"] <= s03["politica_ingenua"]["horas_tobogan_fuera_ventana"]


def test_s06_recirculacion_no_es_consumo():
    b = json.loads((RES / "S06" / "kpis.json").read_text())["balance_normal"]
    assert b["perdidas_netas_m3"] < 0.05 * b["volumen_recirculado_m3"]
