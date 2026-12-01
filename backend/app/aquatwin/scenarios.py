"""Escenarios reproducibles S00-S09 derivados del MISMO modelo base.

Cada función construye una ScenarioConfig NUEVA (nunca reutiliza la anterior), ejecuta EPANET 2.2,
evalúa restricciones y guarda en results/<ID>/: .inp, .rpt, timeseries.csv, kpis.json, ficha.json,
figuras .png y explicacion.md. Si existía una ejecución previa, se archiva en results/_historico/.
"""
from __future__ import annotations

import datetime as dt
import json
import shutil
from dataclasses import asdict, replace
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from . import RESULTS_DIR, SCEN_DIR
from . import figures as fg
from .decision import PlantState, naive_policy, recommend
from .evaluation import kpis, pump_table
from .network import SLIDE_IDS, ScenarioConfig
from .params import Params, load_params
from .provenance import dump_json, run_metadata
from .runner import RunResult, run

EVENT_FAIL = "14:00"


def _clock(h: float) -> str:
    return f"{int(h):02d}:{int(round((h % 1) * 60)) % 60:02d}"


def outdir(sid: str) -> Path:
    d = RESULTS_DIR / sid
    if d.exists():
        hist = RESULTS_DIR / "_historico"
        hist.mkdir(parents=True, exist_ok=True)
        stamp = dt.datetime.now().strftime("%Y%m%dT%H%M%S")
        shutil.move(str(d), str(hist / f"{sid}_{stamp}"))
        olds = sorted(hist.glob(f"{sid}_*"))
        for o in olds[:-2]:  # conservamos las dos ejecuciones anteriores
            shutil.rmtree(o, ignore_errors=True)
    d.mkdir(parents=True)
    return d


def timeseries(p: Params, r: RunResult) -> pd.DataFrame:
    pt = pump_table(p, r)
    ts = pd.DataFrame({"t_h": r.link_flow.index.to_numpy()})
    ts["hora"] = [_clock(t) for t in ts.t_h]
    for s, b in r.net["branches"].items():
        ts[f"Q_{s}"] = r.link_flow[b["riser"]].to_numpy()
        ts[f"p_tobera_{s}_m"] = r.node_pressure[b["nozzle"]].to_numpy()
        ts[f"P_{b['branch']}1_m"] = r.node_pressure[f"J-{b['branch']}1"].to_numpy()
    ts["Q_TOT"] = r.link_flow["T-COL"].to_numpy()
    for n, c in (("J-ASP", "P_ASP_m"), ("J-HDR", "P_HDR_m"), ("J-MAN", "P_MAN_m")):
        ts[c] = r.node_pressure[n].to_numpy()
    for role in ("P1", "P2"):
        g = pt[pt.bomba == role].set_index("t_h")
        ts[f"Q_{role}"] = g["Q_Ls"].to_numpy()
        ts[f"H_{role}_m"] = g["H_m"].to_numpy()
        ts[f"Pel_{role}_kW"] = g["P_elec_kW"].to_numpy()
        ts[f"eta_{role}"] = g["eta_bomba"].to_numpy()
    ts["Q_fuga"] = r.node_demand["J-LK"].clip(lower=0).to_numpy() if "J-LK" in r.node_demand else 0.0
    ts["clase_dato"] = "SINTETICO_SIMULADO (EPANET 2.2)"
    return ts


def save_common(sid: str, p: Params, r: RunResult, d: Path, extra: dict, question: str, seed=None) -> tuple[pd.DataFrame, dict]:
    shutil.copy(r.inp, d / f"{sid}.inp")
    shutil.copy(r.rpt, d / f"{sid}.rpt")
    ts = timeseries(p, r)
    ts.to_csv(d / "timeseries.csv", index=False, float_format="%.4f")
    k = kpis(p, r)
    k.update(extra)
    ficha = run_metadata(sid, seed, {"pregunta": question, "configuracion": asdict(r.cfg),
                                     "avisos_solver": r.warnings, "errores_solver": r.errors,
                                     "duracion_calculo_s": round(r.runtime_s, 4)})
    dump_json(ficha, d / "ficha.json")
    dump_json(k, d / "kpis.json")
    return ts, k


def base_eps(sid: str, **kw) -> ScenarioConfig:
    """Jornada completa (EPS 24 h, paso 5 min): bombas de 10:00 a 19:30, apertura 10:30-19:30."""
    return ScenarioConfig(scenario_id=sid, duration_h=24.0, schedule=True, **kw)


