"""Verificación manual frente a EPANET, selección de bomba, calibración sintética, sensibilidad y economía.

Todo se escribe en results/analisis/ (JSON + CSV + PNG) para que la memoria y el dashboard lean lo mismo.
"""
from __future__ import annotations

import itertools
import json
import shutil

import numpy as np
import pandas as pd

from . import MODEL_DIR, RESULTS_DIR
from . import figures as fg
from .balancing import balance
from .decision import PlantState, evaluate_option, recommend
from .detection import M1Residuals
from .evaluation import parse_energy_report, pump_table
from .hydraulics import (G, RHO, electric_power_kw, headloss_pipe, ls_to_m3h, ls_to_m3s, pump_efficiency, pump_head,
                         velocity)
from .network import SLIDE_IDS, ScenarioConfig
from .params import Params, load_curve
from .provenance import dump_json, run_metadata
from .runner import run
from .sensors import CONFIG_COMPLETA, generate

OUT = RESULTS_DIR / "analisis"


def _work():
    w = OUT / "_work"
    w.mkdir(parents=True, exist_ok=True)
    return w


# ---------------------------------------------------------------------------------- verificación
def verification(p: Params) -> dict:
    """Recalcula a mano (aquatwin.hydraulics) velocidades, pérdidas, alturas y potencias del caso base y
    las compara con EPANET. Comprueba continuidad en cada nudo y la ecuación de energía en el ramal B."""
    r = run(p, ScenarioConfig(scenario_id="VER", duration_h=0.0), _work())
    f, hd, pr = r.link_flow.iloc[0], r.node_head.iloc[0], r.node_pressure.iloc[0]
    rows = []
    for l in r.net["links"].values():
        if l["type"] != "PIPE" or abs(float(f[l["id"]])) < 1e-6:
            continue
        q = float(f[l["id"]])
        hl_hand = headloss_pipe(ls_to_m3s(abs(q)), l["L"], l["D"] / 1000, l["eps"], l["K"])
        hl_epa = float(hd[l["a"]] - hd[l["b"]])
        rows.append({"tramo": l["id"], "Q_Ls": round(q, 3), "Q_m3h": round(ls_to_m3h(q), 2),
                     "v_manual_ms": round(velocity(ls_to_m3s(abs(q)), l["D"] / 1000), 4), "v_epanet_ms": round(float(r.link_velocity[l["id"]].iloc[0]), 4),
                     "hf_manual_m": round(hl_hand, 4), "hf_epanet_m": round(hl_epa, 4), "dif_m": round(hl_hand - hl_epa, 4)})
    pipes = pd.DataFrame(rows)
    # continuidad: suma de caudales entrantes - salientes en cada nudo = demanda (emisor)
    cont = {}
    for n in r.net["nodes"].values():
        if n["kind"] != "JUNCTION":
            continue
        inflow = sum(float(f[l]) for l, v in {**r.net["links"], **{k: {"a": v["a"], "b": v["b"]} for k, v in r.net["pumps"].items()}}.items()
                     if v["b"] == n["id"]) - sum(float(f[l]) for l, v in {**r.net["links"], **{k: {"a": v["a"], "b": v["b"]} for k, v in r.net["pumps"].items()}}.items() if v["a"] == n["id"])
        cont[n["id"]] = round(inflow - float(r.node_demand[n["id"]].iloc[0]), 6)
    # bomba: altura por curva del fabricante al caudal de EPANET
    c = load_curve(p.raw["bombas"]["P1"]["curva_csv_modelo"])
    qp = float(f["P1"])
    h_curve = pump_head(qp, c.Q_Ls.to_numpy(), c.H_m.to_numpy())
    h_epa = float(hd["J-P1D"] - hd["J-ASP"])
    eta = pump_efficiency(qp, p.v("bombas.P1.eta_max") / 100, p.v("bombas.P1.Q_bep"))
    ph = RHO * G * ls_to_m3s(qp) * h_epa / 1000
    pel = electric_power_kw(qp, h_epa, eta, p.v("bombas.P1.eta_motor") / 100)
    # energía del día base: nuestro cálculo frente al informe de energía de EPANET
    s00 = json.loads((RESULTS_DIR / "S00" / "kpis.json").read_text())
    e_rpt = s00["energia_epanet_rpt"].get("P1", {})
    # ecuación de energía en el ramal B: H_bomba = z_tobera + p_tobera - z_R0 + pérdidas totales
    b = r.net["branches"]["TBG-B"]
    path = ["T-ASP", "PF-01", "CV-P1", "T-COL", "VS-B", "T-B1", "VE-B", "T-B2", "VA-B"]
    losses = sum(float(hd[r.net["links"][l]["a"]] - hd[r.net["links"][l]["b"]]) for l in path)
    energy_eq = {"H_bomba_m": round(h_epa, 4), "z_tobera_mas_p_menos_zR0_m": round(b["z_nozzle"] + float(pr[b["nozzle"]]) - 100.0, 4),
                 "suma_perdidas_camino_m": round(losses, 4),
                 "residuo_m": round(h_epa - (b["z_nozzle"] + float(pr[b["nozzle"]]) - 100.0 + losses), 6)}
    out = {"max_dif_perdida_tramo_m": round(float(pipes.dif_m.abs().max()), 5),
           "max_error_continuidad_Ls": round(max(abs(v) for v in cont.values()), 6),
           "bomba_P1": {"Q_Ls": round(qp, 3), "Q_m3h": round(ls_to_m3h(qp), 2), "H_epanet_m": round(h_epa, 4), "H_curva_manual_m": round(h_curve, 4),
                        "eta_bomba": round(eta, 4), "P_hidraulica_kW": round(ph, 3), "P_electrica_kW": round(pel, 3)},
           "energia_dia_S00": {"aquatwin_kWh": s00["energia_kWh"], "epanet_kW_medio": e_rpt.get("kW_medio"),
                               "epanet_eficiencia_media_pct": e_rpt.get("eficiencia_media_pct"),
                               "epanet_kWh_aprox": round(e_rpt.get("kW_medio", 0) * 24 * e_rpt.get("pct_uso", 0) / 100, 2) if e_rpt else None},
           "ecuacion_energia_ramal_B": energy_eq, "continuidad_por_nudo_Ls": cont}
    pipes.to_csv(OUT / "verificacion_tramos.csv", index=False)
    dump_json(out, OUT / "verificacion.json")
    return out


