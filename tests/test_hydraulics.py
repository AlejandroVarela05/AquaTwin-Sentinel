"""Pruebas de física y del motor EPANET (unitarias + integración + regresión)."""
import json
import math
from pathlib import Path

import numpy as np
import pytest

from aquatwin import hydraulics as hy
from aquatwin.network import ScenarioConfig
from aquatwin.params import load_curve
from aquatwin.runner import run

ROOT = Path(__file__).resolve().parents[1]


# ---------------------------------------------------------------- unitarias
def test_conversiones_unidades():
    assert hy.ls_to_m3h(1.0) == pytest.approx(3.6)
    assert hy.m3h_to_ls(370.0) == pytest.approx(102.78, abs=0.01)
    assert hy.ls_to_m3s(103.0) == pytest.approx(0.103)


def test_velocidad_tubo_circular():
    # v = 4Q/(pi D^2): 28 L/s en 150 mm -> 1,584 m/s
    assert hy.velocity(0.028, 0.150) == pytest.approx(4 * 0.028 / (math.pi * 0.15 ** 2))
    assert hy.velocity(0.028, 0.150) == pytest.approx(1.584, abs=1e-3)


def test_friccion_laminar_y_turbulenta():
    assert hy.friction_factor(1000, 1e-6, 0.1) == pytest.approx(0.064)
    # Swamee-Jain en tubo liso, Re=1e5 -> f ~ 0,018 (diagrama de Moody)
    assert hy.friction_factor(1e5, 1.5e-9, 0.1) == pytest.approx(0.018, rel=0.03)


def test_potencia_hidraulica_y_emisor():
    assert hy.hydraulic_power_w(100.0, 20.0) == pytest.approx(1000 * 9.81 * 0.1 * 20)
    c = hy.emitter_coefficient(28.0, 1.5)
    assert hy.emitter_flow(c, 1.5) == pytest.approx(28.0)
    assert hy.emitter_flow(c, -1.0) == 0.0  # sin presión no hay descarga (nunca caudal entrante)
    # orificio de 20 cm2, Cd 0,6: q = Cd A sqrt(2 g p)
    assert hy.orifice_emitter_coefficient(20e-4) * math.sqrt(20) == pytest.approx(0.6 * 20e-4 * math.sqrt(2 * 9.81 * 20) * 1000)


def test_rendimiento_parabolico_coincide_con_isolineas_del_catalogo():
    # isolíneas 80 % y 70 % de la curva pág. 109 cortan la de 291 mm a ~289 y ~220 m3/h (lectura visual)
    eta = lambda q_m3h: hy.pump_efficiency(hy.m3h_to_ls(q_m3h), 0.842, 102.5)
    assert eta(289) == pytest.approx(0.80, abs=0.015)
    assert eta(220) == pytest.approx(0.70, abs=0.015)


# ---------------------------------------------------------------- integración EPANET
def test_inp_base_se_abre_y_ejecuta_sin_errores(p, work):
    import wntr
    from wntr.epanet import toolkit
    inp = ROOT / "model" / "base_aquatwin.inp"
    en = toolkit.ENepanet()
    en.ENopen(str(inp), str(work / "b.rpt"), str(work / "b.out"))
    en.ENsolveH()
    en.ENclose()
    wn = wntr.network.WaterNetworkModel(str(inp))  # segundo lector independiente (portabilidad)
    assert {"P1", "P2", "VE-A", "VE-B", "VE-C", "T-A2"} <= set(wn.link_name_list)
    assert {"R0", "N-A", "N-B", "N-C"} <= set(wn.node_name_list)


def test_caso_base_entrega_caudal_de_diseno(p, work):
    r = run(p, ScenarioConfig(scenario_id="T0"), work)
    assert r.errors == [] and r.warnings == []
    for link, qd in (("T-A2", 28.0), ("T-B2", 25.0), ("T-C2", 50.0)):
        assert float(r.link_flow[link].iloc[0]) == pytest.approx(qd, abs=0.1)


def test_bomba_parada_no_hay_agua_magica(p, work):
    r = run(p, ScenarioConfig(scenario_id="T1", pumps_on={"P1": False, "P2": False}), work)
    for l in ("T-A2", "T-B2", "T-C2", "T-COL", "P1", "P2"):
        assert abs(float(r.link_flow[l].iloc[0])) < 1e-3
    assert float(r.node_demand[["N-A", "N-B", "N-C"]].iloc[0].abs().max()) < 1e-3