def at(ts: pd.DataFrame, clock: str) -> pd.Series:
    h, m = clock.split(":")
    t = int(h) + int(m) / 60
    return ts.iloc[(ts.t_h - t).abs().argmin()]


# ----------------------------------------------------------------------------------------- S00
def s00(p: Params) -> dict:
    sid = "S00"
    d = outdir(sid)
    r = run(p, base_eps(sid), d / "_work")
    q = "¿Cumple el diseño del caso bajo su condición de referencia?"
    # cálculo instantáneo (foto fija) a las 13:00 para comparar con la EPS
    ri = run(p, ScenarioConfig(scenario_id="S00_instante", duration_h=0.0, start_clock="13:00"), d / "_work")
    inst = {s: round(float(ri.link_flow[b["riser"]].iloc[0]), 3) for s, b in ri.net["branches"].items()}
    ts, k = save_common(sid, p, r, d, {"instantaneo_13h_Q_Ls": inst}, q)
    shutil.copy(ri.inp, d / "S00_instante.inp")
    shutil.copy(ri.rpt, d / "S00_instante.rpt")
    row = at(ts, "13:00")
    k["eps_13h_Q_Ls"] = {s: round(float(row[f"Q_{s}"]), 3) for s in SLIDE_IDS}
    k["diferencia_eps_vs_instante_Ls"] = {s: round(k["eps_13h_Q_Ls"][s] - inst[s], 4) for s in SLIDE_IDS}
    k["punto_P1"] = {"Q_Ls": round(float(row.Q_P1), 2), "H_m": round(float(row.H_P1_m), 2), "eta": round(float(row.eta_P1), 3),
                     "P_elec_kW": round(float(row.Pel_P1_kW), 2)}
    dump_json(k, d / "kpis.json")
    fg.slide_flows(ts, p, "S00 · Caso base: caudal por tobogán (P1 en servicio)", d / "S00_caudales.png",
                   events=[(10.0, "arranque P1"), (19.5, "parada")])
    expl = (f"Con P1 en servicio y las válvulas de equilibrado ajustadas, EPANET da {row['Q_TBG-A']:.1f} L/s en TBG-A, "
            f"{row['Q_TBG-B']:.1f} L/s en TBG-B y {row['Q_TBG-C']:.1f} L/s en TBG-C a las 13:00, dentro de sus ventanas. "
            f"P1 trabaja a {row.Q_P1:.1f} L/s y {row.H_P1_m:.2f} m, muy cerca de su punto de mejor rendimiento "
            f"(102,5 L/s), con {row.Pel_P1_kW:.1f} kW eléctricos. La foto fija de las 13:00 y la EPS coinciden "
            f"(diferencia máx. {max(abs(v) for v in k['diferencia_eps_vs_instante_Ls'].values()):.4f} L/s) porque el vaso R0 es "
            f"de carga constante y la demanda de los toboganes no cambia en el día: aquí la EPS solo aporta los arranques, "
            f"paradas y eventos, no una evolución de niveles como en la práctica de Outeiro.")
    (d / "explicacion.md").write_text(expl + "\n")
    shutil.rmtree(d / "_work", ignore_errors=True)
    return k