# ---------------------------------------------------------------------------------- selección de bomba
def pump_selection(p: Params) -> dict:
    rows = []
    for sheet in ("C1_150-250-300", "P1", "C3_150-315-370"):
        for label, eps, hf in (("nueva", None, 1.0), ("envejecida (ε=0,05 mm, −5 % altura)", 0.05, 0.95)):
            cfg = ScenarioConfig(scenario_id="SEL", pump_models={"P1": sheet, "P2": "P2"}, roughness_mm=eps,
                                 pump_head_factor={"P1": hf, "P2": 1.0})
            bres = balance(p, cfg, workdir=_work())
            cfg.tcv_settings = bres["tcv_K"]
            r = run(p, cfg, _work())
            pt = pump_table(p, r)
            row = pt[pt.bomba == "P1"].iloc[0]
            st = bres["estado"]
            rows.append({"candidata": p.raw["bombas"][sheet]["modelo"], "estado": label, "Q_P1_Ls": round(row.Q_Ls, 2),
                         "H_P1_m": round(row.H_m, 2), "eta": round(row.eta_bomba, 3), "P_elec_kW": round(row.P_elec_kW, 2),
                         "margen_TBG-B_m": round(st["TBG-B"]["H_disp"] - st["TBG-B"]["H_nec"], 2),
                         "Q_TBG-B_Ls": st["TBG-B"]["Q_Ls"], "alcanza_diseno_3": all(v["alcanzable"] for v in st.values())})
    df = pd.DataFrame(rows)
    df.to_csv(OUT / "seleccion_bomba.csv", index=False)
    out = {"tabla": rows, "criterio": "Alcanzar el caudal de diseño en los tres toboganes también envejecida, con la menor potencia."}
    dump_json(out, OUT / "seleccion_bomba.json")
    return out


