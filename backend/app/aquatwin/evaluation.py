"""Evaluación de restricciones del caso y KPIs a partir de un RunResult de EPANET.

Importante: el estado que devolvemos es ``cumple_criterios_del_caso`` (ventana de caudal de cada
tobogán, documentada o hipotética según model/parametros.yaml). Nunca ``apto`` ni ``parque_aprobado``:
la apertura real de una atracción depende de inspecciones, calidad del agua y personal competente.
"""
from __future__ import annotations

import re

import numpy as np
import pandas as pd

from .hydraulics import electric_power_kw, pump_efficiency
from .network import SLIDE_IDS
from .params import Params
from .runner import RunResult


def _clock(c: str) -> float:
    h, m = c.split(":")
    return int(h) + int(m) / 60


def pump_table(p: Params, r: RunResult) -> pd.DataFrame:
    """Punto de funcionamiento de cada bomba en cada instante: Q [L/s], H [m], eta, P_elec [kW]."""
    rows = []
    vfd_eff = p.v("bombas.eficiencia_variador") / 100.0
    for role, pu in r.net["pumps"].items():
        q = r.link_flow[role].clip(lower=0)
        h = r.node_head[pu["b"]] - r.node_head[pu["a"]]
        speed = pu["speed"]
        for t in r.link_flow.index:
            qt, ht = float(q[t]), float(h[t])
            on = qt > 1e-3
            eta = pump_efficiency(qt, pu["eta_max"], pu["Q_bep"], speed) if on else 0.0
            pel = electric_power_kw(qt, ht, eta, pu["eta_motor"], vfd_eff if abs(speed - 1) > 1e-6 else 1.0) if on else 0.0
            rows.append({"t_h": t, "bomba": role, "Q_Ls": qt, "H_m": ht if on else 0.0, "eta_bomba": eta,
                         "P_elec_kW": pel, "en_marcha": on, "velocidad_rel": speed,
                         "Q_rel_bep": qt / (pu["Q_bep"] * speed) if on else 0.0})
    return pd.DataFrame(rows)


def slide_table(p: Params, r: RunResult) -> pd.DataFrame:
    rows = []
    for s in SLIDE_IDS:
        b = r.net["branches"][s]
        qmin, qmax = p.v(f"toboganes.{s}.Q_min"), p.v(f"toboganes.{s}.Q_max")
        q = r.link_flow[b["riser"]]
        st = r.link_status[b["valve"]]
        pn = r.node_pressure[b["nozzle"]]
        for t in q.index:
            qt = float(q[t])
            rows.append({"t_h": t, "tobogan": s, "Q_Ls": qt, "Q_min": qmin, "Q_max": qmax,
                         "p_tobera_m": float(pn[t]), "abierto": bool(st[t] > 0.5) and qt > 0.5,
                         "cumple_criterios_del_caso": qmin <= qt <= qmax,
                         # riesgo: hay agua circulando (atracción potencialmente en uso) fuera de la ventana
                         "opera_fuera_ventana": (qt > 0.5) and not (qmin <= qt <= qmax)})
    return pd.DataFrame(rows)


def parse_energy_report(rpt_path) -> dict:
    """Lee la tabla «Energy Usage» del .rpt de EPANET (para contrastar con nuestro cálculo)."""
    txt = open(rpt_path, errors="replace").read()
    out = {}
    m = re.search(r"Energy Usage:(.*?)(?:\n\s*\n|Demand Charge)", txt, re.S)
    if not m:
        return out
    for line in m.group(1).splitlines():
        parts = line.split()
        if len(parts) >= 7 and parts[0] in ("P1", "P2"):
            out[parts[0]] = {"pct_uso": float(parts[1]), "eficiencia_media_pct": float(parts[2]),
                             "kWh_por_m3": float(parts[3]), "kW_medio": float(parts[4]),
                             "kW_pico": float(parts[5]), "coste_dia": float(parts[6])}
    return out