# ----------------------------------------------------------------------------------------- S02
def s02(p: Params) -> dict:
    sid = "S02"
    d = outdir(sid)
    q = "Avería de P1 a las 14:00 sin respuesta: ¿qué caudal y presión quedan?"
    r = run(p, base_eps(sid, pump_fail_at={"P1": EVENT_FAIL}), d / "_work")
    ts, k = save_common(sid, p, r, d, {}, q)
    pre, post = at(ts, "13:55"), at(ts, "14:05")
    k["pre_13h55"] = {"Q_TOT": round(float(pre.Q_TOT), 2), "P_HDR_m": round(float(pre.P_HDR_m), 2)}
    k["post_14h05"] = {"Q_TOT": round(float(post.Q_TOT), 2), "P_HDR_m": round(float(post.P_HDR_m), 2),
                       **{f"Q_{s}": round(float(post[f'Q_{s}']), 2) for s in SLIDE_IDS}}
    # comparación DDA (demanda fija) frente a emisores con solo P2 y los tres toboganes abiertos
    rf = run(p, ScenarioConfig(scenario_id="S02_DDA", duration_h=0.0, pumps_on={"P1": False, "P2": True},
                               demand_model="FIXED"), d / "_work")
    re_ = run(p, ScenarioConfig(scenario_id="S02_EMI", duration_h=0.0, pumps_on={"P1": False, "P2": True}), d / "_work")
    shutil.copy(rf.inp, d / "S02_DDA.inp")
    shutil.copy(rf.rpt, d / "S02_DDA.rpt")
    k["comparacion_DDA_bomba_parada"] = {
        "Q_servido_DDA_Ls": {s: round(float(rf.node_demand[b['nozzle']].iloc[0]), 2) for s, b in rf.net["branches"].items()},
        "p_tobera_DDA_m": {s: round(float(rf.node_pressure[b['nozzle']].iloc[0]), 1) for s, b in rf.net["branches"].items()},
        "Q_servido_emisores_Ls": {s: round(float(re_.link_flow[b['riser']].iloc[0]), 2) for s, b in re_.net["branches"].items()},
        "p_tobera_emisores_m": {s: round(float(re_.node_pressure[b['nozzle']].iloc[0]), 2) for s, b in re_.net["branches"].items()},
        "avisos": rf.warnings[:5]}
    dump_json(k, d / "kpis.json")
    fg.slide_flows(ts, p, "S02 · Avería de P1 a las 14:00 sin respuesta", d / "S02_caudales.png",
                   events=[(14.0, "fallo P1")])
    dda = k["comparacion_DDA_bomba_parada"]
    expl = (f"Al caer P1 a las 14:00 el caudal total pasa de {pre.Q_TOT:.1f} L/s a {post.Q_TOT:.1f} L/s y la presión del "
            f"colector de {pre.P_HDR_m:.2f} m a {post.P_HDR_m:.2f} m: las retenciones de las bombas y de los montantes "
            f"atrapan la columna de agua, pero no hay ninguna fuente de energía que la eleve a las toberas (12-15 m sobre el vaso). "
            f"Los tres toboganes se quedan sin agua y deben cerrarse; el respaldo se estudia en S03. "
            f"Comprobamos además el sesgo de modelar los toboganes como demandas fijas (DDA): con solo P2 y todo abierto, "
            f"la versión DDA «sirve» {sum(dda['Q_servido_DDA_Ls'].values()):.0f} L/s exactos con una presión de tobera de "
            f"{dda['p_tobera_DDA_m']['TBG-B']:.1f} m en TBG-B (imposible: sería un vacío que aspira agua), mientras que con emisores "
            f"EPANET da {sum(dda['Q_servido_emisores_Ls'].values()):.1f} L/s en total y {dda['Q_servido_emisores_Ls']['TBG-B']:.1f} L/s en TBG-B. "
            f"Por eso usamos emisores.")
    (d / "explicacion.md").write_text(expl + "\n")
    shutil.rmtree(d / "_work", ignore_errors=True)
    return k