# ---------------------------------------------------------------------------------- calibración sintética
def _full(d: dict) -> dict:
    """Completa un estado de calibración con las variables que M1 espera (las no medidas, a cero)."""
    base = {"Q_TOT": 0, "Q_TBG-A": 0, "Q_TBG-B": 0, "Q_TBG-C": 0, "P_ASP_m": 2.7, "P_HDR_m": 0, "P_A1_m": 0, "P_B1_m": 0,
            "P_C1_m": 0, "Pel_P1_kW": 0, "Pel_P2_kW": 0}
    m = {"FT-TOT": "Q_TOT", "FT-A": "Q_TBG-A", "FT-B": "Q_TBG-B", "FT-C": "Q_TBG-C", "PT-HDR": "P_HDR_m", "PT-A": "P_A1_m",
         "PT-B": "P_B1_m", "PT-C": "P_C1_m", "JT-P1": "Pel_P1_kW"}
    base.update({m[k]: v for k, v in d.items()})
    return base


def synthetic_calibration(p: Params, seed: int = 2026) -> dict:
    """DEMOSTRACIÓN METODOLÓGICA: una «verdad virtual» con parámetros distintos (desconocidos para el
    calibrador) genera medidas con ruido en tres configuraciones; ajustamos rugosidad, factor de altura de
    P1 y presión residual de tobera por búsqueda en rejilla. No es la calibración de una instalación real."""
    # valores fuera de la rejilla + una discrepancia estructural que el calibrador NO ajusta (prefiltro 1,5x)
    truth = {"eps": 0.035, "hf": 0.962, "pnoz": 1.7, "prefiltro_factor_no_modelado": 1.5}
    configs = [tuple(SLIDE_IDS), ("TBG-A", "TBG-C"), ("TBG-B", "TBG-C")]
    sens = ["FT-TOT", "FT-A", "FT-B", "FT-C", "PT-HDR", "PT-A", "PT-B", "PT-C", "JT-P1"]
    var = {"FT-TOT": "Q_TOT", "FT-A": "Q_TBG-A", "FT-B": "Q_TBG-B", "FT-C": "Q_TBG-C", "PT-HDR": "P_HDR_m",
           "PT-A": "P_A1_m", "PT-B": "P_B1_m", "PT-C": "P_C1_m", "JT-P1": "Pel_P1_kW"}
    from .scenarios import timeseries

    def state(eps, hf, pnoz, slides, pf=1.0):
        cfg = ScenarioConfig(scenario_id="CAL", roughness_mm=eps, pump_head_factor={"P1": hf, "P2": 1.0}, prefilter_k_factor=pf,
                             pump_eta_factor={"P1": 1 - 0.6 * (1 - hf), "P2": 1.0}, nozzle_pressure_m=pnoz,
                             slides_open={s: s in slides for s in SLIDE_IDS})
        row = timeseries(p, run(p, cfg, _work())).iloc[0]
        return {s: float(row[var[s]]) for s in sens}

    rng = np.random.default_rng(seed)
    meas = {}
    for c in configs:
        t = state(truth["eps"], truth["hf"], truth["pnoz"], c, truth["prefiltro_factor_no_modelado"])
        tr = pd.DataFrame([t] * 60).assign(t_h=np.arange(60) / 60)
        tr = tr.rename(columns=var)
        m, _ = generate(tr.rename(columns={v: v for v in var.values()}), int(rng.integers(1e6)), sens)
        meas[c] = {s: float(m[s].mean()) for s in sens}
    sigma = {"FT-TOT": 0.6, "FT-A": 0.25, "FT-B": 0.25, "FT-C": 0.35, "PT-HDR": 0.08, "PT-A": 0.08, "PT-B": 0.08, "PT-C": 0.08, "JT-P1": 0.35}
    grid = list(itertools.product([0.0015, 0.01, 0.02, 0.04, 0.07, 0.10], [0.94, 0.95, 0.96, 0.965, 0.97, 0.98, 0.99, 1.0], [1.0, 1.5, 1.8, 2.2]))
    rows = []
    for eps, hf, pn in grid:
        err = []
        for c in configs:
            pred = state(eps, hf, pn, c)
            err += [(pred[s] - meas[c][s]) / (sigma[s] / np.sqrt(60)) for s in sens]
        err = np.array(err)
        rows.append({"eps_mm": eps, "factor_altura": hf, "p_tobera_m": pn, "chi2": float(np.sum(err ** 2))})
    g = pd.DataFrame(rows).sort_values("chi2").reset_index(drop=True)
    g.to_csv(OUT / "calibracion_rejilla.csv", index=False)
    best = g.iloc[0].to_dict()
    # identificabilidad: rango de cada parámetro entre combinaciones con chi2 < chi2_min + 4 (≈ IC 95 % en 1 parámetro)
    dof = len(configs) * len(sens) - 3
    scale = max(1.0, g.chi2.iloc[0] / dof)  # inflamos por el error estructural (chi2 reducido > 1)
    ok = g[g.chi2 <= g.chi2.iloc[0] + 4 * scale]
    ident = {c: [float(ok[c].min()), float(ok[c].max())] for c in ("eps_mm", "factor_altura", "p_tobera_m")}
    # errores por sensor antes (nominal) y después (calibrado), configuración con todo abierto
    def errs(eps, hf, pn):
        out = {}
        for s in sens:
            e = [state(eps, hf, pn, c)[s] - meas[c][s] for c in configs]
            out[s] = {"MAE": round(float(np.mean(np.abs(e))), 3), "RMSE": round(float(np.sqrt(np.mean(np.square(e)))), 3), "sesgo": round(float(np.mean(e)), 3)}
        return out
    before = errs(None, 1.0, p.v("boquillas.presion_residual_diseno"))
    after = errs(best["eps_mm"], best["factor_altura"], best["p_tobera_m"])
    # ¿cambia la decisión tras calibrar? opciones con P2 sola y el factor de altura calibrado en P1 no influye;
    # evaluamos la decisión de S03 con la rugosidad calibrada y la presión de tobera calibrada
    p_cal = p.copy()
    p_cal.set("boquillas.presion_residual_diseno", best["p_tobera_m"])
    rec_nom = recommend(p, PlantState(pumps_available=("P2",)), _work(), max_pumps=1)
    rec_cal = recommend(p_cal, PlantState(pumps_available=("P2",), roughness_mm=best["eps_mm"]), _work(), max_pumps=1)
    out = {"aviso": "Demostración metodológica con verdad virtual sintética; NO es una calibración de campo.",
           "verdad_virtual": truth, "mejor_ajuste": {k: round(v, 4) for k, v in best.items()},
           "intervalo_identificabilidad": ident, "errores_nominal": before, "errores_calibrado": after,
           "decision_S03_nominal": (rec_nom.get("opcion") or {}).get("toboganes_abiertos"),
           "decision_S03_calibrado": (rec_cal.get("opcion") or {}).get("toboganes_abiertos"),
           "admisibles_nominal": sum(o["admisible"] for o in rec_nom["opciones"]),
           "admisibles_calibrado": sum(o["admisible"] for o in rec_cal["opciones"])}
    # ¿cuántas falsas alarmas da M1 si el modelo no está calibrado? jornadas normales de la verdad virtual
    from .detection import sample_episode, episode_measurements
    from .scenarios_extra import _m1_reference
    m1 = _m1_reference()
    tt = np.arange(10.5, 19.5, 1 / 60)
    vt = state(truth["eps"], truth["hf"], truth["pnoz"], tuple(SLIDE_IDS), truth["prefiltro_factor_no_modelado"])
    trv = pd.DataFrame([{var[k]: v for k, v in vt.items()}] * len(tt)).assign(t_h=tt)
    for v_ in ("Q_P1", "Pel_P2_kW", "P_ASP_m"):
        trv[v_] = 0.0 if v_ == "Pel_P2_kW" else trv.get(v_, 0.0)
    trv["P_ASP_m"] = 2.7
    frac = {}
    cal_pred = lambda sl: _full(state(best["eps_mm"], best["factor_altura"], best["p_tobera_m"], sl))
    # corrección de sesgo con UNA jornada de puesta en marcha (semilla distinta de las de evaluación)
    mm0, _ = generate(trv, 4300, CONFIG_COMPLETA)
    c0 = cal_pred(tuple(SLIDE_IDS))
    from .detection import SENSOR_STATE_VARS
    offs = {SENSOR_STATE_VARS[s_]: float(np.nanmean(mm0[s_])) - c0[SENSOR_STATE_VARS[s_]] for s_ in CONFIG_COMPLETA if s_ not in ("PT-ASP", "JT-P2")}
    bias_pred = lambda sl: {k_: v_ + offs.get(k_, 0.0) for k_, v_ in cal_pred(sl).items()}
    out["correccion_sesgo_puesta_en_marcha"] = {k_: round(v_, 3) for k_, v_ in offs.items()}
    for label, pred in (("modelo_nominal", None), ("modelo_calibrado", cal_pred), ("calibrado_y_sesgo_corregido", bias_pred)):
        m1.predictor = pred
        fr = []
        for dday in range(5):
            mm, _ = generate(trv, 4400 + dday, CONFIG_COMPLETA)
            fr.append(float(m1.alarms(mm, tuple(SLIDE_IDS), [x for x in CONFIG_COMPLETA if x not in ("PT-ASP", "JT-P2")]).mean()))
        frac[label] = round(float(np.mean(fr)), 3)
    out["M1_fraccion_jornada_en_alarma_sin_fallo"] = frac
    dump_json(out, OUT / "calibracion_sintetica.json")
    # .inp de la demostración (nombre explícito para no confundirlo con un modelo calibrado real)
    from .network import write_inp
    write_inp(p_cal, ScenarioConfig(scenario_id="DEMO_CAL", roughness_mm=best["eps_mm"],
                                    pump_head_factor={"P1": best["factor_altura"], "P2": 1.0}), MODEL_DIR / "demo_calibracion_sintetica.inp",
              title_extra="DEMOSTRACION METODOLOGICA de calibracion con verdad virtual sintetica. NO es un modelo calibrado con datos reales.")
    return out