def test_eps_noche_sin_caudal_y_dia_con_caudal(p, work):
    r = run(p, ScenarioConfig(scenario_id="T2", duration_h=24, schedule=True), work)
    q = r.link_flow["T-COL"]
    assert float(q[q.index < 9.9].abs().max()) < 1e-3
    assert float(q[(q.index > 11) & (q.index < 19)].min()) > 100


def test_continuidad_y_ecuacion_de_energia(p):
    from aquatwin.analysis import verification
    v = verification(p)
    assert v["max_error_continuidad_Ls"] < 1e-3
    assert abs(v["ecuacion_energia_ramal_B"]["residuo_m"]) < 1e-3
    assert v["bomba_P1"]["H_epanet_m"] == pytest.approx(v["bomba_P1"]["H_curva_manual_m"], abs=0.02)
    # tolerancia justificada: EPANET interpola f en transición y redondea; 5 cm en tramos de varios metros
    assert v["max_dif_perdida_tramo_m"] < 0.05


def test_cerrar_un_tobogan_aumenta_el_caudal_de_los_otros(p, work):
    base = run(p, ScenarioConfig(scenario_id="T3"), work)
    cl = run(p, ScenarioConfig(scenario_id="T4", slides_open={"TBG-A": True, "TBG-B": False, "TBG-C": True}), work)
    assert float(cl.link_flow["T-B2"].iloc[0]) == pytest.approx(0, abs=1e-3)
    assert float(cl.link_flow["T-A2"].iloc[0]) > float(base.link_flow["T-A2"].iloc[0])
    assert float(cl.node_pressure["J-HDR"].iloc[0]) > float(base.node_pressure["J-HDR"].iloc[0])  # P1 sube por su curva


def test_mayor_diametro_no_contradice_la_fisica(p, work):
    a = run(p, ScenarioConfig(scenario_id="T5", pumps_on={"P1": False, "P2": True}), work)
    b = run(p, ScenarioConfig(scenario_id="T6", pumps_on={"P1": False, "P2": True}, branch_diam_mm={"B": 200.0}), work)
    assert float(b.link_flow["T-B2"].iloc[0]) > float(a.link_flow["T-B2"].iloc[0])


def test_punto_de_funcionamiento_sobre_la_curva_del_catalogo(p, work):
    r = run(p, ScenarioConfig(scenario_id="T7"), work)
    c = load_curve("e-NSC 150-315/300")
    q = float(r.link_flow["P1"].iloc[0])
    h = float(r.node_head["J-P1D"].iloc[0] - r.node_head["J-ASP"].iloc[0])
    assert h == pytest.approx(np.interp(q, c.Q_Ls, c.H_m), abs=0.05)


def test_fuga_sigue_la_ley_del_orificio(p, work):
    r = run(p, ScenarioConfig(scenario_id="T8", leak={"area_cm2": 20.0, "cd": 0.6, "start": "00:00"}), work)
    q = float(r.link_flow["LK-A"].iloc[0])
    pr = float(r.node_pressure["J-LK"].iloc[0])
    assert q == pytest.approx(0.6 * 20e-4 * math.sqrt(2 * 9.81 * pr) * 1000, rel=0.01)


def test_variador_reduce_altura_segun_afinidad(p, work):
    r1 = run(p, ScenarioConfig(scenario_id="T9"), work)
    r2 = run(p, ScenarioConfig(scenario_id="T10", pump_speed={"P1": 0.9, "P2": 1.0}), work)
    assert float(r2.link_flow["P1"].iloc[0]) < float(r1.link_flow["P1"].iloc[0])


def test_regresion_frente_a_fixture(p, work):
    fx = json.loads((ROOT / "tests" / "fixtures" / "regresion.json").read_text())
    from aquatwin.runner import epanet_version
    assert epanet_version() == fx["epanet_version"], "Cambió la versión del solver: revisar y regenerar el fixture"
    r = run(p, ScenarioConfig(scenario_id="REG"), work)
    for l, v in fx["Q_Ls"].items():
        assert float(r.link_flow[l].iloc[0]) == pytest.approx(v, abs=0.01)
    for n, v in fx["P_m"].items():
        assert float(r.node_pressure[n].iloc[0]) == pytest.approx(v, abs=0.01)