# ----------------------------------------------------------------------------------------- S03
def s03(p: Params) -> dict:
    sid = "S03"
    d = outdir(sid)
    q = "Respaldo con P2: ¿qué combinación de toboganes es admisible según el modelo?"
    work = d / "_work"
    state = PlantState(pumps_available=("P2",))
    rec = recommend(p, state, work)
    naive = naive_policy(p, state, work)
    best = rec.get("opcion")
    # EPS con la política recomendada: P1 cae 14:00, P2 arranca y se cierra lo no admisible a las 14:15
    react = p.v("operacion.tiempo_reaccion_operador")
    t_react = _clock(14 + react / 60)
    closed = {s: t_react for s in SLIDE_IDS if best and s not in best["toboganes_abiertos"]}
    cfg = base_eps(sid, pump_fail_at={"P1": EVENT_FAIL}, pump_start_at={"P2": t_react}, slide_close_at=closed)
    if best and best["reequilibrado"]:
        cfg.tcv_change_at = (t_react, best["tcv_K"])
    r = run(p, cfg, work)
    # política ingenua en EPS (todo abierto con P2) para comparar
    rn = run(p, base_eps("S03_ingenua", pump_fail_at={"P1": EVENT_FAIL}, pump_start_at={"P2": t_react}), work)
    ts, k = save_common(sid, p, r, d, {}, q)
    kn = kpis(p, rn)
    k["recomendacion"] = {key: rec[key] for key in ("decision", "n_opciones_evaluadas", "aviso")}
    k["opcion_elegida"] = best
    k["opciones"] = [{x: o[x] for x in ("bombas", "toboganes_abiertos", "reequilibrado", "admisible", "caudales_Ls",
                                        "P_elec_kW", "motivos_rechazo")} for o in rec["opciones"]]
    k["politica_ingenua"] = {"instante": naive, "disponibilidad_servicio": kn["disponibilidad_servicio"],
                             "horas_tobogan_fuera_ventana": kn["horas_tobogan_fuera_ventana"], "energia_kWh": kn["energia_kWh"]}
    k["hora_reaccion"] = t_react
    dump_json(k, d / "kpis.json")
    rn_ts = timeseries(p, rn)
    rn_ts.to_csv(d / "timeseries_politica_ingenua.csv", index=False, float_format="%.4f")
    shutil.copy(r.inp, d / "S03.inp")
    fg.slide_flows(ts, p, "S03 · Fallo de P1 y respaldo con P2 (política recomendada)", d / "S03_caudales.png",
                   events=[(14.0, "fallo P1"), (14 + react / 60, "P2 + cierres")])
    fg.slide_flows(rn_ts, p, "S03 · Política ingenua: P2 con los tres toboganes abiertos", d / "S03_ingenua.png",
                   events=[(14.0, "fallo P1"), (14 + react / 60, "P2")])
    opts = [o for o in rec["opciones"] if not o["reequilibrado"]]
    labels = ["+".join(x[-1] for x in o["toboganes_abiertos"]) for o in opts]
    fg.bar(labels, [o["P_elec_kW"] for o in opts], "Potencia eléctrica P2 [kW]",
           "S03 · Combinaciones con P2 (sin reequilibrar). Admisibles en verde", d / "S03_opciones.png",
           colors=["#3bb273" if o["admisible"] else "#c0392b" for o in opts],
           src="Fuente: EPANET 2.2, motor de decisión (results/S03/kpis.json). Rojo = alguna tobera fuera de ventana.")
    adm2 = [o for o in rec["opciones"] if o["admisible"] and o["n_toboganes"] == 2]
    expl = (f"P2 (e-NSC 125-250/150, 15 kW) no puede alimentar los tres toboganes: con todo abierto da "
            f"{naive['caudales_Ls']['TBG-A']:.1f}, {naive['caudales_Ls']['TBG-B']:.1f} y {naive['caudales_Ls']['TBG-C']:.1f} L/s, "
            f"los tres por debajo de su mínimo, porque a {naive['bombas_QH']['P2'][0]:.1f} L/s su curva solo da {naive['bombas_QH']['P2'][1]:.1f} m, "
            f"mientras que P1 da 23,4 m en el caso base y la tobera de TBG-B está 15 m sobre el vaso. "
            f"El motor evaluó {rec['n_opciones_evaluadas']} opciones; {len(adm2)} combinaciones de dos toboganes son admisibles. "
            + (f"Recomienda {', '.join(best['toboganes_abiertos'])} {'reequilibrando válvulas' if best['reequilibrado'] else 'sin tocar las válvulas'}, "
               f"con {best['P_elec_kW']:.1f} kW, y cerrar el resto. La política ingenua deja "
               f"{kn['horas_tobogan_fuera_ventana']:.1f} horas·tobogán fuera de ventana frente a "
               f"{k['horas_tobogan_fuera_ventana']:.1f} de la recomendada." if best else "No hay opción admisible: parada."))
    (d / "explicacion.md").write_text(expl + "\n")
    shutil.rmtree(work, ignore_errors=True)
    return k