def kpis(p: Params, r: RunResult, open_from: str | None = None, open_to: str | None = None) -> dict:
    """KPIs del escenario. En EPS se evalúan solo las horas de apertura al público."""
    pt, stb = pump_table(p, r), slide_table(p, r)
    t = r.link_flow.index.to_numpy()
    dt = float(np.diff(t).min()) if len(t) > 1 else 0.0
    if len(t) > 1:
        a = _clock(open_from or p.v("operacion.hora_apertura"))
        b = _clock(open_to or p.v("operacion.hora_cierre"))
        mask_t = (t >= a - 1e-9) & (t < b - 1e-9)
    else:
        mask_t = np.ones_like(t, dtype=bool)
    tt = set(np.round(t[mask_t], 6))
    st_open = stb[stb.t_h.round(6).isin(tt)]
    out = {"n_instantes": int(mask_t.sum()), "paso_h": dt, "toboganes": {}}
    sched_hours = 0.0
    served = 0.0
    for s in SLIDE_IDS:
        g = st_open[st_open.tobogan == s]
        ok = g["cumple_criterios_del_caso"]
        frac = float(ok.mean()) if len(g) else 0.0
        out["toboganes"][s] = {"Q_min_obs_Ls": round(float(g.Q_Ls.min()), 2), "Q_max_obs_Ls": round(float(g.Q_Ls.max()), 2),
                               "Q_medio_Ls": round(float(g.Q_Ls.mean()), 2), "fraccion_cumple": round(frac, 4),
                               "Q_min_caso": float(g.Q_min.iloc[0]), "Q_max_caso": float(g.Q_max.iloc[0])}
        sched_hours += len(g) * (dt if dt else 1.0)
        served += float(ok.sum()) * (dt if dt else 1.0)
    out["horas_tobogan_fuera_ventana"] = round(float(st_open["opera_fuera_ventana"].sum()) * (dt if dt else 1.0), 3)
    out["disponibilidad_servicio"] = round(served / sched_hours, 4) if sched_hours else 0.0
    out["horas_tobogan_servidas"] = round(served, 3) if dt else None
    out["horas_tobogan_programadas"] = round(sched_hours, 3) if dt else None
    # energía en todo el día (bombas funcionan también antes de abrir)
    pel = pt.groupby("t_h")["P_elec_kW"].sum()
    out["P_elec_media_marcha_kW"] = round(float(pel[pel > 0].mean()), 3) if (pel > 0).any() else 0.0
    out["energia_kWh"] = round(float(pel.sum() * dt), 3) if dt else None
    out["coste_energia_EUR"] = round(out["energia_kWh"] * p.v("economia.precio_electricidad"), 2) if dt else None
    q_tot = r.link_flow["T-COL"]
    out["Q_total_medio_Ls"] = round(float(q_tot[mask_t].mean()), 2)
    out["P_hdr_media_m"] = round(float(r.node_pressure["J-HDR"][mask_t].mean()), 2)
    # agua perdida por fuga (si existe emisor en J-LK)
    if "J-LK" in r.node_demand:
        q_lk = r.node_demand["J-LK"].clip(lower=0)
        out["fuga_Q_max_Ls"] = round(float(q_lk.max()), 2)
        out["fuga_volumen_m3"] = round(float(q_lk.sum() * dt * 3.6), 2) if dt else None
    # energía disipada en válvulas de equilibrado (pérdida «evitable» con variador)
    diss = 0.0
    for v in ("VE-A", "VE-B", "VE-C"):
        hl = r.link_headloss[v]
        q = r.link_flow[v].clip(lower=0) / 1000.0
        diss += float((1000 * 9.81 * q * hl / 1000.0)[mask_t].mean())
    out["P_hidraulica_disipada_valvulas_kW"] = round(diss, 3)
    out["avisos_epanet"] = r.warnings
    out["energia_epanet_rpt"] = parse_energy_report(r.rpt)
    return out


def admissible_now(p: Params, r: RunResult, t_index: int = 0) -> dict:
    """Estado de cada tobogán en un instante: abierto/cerrado y si cumple la ventana del caso."""
    st = slide_table(p, r)
    t = r.link_flow.index[t_index]
    g = st[np.isclose(st.t_h, t)]
    return {row.tobogan: {"Q_Ls": round(row.Q_Ls, 2), "abierto": row.abierto, "cumple_criterios_del_caso": bool(row.cumple_criterios_del_caso),
                          "Q_min": row.Q_min, "Q_max": row.Q_max} for row in g.itertuples()}
