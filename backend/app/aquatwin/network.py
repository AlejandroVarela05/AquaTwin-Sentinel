"""Topología de la zona de tres toboganes y escritura del fichero EPANET 2.2 (.inp).

Decisiones de modelado (detalladas en docs/DECISIONES.md, D-03 a D-06):
* R0 (vaso de llegada) es un embalse de carga constante: EPANET modela redes a presión y no puede
  devolver el agua que sale por la tobera al vaso a través del canal abierto del tobogán. El balance
  volumétrico del vaso se resuelve fuera de EPANET (aquatwin.balance) con los caudales calculados.
* Cada tobogán es un EMISOR en su nudo de tobera: q = C·p^0,5 (descarga a la atmósfera). Así una
  bomba incapaz entrega menos caudal, en lugar de «servir» una demanda fija con presión negativa.
* Cada ramal lleva una válvula de equilibrado (TCV) cuyo coeficiente fija la puesta en marcha.
* La fuga del ramal A se conecta por un tramo LK-A cerrado que un control abre a la hora del evento.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import numpy as np

from .hydraulics import emitter_coefficient, pump_efficiency
from .params import Params, load_curve

SLIDE_IDS = ("TBG-A", "TBG-B", "TBG-C")
BRANCH = {"TBG-A": "A", "TBG-B": "B", "TBG-C": "C"}


@dataclass
class ScenarioConfig:
    """Configuración completa de un cálculo. Todo escenario parte de una instancia nueva (sin estado
    heredado): así un fallo nunca queda «puesto» para el escenario siguiente."""

    scenario_id: str = "S00"
    duration_h: float = 0.0  # 0 = cálculo instantáneo (foto fija)
    start_clock: str = "13:00"  # hora del instante simulado si duration_h == 0
    pumps_on: dict = field(default_factory=lambda: {"P1": True, "P2": False})
    pump_models: dict = field(default_factory=lambda: {"P1": "P1", "P2": "P2"})  # rol -> ficha de bomba
    pump_speed: dict = field(default_factory=lambda: {"P1": 1.0, "P2": 1.0})
    pump_head_factor: dict = field(default_factory=lambda: {"P1": 1.0, "P2": 1.0})
    pump_eta_factor: dict = field(default_factory=lambda: {"P1": 1.0, "P2": 1.0})
    pump_fail_at: dict = field(default_factory=dict)  # {"P1": "14:00"}
    pump_start_at: dict = field(default_factory=dict)  # {"P2": "14:15"}
    slides_open: dict = field(default_factory=lambda: {s: True for s in SLIDE_IDS})
    slide_close_at: dict = field(default_factory=dict)  # {"TBG-B": "14:15"}
    branch_isolate_at: dict = field(default_factory=dict)  # {"A": "13:20"} cierra VS-x
    leak: dict | None = None  # {"area_cm2": 20.0, "cd": 0.6, "start": "13:00"}
    prefilter_k_factor: float = 1.0
    roughness_mm: float | None = None
    tcv_settings: dict | None = None  # {"VE-A": K, ...}; None -> valores de equilibrado del caso base
    tcv_change_at: tuple | None = None  # ("14:15", {"VE-A": K, ...}) reequilibrado por técnico a una hora
    branch_diam_mm: dict = field(default_factory=dict)  # mejora C: {"B": 200}
    demand_model: str = "EMITTER"  # EMITTER (dependiente de presión) | FIXED (demanda fija, DDA)
    nozzle_pressure_m: float | None = None
    r0_offset_m: float = 0.0  # variación del nivel del vaso respecto al datum (S06); no mueve las toberas
    schedule: bool = False  # EPS de jornada: arranque y parada a las horas de operación
    notes: str = ""


def _clock_to_h(c: str) -> float:
    h, m = c.split(":")
    return int(h) + int(m) / 60.0


def build_network(p: Params, cfg: ScenarioConfig) -> dict[str, Any]:
    """Devuelve nudos, tramos, bombas, válvulas y emisores con IDs estables (los mismos del P&ID y 3D)."""
    z_room = p.v("cotas.sala_bombas")
    z_hdr = p.v("cotas.colector_impulsion")
    z_ground = p.v("cotas.suelo_parque")
    dz_noz = p.v("cotas.boquilla_sobre_salida")
    r0 = p.v("vaso_R0.cota_lamina")
    eps = cfg.roughness_mm if cfg.roughness_mm is not None else p.v("tuberias.rugosidad_nueva")
    K = {k: p.v(f"tuberias.{k}") for k in ("K_codo_radio_medio", "K_compuerta_abierta", "K_retencion_clapeta",
                                            "K_entrada_recta", "K_te_desvio", "K_prefiltro_limpio")}
    nodes: dict[str, dict] = {}
    links: dict[str, dict] = {}

    def node(nid, z, xy, desc, kind="JUNCTION"):
        nodes[nid] = {"id": nid, "z": z, "xy": xy, "desc": desc, "kind": kind}

    def pipe(lid, a, b, L, D, k=0.0, desc="", status="OPEN"):
        links[lid] = {"id": lid, "type": "PIPE", "a": a, "b": b, "L": float(L), "D": float(D), "eps": eps,
                      "K": round(k, 3), "status": status, "desc": desc}

    node("R0", r0 + cfg.r0_offset_m, list(p.v("vaso_R0.coords")), "Vaso de llegada común (carga constante)", kind="RESERVOIR")
    node("J-PF", z_room, [0.0, 6.0], "Entrada del prefiltro (cesta) de aspiración")
    node("J-ASP", z_room, [0.0, 4.0], "Colector de aspiración (sensor PT-ASP)")
    node("J-P1D", z_room, [-3.0, 1.0], "Impulsión de P1")
    node("J-P2D", z_room, [3.0, 1.0], "Impulsión de P2")
    node("J-HDR", z_hdr, [0.0, -1.0], "Colector de impulsión C1 (sensor PT-HDR)")
    node("J-MAN", z_hdr, [0.0, -4.0], "Distribuidor a ramales (sensor PT-MAN)")
    d_asp = p.v("tuberias.D_aspiracion")
    pipe("T-ASP", "R0", "J-PF", 12.0, d_asp, K["K_entrada_recta"] + 2 * K["K_codo_radio_medio"], "Aspiración desde el vaso")
    pipe("PF-01", "J-PF", "J-ASP", 1.0, d_asp, K["K_prefiltro_limpio"] * cfg.prefilter_k_factor, "Prefiltro de cesta")
    d_imp = p.v("tuberias.D_impulsion_bomba")
    k_cv = K["K_retencion_clapeta"] + K["K_compuerta_abierta"] + K["K_codo_radio_medio"]
    pipe("CV-P1", "J-P1D", "J-HDR", 4.0, d_imp, k_cv, "Retención + compuerta de P1", status="CV")
    pipe("CV-P2", "J-P2D", "J-HDR", 4.0, d_imp, k_cv, "Retención + compuerta de P2", status="CV")
    # By-pass de caudal mínimo (BP-01): del colector al vaso. Mantiene conectada la red cuando todas las
    # retenciones están cerradas (si no, EPANET asigna a esa bolsa una carga arbitraria y P2 «no arranca»).
    pipe("BP-01", "J-HDR", "R0", 15.0, p.v("tuberias.D_bypass_minimo"), p.v("tuberias.K_globo_abierta") + 1.0,
         "By-pass de caudal mínimo al vaso (válvula de globo)")
    pipe("T-COL", "J-HDR", "J-MAN", 4.0, p.v("tuberias.D_colector"), K["K_codo_radio_medio"], "Colector (caudalímetro FT-TOT)")

    emitters: dict[str, float] = {}
    p_noz = cfg.nozzle_pressure_m if cfg.nozzle_pressure_m is not None else p.v("boquillas.presion_residual_diseno")
    branches = {}
    for s in SLIDE_IDS:
        b = BRANCH[s]
        tx, ty = p.raw["toboganes"][s]["torre"]
        h = p.v(f"toboganes.{s}.altura_salida")
        d = cfg.branch_diam_mm.get(b, p.v(f"tuberias.D_ramal_{b}"))
        start = [{"A": 1.5, "B": 0.0, "C": -1.5}[b], -5.0]
        trench = abs(tx - start[0]) + abs(ty - start[1]) + 2.0
        node(f"J-{b}1s", z_hdr, start, f"Salida del distribuidor al ramal {b}")
        pipe(f"VS-{b}", "J-MAN", f"J-{b}1s", 0.5, d, K["K_te_desvio"] + K["K_compuerta_abierta"], f"Válvula de seccionamiento VS-{b} (aislamiento del ramal)")
        if b == "A":  # punto de fuga a mitad de zanja
            mid = [(start[0] + tx) / 2, (start[1] + ty) / 2]
            node("J-AL", z_ground - 0.5, mid, "Mitad de zanja del ramal A (punto de fuga S04)")
            pipe("T-A1a", "J-A1s", "J-AL", trench / 2, d, 1.5 * K["K_codo_radio_medio"], "Zanja ramal A (1/2)")
            pipe("T-A1b", "J-AL", "J-A0", trench / 2, d, 1.5 * K["K_codo_radio_medio"], "Zanja ramal A (2/2)")
            node("J-LK", z_ground - 0.5, [mid[0] + 1.5, mid[1]], "Orificio de fuga (emisor) del ramal A")
            pipe("LK-A", "J-AL", "J-LK", 0.1, d, 0.0, "Conexión de la fuga (cerrada salvo S04/S05)", status="CLOSED")
        else:
            pipe(f"T-{b}1", f"J-{b}1s", f"J-{b}0", trench, d, 3 * K["K_codo_radio_medio"], f"Zanja ramal {b}")
        node(f"J-{b}0", z_ground - 0.5, [tx, ty - 3.0], f"Pie de torre {s}, aguas arriba de VE-{b}")
        node(f"J-{b}1", z_ground - 0.5, [tx, ty - 2.0], f"Pie de torre {s}, aguas abajo de VE-{b} (sensor PT-{b})")
        z_noz = r0 + h + dz_noz
        node(f"N-{b}", z_noz, [tx, ty], f"Tobera de alimentación de {s} (emisor)")
        links[f"VE-{b}"] = {"id": f"VE-{b}", "type": "TCV", "a": f"J-{b}0", "b": f"J-{b}1", "D": float(d),
                            "setting": 0.0, "K": 0.0, "desc": f"Válvula de equilibrado del ramal {b}"}
        riser = (z_noz - (z_ground - 0.5)) + 4.0
        # Retención en el montante (VR-x): sin ella, EPANET 2.2 deja que un emisor con presión negativa
        # «aspire» hacia la red y aparece un flujo imposible entre toberas con la bomba parada (lo vimos en
        # la primera prueba: entraban 51 L/s por las toberas A y B y salían por C). EPANET no permite
        # maniobrar un tramo CV con controles (error 207), por eso la válvula de aislamiento VA-x es otro tramo.
        node(f"J-{b}2", z_noz - 0.5, [tx + 0.6, ty], f"Cabeza del montante de {s}")
        pipe(f"T-{b}2", f"J-{b}1", f"J-{b}2", riser, d,
             2 * K["K_codo_radio_medio"] + K["K_retencion_clapeta"],
             f"Montante de {s} (caudalímetro FT-{b}, retención VR-{b})", status="CV")
        pipe(f"VA-{b}", f"J-{b}2", f"N-{b}", 1.0, d, K["K_compuerta_abierta"], f"Válvula de aislamiento VA-{b} (cierre del tobogán)")
        qd = p.v(f"toboganes.{s}.Q_diseno")
        emitters[f"N-{b}"] = emitter_coefficient(qd, p_noz, p.v("boquillas.exponente_emisor"))
        branches[s] = {"branch": b, "nozzle": f"N-{b}", "riser": f"T-{b}2", "valve": f"VA-{b}", "tcv": f"VE-{b}", "Qd": qd,
                       "z_nozzle": z_noz, "D_mm": d, "trench_m": trench, "riser_m": riser}
    if cfg.leak:
        area = cfg.leak.get("area_cm2", 20.0) / 1e4
        from .hydraulics import orifice_emitter_coefficient
        emitters["J-LK"] = orifice_emitter_coefficient(area, cfg.leak.get("cd", 0.6))

    pumps = {}
    for role, node_d in (("P1", "J-P1D"), ("P2", "J-P2D")):
        sheet_key = cfg.pump_models.get(role, role)
        sheet = p.raw["bombas"][sheet_key]
        curve = load_curve(sheet["curva_csv_modelo"])
        q, hh = curve["Q_Ls"].to_numpy(float), curve["H_m"].to_numpy(float)
        # EPANET exige alturas estrictamente decrecientes: eliminamos puntos de meseta repetidos
        # (error máximo introducido < 0,1 m, documentado en model/README.md)
        keep = [0] + [i for i in range(1, len(hh)) if hh[i] < hh[[j for j in range(i)]].min()]
        q, hh = q[keep], hh[keep] * cfg.pump_head_factor.get(role, 1.0)
        eta_max = sheet["eta_max"]["valor"] / 100.0 * cfg.pump_eta_factor.get(role, 1.0)
        eta_m = sheet["eta_motor"]["valor"] / 100.0
        q_eff = np.linspace(q.max() * 0.08, q.max(), 9)
        eff = [round(100 * max(0.05, pump_efficiency(x, eta_max, sheet["Q_bep"]["valor"])) * eta_m, 2) for x in q_eff]
        pumps[role] = {"id": role, "a": "J-ASP", "b": node_d, "curve_q": q.tolist(), "curve_h": hh.tolist(),
                       "speed": cfg.pump_speed.get(role, 1.0), "on": cfg.pumps_on.get(role, False),
                       "eff_q": q_eff.round(2).tolist(), "eff": eff, "model": sheet["modelo"], "sheet": sheet_key,
                       "eta_max": eta_max, "eta_motor": eta_m, "Q_bep": sheet["Q_bep"]["valor"]}
    return {"nodes": nodes, "links": links, "pumps": pumps, "emitters": emitters, "branches": branches,
            "eps": eps, "p_noz": p_noz}


def _on(pu: dict) -> str:
    """Consigna de arranque: OPEN (velocidad nominal) o la velocidad relativa si hay variador."""
    return "OPEN" if abs(pu["speed"] - 1) < 1e-9 else f"{pu['speed']:.3f}"


def default_tcv_settings() -> dict[str, float]:
    """Coeficientes de equilibrado del caso base, calculados por aquatwin.balancing y guardados en
    model/equilibrado.yaml. Si aún no existen, válvulas totalmente abiertas (K = 0)."""
    from . import MODEL_DIR
    import yaml
    f = MODEL_DIR / "equilibrado.yaml"
    if f.exists():
        return yaml.safe_load(f.read_text())["tcv_K"]
    return {"VE-A": 0.0, "VE-B": 0.0, "VE-C": 0.0}


def write_inp(p: Params, cfg: ScenarioConfig, path, title_extra: str = "") -> dict:
    """Escribe un .inp EPANET 2.2 portable y devuelve la red construida (para trazabilidad)."""
    net = build_network(p, cfg)
    tcv = cfg.tcv_settings if cfg.tcv_settings is not None else default_tcv_settings()
    L = []
    w = L.append
    w("[TITLE]")
    w(f"AquaTwin Sentinel - zona de tres toboganes (parque FICTICIO) - escenario {cfg.scenario_id}")
    w("Modelo academico. Datos A/B/C trazados en model/parametros.yaml. No es un proyecto visado.")
    if title_extra:
        w(title_extra)
    w("")
    w("[JUNCTIONS]\n;ID              Elev(m)    Demand(L/s)  Pattern")
    fixed = cfg.demand_model == "FIXED"
    for n in net["nodes"].values():
        if n["kind"] == "JUNCTION":
            dem = 0.0
            if fixed and n["id"].startswith("N-"):
                s = next(k for k, b in net["branches"].items() if b["nozzle"] == n["id"])
                dem = net["branches"][s]["Qd"] if cfg.slides_open.get(s, True) else 0.0
            w(f" {n['id']:<16} {n['z']:<10.3f} {dem:<12.3f}  ;{n['desc']}")
    w("\n[RESERVOIRS]\n;ID   Head(m)  Pattern")
    w(f" R0   {net['nodes']['R0']['z']:.3f}      ;Vaso de llegada (carga constante)")
    w("\n[PIPES]\n;ID         Node1      Node2      Length(m)  Diam(mm)  Rough(mm)  MinorLoss  Status")
    for l in net["links"].values():
        if l["type"] == "PIPE":
            status = l["status"]
            s_of = {b["valve"]: s for s, b in net["branches"].items()}
            if l["id"] in s_of and not cfg.slides_open.get(s_of[l["id"]], True):
                status = "CLOSED"
            # Un evento «a las 00:00» significa estado inicial: en un cálculo instantáneo que arranca a las
            # 13:00 un control AT CLOCKTIME 00:00 nunca se dispararía (error que detectamos en las pruebas).
            if l["id"] == "LK-A" and cfg.leak and cfg.leak.get("start", "00:00") in ("00:00", "0:00", None):
                status = "OPEN"
            if l["id"].startswith("VS-") and cfg.branch_isolate_at.get(l["id"][-1]) in ("00:00", "0:00"):
                status = "CLOSED"
            w(f" {l['id']:<11} {l['a']:<10} {l['b']:<10} {l['L']:<10.2f} {l['D']:<9.1f} {l['eps']:<10.4f} {l['K']:<10.3f} {status:<6} ;{l['desc']}")
    w("\n[PUMPS]\n;ID   Node1   Node2   Parameters")
    for pu in net["pumps"].values():
        w(f" {pu['id']:<4} {pu['a']:<7} {pu['b']:<7} HEAD C-{pu['id']}  SPEED {pu['speed']:.3f}  ;{pu['model']} ({pu['sheet']})")
    w("\n[VALVES]\n;ID    Node1  Node2  Diam(mm)  Type  Setting  MinorLoss")
    for l in net["links"].values():
        if l["type"] == "TCV":
            w(f" {l['id']:<6} {l['a']:<6} {l['b']:<6} {l['D']:<9.1f} TCV   {tcv.get(l['id'], 0.0):<8.3f} 0  ;{l['desc']}")
    w("\n[EMITTERS]\n;Junction  Coefficient((L/s)/m^0.5)")
    if not fixed:
        for nid, c in net["emitters"].items():
            if nid == "J-LK" or not cfg.demand_model == "FIXED":
                w(f" {nid:<9} {c:.4f}")
    elif "J-LK" in net["emitters"]:
        w(f" J-LK      {net['emitters']['J-LK']:.4f}")
    w("\n[STATUS]\n;ID  Status")
    for pu in net["pumps"].values():
        initially_on = pu["on"] and not cfg.schedule and pu["id"] not in cfg.pump_start_at
        # Ojo: «OPEN» fija la velocidad relativa a 1; con variador escribimos la velocidad como consigna.
        w(f" {pu['id']}  {_on(pu) if initially_on else 'CLOSED'}")
    w("\n[CURVES]\n;ID     X(L/s)   Y")
    for pu in net["pumps"].values():
        w(f";PUMP: curva Q-H {pu['model']} (Lowara e-NSC, catalogo pag. 43, factor altura {cfg.pump_head_factor.get(pu['id'], 1.0)})")
        for q, h in zip(pu["curve_q"], pu["curve_h"]):
            w(f" C-{pu['id']}  {q:<8.2f} {h:.3f}")
    for pu in net["pumps"].values():
        w(f";EFFICIENCY: rendimiento bomba x motor IE3 (modelo parabolico derivado, clase B)")
        for q, e in zip(pu["eff_q"], pu["eff"]):
            w(f" E-{pu['id']}  {q:<8.2f} {e:.2f}")
    w("\n[CONTROLS]")
    t_on, t_off = p.v("operacion.hora_arranque"), p.v("operacion.hora_cierre")
    if cfg.schedule:
        for pu in net["pumps"].values():
            if pu["on"] and pu["id"] not in cfg.pump_start_at:
                w(f" LINK {pu['id']} {_on(pu)} AT CLOCKTIME {t_on}")
            w(f" LINK {pu['id']} CLOSED AT CLOCKTIME {t_off}")
    for role, t in cfg.pump_fail_at.items():
        w(f" LINK {role} CLOSED AT CLOCKTIME {t}   ;fallo inyectado")
    for role, t in cfg.pump_start_at.items():
        w(f" LINK {role} {_on(net['pumps'][role])} AT CLOCKTIME {t}   ;arranque manual de respaldo")
    for s, t in cfg.slide_close_at.items():
        w(f" LINK {net['branches'][s]['valve']} CLOSED AT CLOCKTIME {t}   ;cierre operativo de {s}")
    for b, t in cfg.branch_isolate_at.items():
        if t not in ("00:00", "0:00"):
            w(f" LINK VS-{b} CLOSED AT CLOCKTIME {t}   ;aislamiento del ramal {b}")
    if cfg.leak and cfg.leak.get("start", "00:00") not in ("00:00", "0:00", None):
        w(f" LINK LK-A OPEN AT CLOCKTIME {cfg.leak.get('start', '00:00')}   ;aparece la fuga")
    if cfg.tcv_change_at:
        t_c, ks = cfg.tcv_change_at
        for vid, kv in ks.items():
            w(f" LINK {vid} {kv:.3f} AT CLOCKTIME {t_c}   ;reequilibrado de {vid}")
    w("\n[ENERGY]")
    w(f" Global Price {p.v('economia.precio_electricidad'):.4f}")
    for pu in net["pumps"].values():
        w(f" Pump {pu['id']} Efficiency E-{pu['id']}")
    w("\n[TIMES]")
    dur = cfg.duration_h
    w(f" Duration {int(dur)}:{int(round((dur % 1) * 60)):02d}")
    w(f" Hydraulic Timestep {p.v('operacion.paso_hidraulico')}")
    w(f" Report Timestep {p.v('operacion.paso_hidraulico')}")
    w(" Pattern Timestep 1:00")
    w(f" Start ClockTime {'0:00' if dur > 0 else cfg.start_clock}")
    w(" Statistic NONE")
    w("\n[REPORT]\n Status Full\n Summary No\n Energy Yes\n Nodes All\n Links All")
    w("\n[OPTIONS]")
    w(" Units LPS\n Headloss D-W\n Specific Gravity 1.0\n Viscosity 1.0\n Trials 200\n Accuracy 0.00001")
    w(" Unbalanced Continue 10\n Emitter Exponent 0.5")
    if fixed:
        w(" Demand Model DDA")
    else:
        w(" Demand Model DDA   ;las salidas son emisores (dependientes de presion por construccion)")
    w("\n[COORDINATES]\n;Node  X(m)  Y(m)")
    for n in net["nodes"].values():
        w(f" {n['id']:<8} {n['xy'][0]:.2f} {n['xy'][1]:.2f}")
    w("\n[END]")
    from pathlib import Path
    Path(path).write_text("\n".join(L) + "\n")
    net["tcv"] = tcv
    return net