# ----------------------------------------------------------------------------------------- S04
def s04(p: Params, area_cm2: float = 20.0) -> dict:
    sid = "S04"
    d = outdir(sid)
    q = "Rotura en la zanja del ramal A (13:00): ¿qué zona pierde capacidad y cómo se aísla?"
    work = d / "_work"
    react = p.v("operacion.tiempo_reaccion_operador")
    t_iso = _clock(13 + react / 60)
    leak = {"area_cm2": area_cm2, "cd": 0.6, "start": "13:00"}
    r = run(p, base_eps(sid, leak=leak, branch_isolate_at={"A": t_iso}), work)
    r_noiso = run(p, base_eps("S04_sin_aislar", leak=leak), work)
    ts, k = save_common(sid, p, r, d, {"fuga": {**leak, "data_id": "D-ESC-04", "clase": "C",
                                                  "nota": "Área de rotura supuesta (orificio de 20 cm2, Cd 0,6)"}}, q)
    ts_n = timeseries(p, r_noiso)
    ts_n.to_csv(d / "timeseries_sin_aislar.csv", index=False, float_format="%.4f")
    kn = kpis(p, r_noiso)
    pre, dur, post = at(ts, "12:55"), at(ts, "13:05"), at(ts, _clock(13 + react / 60 + 0.25))
    k["pre"] = {c: round(float(pre[c]), 2) for c in ("Q_TOT", "P_HDR_m", "Q_TBG-A", "Q_TBG-B", "Q_TBG-C", "Q_fuga", "Pel_P1_kW")}
    k["durante"] = {c: round(float(dur[c]), 2) for c in ("Q_TOT", "P_HDR_m", "Q_TBG-A", "Q_TBG-B", "Q_TBG-C", "Q_fuga", "Pel_P1_kW")}
    k["tras_aislar"] = {c: round(float(post[c]), 2) for c in ("Q_TOT", "P_HDR_m", "Q_TBG-A", "Q_TBG-B", "Q_TBG-C", "Q_fuga", "Pel_P1_kW")}
    k["sin_aislar"] = {"fuga_volumen_m3": kn.get("fuga_volumen_m3"), "disponibilidad_servicio": kn["disponibilidad_servicio"],
                       "horas_tobogan_fuera_ventana": kn["horas_tobogan_fuera_ventana"]}
    # tras aislar A, ¿qué hace falta para B y C? lo resuelve el motor de decisión
    rec = recommend(p, PlantState(pumps_available=("P1", "P2"), isolated_branches=("A",)), work, max_pumps=1)
    k["recomendacion_tras_aislar"] = {"decision": rec["decision"], "opcion": rec.get("opcion"),
                                      "opciones": [{x: o[x] for x in ("bombas", "toboganes_abiertos", "reequilibrado", "admisible",
                                                                       "caudales_Ls", "P_elec_kW", "motivos_rechazo")} for o in rec["opciones"]]}
    dump_json(k, d / "kpis.json")
    fg.slide_flows(ts, p, f"S04 · Fuga en ramal A (13:00) y aislamiento VS-A ({t_iso})", d / "S04_caudales.png",
                   events=[(13.0, "fuga"), (13 + react / 60, "cierre VS-A")])
    fg.line(ts.t_h, {"Q_fuga [L/s]": ts.Q_fuga, "TOT Q colector [L/s]": ts.Q_TOT}, "Hora [h]", "Caudal [L/s]",
            "S04 · Caudal de fuga y caudal total bombeado", d / "S04_fuga.png",
            src="Fuente: EPANET 2.2, emisor en J-LK (orificio hipotético, clase C). results/S04/timeseries.csv")
    expl = (f"La rotura de {area_cm2:.0f} cm² en mitad de la zanja del ramal A descarga {dur.Q_fuga:.1f} L/s con la presión de "
            f"línea (~{dur.P_HDR_m:.0f} m). P1 se desplaza a la derecha de su curva (de {pre.Q_TOT:.1f} a {dur.Q_TOT:.1f} L/s) y pierde altura, "
            f"así que la presión del colector cae de {pre.P_HDR_m:.2f} a {dur.P_HDR_m:.2f} m y TODOS los ramales pierden caudal: "
            f"TBG-B, el más alto, baja a {dur['Q_TBG-B']:.1f} L/s. La fuga no es solo un problema del ramal A. "
            f"Al cerrar VS-A ({t_iso}) la fuga se anula y B y C reciben {post['Q_TBG-B']:.1f} y {post['Q_TBG-C']:.1f} L/s "
            f"({'dentro' if p.v('toboganes.TBG-B.Q_min') <= post['Q_TBG-B'] <= p.v('toboganes.TBG-B.Q_max') else 'FUERA'} de ventana en B). "
            f"Sin aislar, la fuga perdería {kn.get('fuga_volumen_m3', 0):.0f} m³ hasta el cierre del día.")
    (d / "explicacion.md").write_text(expl + "\n")
    shutil.rmtree(work, ignore_errors=True)
    return k
