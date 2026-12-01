"""Motor prescriptivo: enumera alternativas físicamente verificables con EPANET y las ordena.

Orden lexicográfico (docs/DECISIONES.md, D-12):
  1. Restricciones duras (seguridad y criterios del caso): ventana de caudal de cada tobogán abierto,
     bomba dentro de su curva y de su rango operativo, margen de NPSH, sensores esenciales válidos.
  2. Continuidad de servicio admisible: más toboganes dentro de ventana.
  3. Potencia eléctrica (energía) mínima.
  4. Coste/intervención: preferimos maniobras sin técnico (sin reequilibrar válvulas).
Si ninguna opción cumple (1), la recomendación es «PARADA / REVISIÓN POR PERSONAL COMPETENTE».
El sistema RECOMIENDA; no envía órdenes a equipos reales.
"""
from __future__ import annotations

import itertools
from dataclasses import dataclass, field, replace

import numpy as np

from .balancing import balance
from .evaluation import admissible_now, pump_table
from .network import SLIDE_IDS, ScenarioConfig, default_tcv_settings
from .params import Params
from .runner import run

STOP = "PARADA / REVISIÓN POR PERSONAL COMPETENTE"


@dataclass
class PlantState:
    """Estado conocido de la instalación tras un evento (entrada del motor de decisión)."""
    pumps_available: tuple = ("P1", "P2")
    pump_models: dict = field(default_factory=lambda: {"P1": "P1", "P2": "P2"})
    pump_head_factor: dict = field(default_factory=lambda: {"P1": 1.0, "P2": 1.0})
    isolated_branches: tuple = ()  # ("A",) si el ramal A está aislado por fuga
    leak: dict | None = None
    roughness_mm: float | None = None
    vfd_on: tuple = ()  # bombas con variador (alternativa D)
    branch_diam_mm: dict = field(default_factory=dict)
    sensors_ok: bool = True  # False si falla un sensor esencial (caudal de ramal o presión de colector)
    allow_rebalance: bool = True
    speeds: tuple = (1.0,)


def _npsh_ok(p: Params, sheet: str, q: float, p_suction_m: float) -> tuple[bool, float]:
    raw = p.raw["bombas"][sheet]
    curve = raw.get("NPSHr_curva", p.raw["bombas"]["P1"]["NPSHr_curva"])["valor"]
    qs, hs = np.array(curve, float).T
    npshr = float(np.interp(q, qs, hs))
    npsha = p.v("bombas.presion_atmosferica") + p_suction_m - p.v("bombas.presion_vapor")
    margin = npsha - (npshr + p.v("bombas.margen_NPSH"))
    return margin >= 0, round(margin, 2)