# ---------------------------------------------------------------------------------- sensibilidad
def sensitivity(p: Params) -> dict:
    """Varía un parámetro cada vez y observa: caudales del caso base, mejor opción con P2 (S03), número de
    opciones admisibles y ahorro del variador."""
    cases = [("rugosidad_mm", "roughness", [0.0015, 0.02, 0.05, 0.10]),
             ("factor_altura_P1", "hf", [0.95, 0.975, 1.0, 1.025]),
             ("factor_altura_P2", "hf2", [0.95, 1.0, 1.05]),
             ("presion_tobera_m", "pnoz", [0.5, 1.5, 3.0]),
             ("ventana_TBG-C_rel", "winC", [0.10, 0.15, 0.20])]
    rows = []
    for name, key, vals in cases:
        for v in vals:
            pp = p.copy()
            st = PlantState(pumps_available=("P2",))
            cfg = ScenarioConfig(scenario_id="SEN")
            if key == "roughness":
                st.roughness_mm = v
                cfg.roughness_mm = v
            elif key == "hf":
                cfg.pump_head_factor = {"P1": v, "P2": 1.0}
            elif key == "hf2":
                st.pump_head_factor = {"P1": 1.0, "P2": v}
            elif key == "pnoz":
                pp.set("boquillas.presion_residual_diseno", v)
            elif key == "winC":
                pp.set("toboganes.TBG-C.Q_min", round(50 * (1 - v), 2))
                pp.set("toboganes.TBG-C.Q_max", round(50 * (1 + v), 2))
            r = run(pp, cfg, _work())
            q = {s: round(float(r.link_flow[b["riser"]].iloc[0]), 2) for s, b in r.net["branches"].items()}
            rec = recommend(pp, st, _work(), max_pumps=1)
            best = rec.get("opcion")
            rows.append({"parametro": name, "valor": v, **{f"Q_base_{s}": q[s] for s in SLIDE_IDS},
                         "mejor_opcion_P2": "+".join(x[-1] for x in best["toboganes_abiertos"]) if best else "PARADA",
                         "P2_kW": best["P_elec_kW"] if best else None,
                         "n_admisibles_P2": sum(o["admisible"] for o in rec["opciones"])})
    df = pd.DataFrame(rows)
    df.to_csv(OUT / "sensibilidad.csv", index=False)
    changes = df.groupby("parametro")["mejor_opcion_P2"].nunique().to_dict()
    out = {"tabla": rows, "parametros_que_cambian_la_decision": [k for k, v in changes.items() if v > 1],
           "rango_Q_base_por_parametro": {k: {s: [float(g[f"Q_base_{s}"].min()), float(g[f"Q_base_{s}"].max())] for s in SLIDE_IDS}
                                          for k, g in df.groupby("parametro")}}
    dump_json(out, OUT / "sensibilidad.json")
    sub = df[df.parametro == "rugosidad_mm"]
    fg.line(sub.valor, {f"{s} Q [L/s]": sub[f"Q_base_{s}"] for s in SLIDE_IDS}, "Rugosidad absoluta ε [mm]", "Caudal en tobera [L/s]",
            "Sensibilidad del caso base a la rugosidad (P1, válvulas del caso base)", OUT / "sens_rugosidad.png",
            src="Fuente: EPANET 2.2, results/analisis/sensibilidad.csv. Rango 0,0015-0,10 mm (hipótesis C).")
    return out