def evaluate_option(p: Params, state: PlantState, pumps: tuple, slides: tuple, rebalance: bool,
                    speed: float = 1.0, workdir=None) -> dict:
    """Ejecuta EPANET para una opción y comprueba las restricciones duras."""
    slides_open = {s: (s in slides) for s in SLIDE_IDS}
    cfg = ScenarioConfig(scenario_id="DEC", pumps_on={r: (r in pumps) for r in ("P1", "P2")},
                         pump_models=dict(state.pump_models), pump_head_factor=dict(state.pump_head_factor),
                         slides_open=slides_open, roughness_mm=state.roughness_mm,
                         branch_diam_mm=dict(state.branch_diam_mm),
                         pump_speed={r: (speed if r in state.vfd_on else 1.0) for r in ("P1", "P2")})
    if state.leak and "A" not in state.isolated_branches:
        cfg.leak = dict(state.leak, start="00:00")
    tcv = dict(default_tcv_settings())
    if rebalance and slides:
        tcv = balance(p, replace(cfg, scenario_id="DECBAL"), iters=30, workdir=workdir)["tcv_K"]
    cfg.tcv_settings = tcv
    if state.isolated_branches:
        cfg.branch_isolate_at = {b: "00:00" for b in state.isolated_branches}
    r = run(p, cfg, workdir)
    adm = admissible_now(p, r)
    pt = pump_table(p, r)
    reasons = []
    m = p.v("decision.margen_seguridad_rel")
    margins = {}
    for s in SLIDE_IDS:
        a = adm[s]
        if s not in slides:
            continue
        lo, hi = a["Q_min"] * (1 + m), a["Q_max"] * (1 - m)
        margins[s] = round(min(a["Q_Ls"] - a["Q_min"], a["Q_max"] - a["Q_Ls"]), 2)
        if not a["cumple_criterios_del_caso"]:
            side = "por debajo de" if a["Q_Ls"] < a["Q_min"] else "por encima de"
            reasons.append(f"{s}: {a['Q_Ls']:.1f} L/s {side} su ventana [{a['Q_min']}, {a['Q_max']}] L/s")
        elif not (lo <= a["Q_Ls"] <= hi):
            reasons.append(f"{s}: {a['Q_Ls']:.1f} L/s dentro de la ventana pero sin el margen del {m:.0%} [{lo:.1f}, {hi:.1f}] L/s")
    lo, hi = p.v("bombas.rango_operativo_rel_bep")
    for row in pt[pt.en_marcha].itertuples():
        sheet = cfg.pump_models[row.bomba]
        qmax_curve = max(r.net["pumps"][row.bomba]["curve_q"]) * row.velocidad_rel
        if row.Q_Ls > qmax_curve + 1e-6:
            reasons.append(f"{row.bomba}: {row.Q_Ls:.1f} L/s supera el último punto de su curva ({qmax_curve:.1f} L/s)")
        if not (lo <= row.Q_rel_bep <= hi):
            reasons.append(f"{row.bomba}: Q/Qbep = {row.Q_rel_bep:.2f} fuera del rango operativo [{lo}, {hi}]")
        ok, m = _npsh_ok(p, sheet, row.Q_Ls, float(r.node_pressure["J-ASP"].iloc[0]))
        if not ok:
            reasons.append(f"{row.bomba}: margen de NPSH insuficiente ({m} m)")
    if not state.sensors_ok:
        reasons.append("Sensor esencial no fiable: sin medida de caudal/presión válida no se puede comprobar la ventana")
    p_el = float(pt.P_elec_kW.sum())
    return {"bombas": list(pumps), "toboganes_abiertos": list(slides), "reequilibrado": rebalance,
            "velocidad_rel": speed if state.vfd_on else 1.0,
            "admisible": not reasons and bool(slides), "motivos_rechazo": reasons,
            "caudales_Ls": {s: adm[s]["Q_Ls"] for s in SLIDE_IDS}, "P_elec_kW": round(p_el, 2),
            "margen_min_Ls": margins, "bombas_QH": {row.bomba: [round(row.Q_Ls, 2), round(row.H_m, 2)] for row in pt[pt.en_marcha].itertuples()},
            "tcv_K": tcv, "n_toboganes": len(slides),
            "fuga_Ls": round(float(r.node_demand["J-LK"].iloc[0]), 2) if "J-LK" in r.node_demand else 0.0}


def recommend(p: Params, state: PlantState, workdir=None, max_pumps: int = 2) -> dict:
    """Enumera bombas × combinaciones de toboganes × (reequilibrado sí/no) × velocidades."""
    avail_slides = [s for s in SLIDE_IDS if {"TBG-A": "A", "TBG-B": "B", "TBG-C": "C"}[s] not in state.isolated_branches]
    pump_sets = [c for k in range(1, max_pumps + 1) for c in itertools.combinations(state.pumps_available, k)]
    slide_sets = [c for k in range(len(avail_slides), 0, -1) for c in itertools.combinations(avail_slides, k)]
    options = []
    for pumps in pump_sets:
        for slides in slide_sets:
            for reb in ((False, True) if state.allow_rebalance else (False,)):
                for sp in (state.speeds if state.vfd_on else (1.0,)):
                    options.append(evaluate_option(p, state, pumps, slides, reb, sp, workdir))
    # orden lexicográfico: admisible > nº toboganes > potencia > sin intervención
    options.sort(key=lambda o: (not o["admisible"], -o["n_toboganes"] if o["admisible"] else 0,
                                o["P_elec_kW"], o["reequilibrado"]))
    best = options[0] if options and options[0]["admisible"] else None
    if best is None:
        rec = {"decision": STOP, "motivo": "Ninguna combinación cumple simultáneamente las restricciones duras del caso."}
    else:
        rec = {"decision": "OPERAR CON CONDICIONES", "opcion": best}
    rec["n_opciones_evaluadas"] = len(options)
    rec["opciones"] = options
    rec["aviso"] = ("Recomendación de un prototipo académico basada en criterios del caso. No sustituye la "
                    "comprobación in situ, el control de rutina del agua (RD 742/2013, anexo III) ni la decisión "
                    "de personal competente. El sistema no actúa sobre equipos reales.")
    return rec


def naive_policy(p: Params, state: PlantState, workdir=None) -> dict:
    """Política ingenua de referencia: arrancar la reserva disponible y mantener todo abierto."""
    avail = [s for s in SLIDE_IDS if {"TBG-A": "A", "TBG-B": "B", "TBG-C": "C"}[s] not in state.isolated_branches]
    return evaluate_option(p, state, (state.pumps_available[0],), tuple(avail), False, 1.0, workdir)