# ---------------------------------------------------------------------------------- economía
CAPEX = {  # HIPÓTESIS C de orden de magnitud (EUR, sin IVA). NO son ofertas reales: sustituir por presupuestos.
    "B_reserva_igual_P1": (9000, 16000, "Bomba e-NSC 150-315/300 + motor 30 kW + valvulería e instalación"),
    "C_ramal_B_DN200": (14000, 26000, "~107 m de zanja y tubería DN200 PVC-U, piezas y reposición de pavimento"),
    "D_variador_P1": (3500, 7000, "Variador 30 kW, armario, filtro y puesta en marcha"),
    "E_sensores_ramal": (9000, 18000, "3 caudalímetros electromagnéticos + 3 transmisores de presión + integración"),
}


def economics(p: Params) -> dict:
    s = {sid: json.loads((RESULTS_DIR / sid / "kpis.json").read_text()) for sid in ("S00", "S02", "S03", "S09")}
    days = p.v("operacion.dias_temporada")
    price = p.v("economia.precio_electricidad")
    r_, n_ = p.v("economia.tasa_descuento"), p.v("economia.horizonte")
    annuity = (1 - (1 + r_) ** -n_) / r_
    e_base = s["S00"]["energia_kWh"] * days
    alt = s["S09"]["alternativas"]
    # hipótesis de fallo: días de P1 averiada por temporada (C, sensibilidad 1-6)
    fail_days = [1, 3, 6]
    slide_hours_day = 3 * 9.0
    disp_fallo = {"A": s["S03"]["disponibilidad_servicio"], "B": alt["B_reserva_igual"]["disponibilidad"]}
    rows = []
    for fd in fail_days:
        lost_A = fd * slide_hours_day * (1 - 0.0)  # día completo con P2: 2 de 3 toboganes -> 1/3 perdido
        lost_A = fd * slide_hours_day * (1 / 3)
        lost_B = 0.0
        rows.append({"dias_fallo_P1": fd, "horas_tobogan_perdidas_A": lost_A, "horas_tobogan_perdidas_B": lost_B})
    d = alt["D_variador_P1"]
    capD = CAPEX["D_variador_P1"]
    npv_D = [round(d["ahorro_EUR_temporada"] * annuity - c, 0) for c in capD[:2]]
    payback_D = [round(c / d["ahorro_EUR_temporada"], 1) if d["ahorro_EUR_temporada"] > 0 else None for c in capD[:2]]
    water = json.loads((RESULTS_DIR / "S06" / "kpis.json").read_text())["balance_normal"]
    out = {"aviso": "CAPEX = hipótesis de orden de magnitud (clase C), sin presupuestos reales. Energía y servicio salen de EPANET.",
           "energia_temporada_base_kWh": round(e_base, 0), "coste_energia_temporada_EUR": round(e_base * price, 0),
           "agua_neta_temporada_m3": round(water["perdidas_netas_m3"] * days, 0),
           "coste_agua_temporada_EUR": round(water["perdidas_netas_m3"] * days * p.v("economia.precio_agua"), 0),
           "anualidad_factor": round(annuity, 3),
           "alternativas": {
               "A_actual_plan_de_parada": {"capex_EUR": [0, 0], "disponibilidad_dia_fallo": disp_fallo["A"],
                                           "nota": "Con P1 averiada se mantienen 2 de 3 toboganes (S03)."},
               "B_reserva_igual_P1": {"capex_EUR": list(CAPEX["B_reserva_igual_P1"][:2]), "disponibilidad_dia_fallo": disp_fallo["B"],
                                      "coste_por_hora_tobogan_recuperada_EUR": {f"{r['dias_fallo_P1']}d/temporada": [round(c / (r['horas_tobogan_perdidas_A'] * n_), 1) for c in CAPEX["B_reserva_igual_P1"][:2]] for r in rows}},
               "C_ramal_B_DN200": {"capex_EUR": list(CAPEX["C_ramal_B_DN200"][:2]),
                                   "resultado": "No permite a P2 alimentar los tres toboganes (S09): DESCARTADA para el objetivo de respaldo."},
               "D_variador_P1": {"capex_EUR": list(capD[:2]), "ahorro_kWh": d["ahorro_kWh_temporada"], "ahorro_EUR": d["ahorro_EUR_temporada"],
                                 "VAN_EUR": npv_D, "retorno_simple_anios": payback_D},
               "E_sensores_ramal": {"capex_EUR": list(CAPEX["E_sensores_ramal"][:2]), "beneficio": alt.get("E_sensores"),
                                    "nota": "Beneficio medido en detección (F1) y diagnóstico, no en euros: no tenemos un modelo de coste de fallos."}},
           "hipotesis_capex": {k: v[2] for k, v in CAPEX.items()}, "perdidas_servicio_por_fallo": rows}
    dump_json(out, OUT / "economia.json")
    labels = ["A actual", "B reserva", "C DN200", "D variador", "E sensores"]
    mids = [0] + [np.mean(CAPEX[k][:2]) / 1000 for k in ("B_reserva_igual_P1", "C_ramal_B_DN200", "D_variador_P1", "E_sensores_ramal")]
    fg.bar(labels, mids, "CAPEX medio supuesto [miles EUR]", "Inversión de cada alternativa (hipótesis C, sin ofertas reales)",
           OUT / "eco_capex.png", colors=["#999999", "#3bb273", "#c0392b", "#2e86ab", "#f18f01"],
           src="Fuente: hipótesis del equipo (CAPEX en analysis.py). Rojo = descartada por no cumplir su objetivo técnico.")
    return out


def run_all(p: Params) -> dict:
    OUT.mkdir(parents=True, exist_ok=True)
    res = {"verificacion": verification(p), "seleccion_bomba": pump_selection(p),
           "calibracion": synthetic_calibration(p), "sensibilidad": sensitivity(p), "economia": economics(p)}
    dump_json(run_metadata("ANALISIS"), OUT / "ficha.json")
    shutil.rmtree(OUT / "_work", ignore_errors=True)
    return res
