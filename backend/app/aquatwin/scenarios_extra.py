"""Escenarios S01, S05, S06, S07, S08 y S09 (degradación, fallos encadenados, balance de agua,
demanda alternativa, sensores averiados y mejoras técnicas)."""
from __future__ import annotations

import json
import shutil

import numpy as np
import pandas as pd

from . import RESULTS_DIR
from . import figures as fg
from .balance import simulate, summary
from .decision import PlantState, recommend
from .detection import M0Thresholds, M1Residuals, diagnose_change, episode_measurements, sample_episode
from .evaluation import kpis
from .network import SLIDE_IDS, ScenarioConfig
from .params import Params
from .provenance import dump_json, run_metadata
from .runner import run
from .scenarios import _clock, at, base_eps, outdir, save_common, timeseries
from .sensors import CONFIG_COMPLETA, SensorFault, expand, generate
from .twin_state import steady_state

HEAD_RATE = 0.004  # pérdida de altura por día de desgaste (hipótesis C, D-ESC-01)
TRIP_DAY = 45  # día del fallo completo supuesto (hipótesis C)


def _m1_reference(n=30):
    """Calibración de M1 con jornadas normales sintéticas (equivale al periodo de puesta en marcha)."""
    eps = []
    for i in range(n):
        ep = sample_episode(f"REF{i}", 8000 + i)
        ep.cls, ep.onset_h, ep.slides, ep.severity, ep.sensor = "normal", 99.0, tuple(SLIDE_IDS), 0.0, None
        meas, _ = episode_measurements(ep, CONFIG_COMPLETA)
        eps.append((ep, meas))
    return M1Residuals().fit(eps, CONFIG_COMPLETA)


# ----------------------------------------------------------------------------------------- S01
def s01(p: Params) -> dict:
    sid = "S01"
    d = outdir(sid)
    q = "Degradación progresiva de P1: ¿la detectamos antes del fallo funcional y del fallo total?"
    m1 = _m1_reference()
    m0 = M0Thresholds()
    rows = []
    t = np.arange(10.5, 19.5, 1 / 60)
    for day in range(TRIP_DAY):
        hf = 1 - HEAD_RATE * day
        ef = 1 - 0.6 * (1 - hf)
        st = steady_state(("P1",), SLIDE_IDS, hf=hf, ef=ef)
        truth = pd.DataFrame([st] * len(t))
        truth.insert(0, "t_h", t)
        meas, _ = generate(truth, 7000 + day, CONFIG_COMPLETA)
        a1 = m1.alarms(meas, SLIDE_IDS, CONFIG_COMPLETA)
        a0 = m0.alarms(meas, SLIDE_IDS, CONFIG_COMPLETA)
        # estimación física del desgaste: altura medida / altura de catálogo al caudal medido
        q_meas = np.nanmean(meas["FT-TOT"]) + (st["Q_P1"] - st["Q_TOT"])  # + by-pass (modelo)
        h_meas = np.nanmean(meas["PT-HDR"] - meas["PT-ASP"]) + (p.v("cotas.colector_impulsion") - p.v("cotas.sala_bombas"))
        from .params import load_curve
        c = load_curve(p.raw["bombas"]["P1"]["curva_csv_modelo"])
        h_cat = float(np.interp(q_meas, c.Q_Ls, c.H_m))
        ok = {s: p.v(f"toboganes.{s}.Q_min") <= st[f"Q_{s}"] <= p.v(f"toboganes.{s}.Q_max") for s in SLIDE_IDS}
        rows.append({"dia": day, "factor_altura_real": hf, "factor_rend_real": ef, **{f"Q_{s}": st[f"Q_{s}"] for s in SLIDE_IDS},
                     "Q_TOT": st["Q_TOT"], "Pel_P1_kW": st["Pel_P1_kW"], "cumple_todos": all(ok.values()),
                     "frac_alarma_M1": float(a1.mean()), "frac_alarma_M0": float(a0.mean()),
                     "factor_altura_estimado": h_meas / h_cat if h_cat > 0 else np.nan})
    df = pd.DataFrame(rows)
    df.to_csv(d / "trayectoria_diaria.csv", index=False, float_format="%.4f")
    first = lambda m: int(df.dia[m].iloc[0]) if m.any() else None
    d_func = first(~df.cumple_todos)
    d_m1, d_m0 = first(df.frac_alarma_M1 > 0.5), first(df.frac_alarma_M0 > 0.5)
    k = {"tasa_desgaste_altura_por_dia": HEAD_RATE, "dia_fallo_total_supuesto": TRIP_DAY,
         "dia_fallo_funcional": d_func, "dia_deteccion_M1": d_m1, "dia_deteccion_M0": d_m0,
         "anticipacion_M1_dias": (d_func - d_m1) if (d_func is not None and d_m1 is not None) else None,
         "anticipacion_M0_dias": (d_func - d_m0) if (d_func is not None and d_m0 is not None) else None,
         "tobogan_que_falla_primero": next((s for s in SLIDE_IDS if df[f"Q_{s}"].iloc[d_func] < p.v(f"toboganes.{s}.Q_min")), None) if d_func is not None else None,
         "error_estimacion_desgaste_max": round(float((df.factor_altura_estimado - df.factor_altura_real).abs().max()), 4),
         "m1_umbral_h": m1.h, "nota": "Detectar deterioro no equivale a predecir el día real de rotura: la tasa de desgaste es una hipótesis."}
    dump_json(run_metadata(sid, 7000, {"pregunta": q, "hipotesis": {"desgaste": "lineal 0,4 %/día de altura; rendimiento cae 0,6 veces lo que cae la altura",
                                                                   "fallo_total": f"día {TRIP_DAY}"}}), d / "ficha.json")
    dump_json(k, d / "kpis.json")
    fg.line(df.dia, {f"{s} Q [L/s]": df[f"Q_{s}"] for s in SLIDE_IDS}, "Día de desgaste", "Caudal en tobera [L/s]",
            "S01 · Caudal por tobogán con desgaste progresivo de P1", d / "S01_caudales_dias.png",
            src="Fuente: EPANET 2.2 (un estado por día), results/S01/trayectoria_diaria.csv. Desgaste: hipótesis C.",
            hlines=[(p.v("toboganes.TBG-B.Q_min"), "Q_min TBG-B (19 L/s)")],
            vlines=[(x, lab) for x, lab in ((d_m1, "detección M1"), (d_m0, "detección M0"), (d_func, "fallo funcional")) if x is not None])
    fg.line(df.dia, {"TOT M1 fracción de jornada en alarma": df.frac_alarma_M1, "P1 M0 fracción en alarma": df.frac_alarma_M0},
            "Día de desgaste", "Fracción de la jornada con alarma [-]", "S01 · ¿Cuándo saltan las alarmas?", d / "S01_alarmas.png",
            src="Fuente: sensores virtuales (SINTETICO_CON_RUIDO, semillas 7000+día) y detectores M0/M1.")
    expl = (f"Suponemos que P1 pierde un {HEAD_RATE * 100:.1f} % de altura al día por desgaste. EPANET muestra que el primer "
            f"tobogán que sale de su ventana es {k['tobogan_que_falla_primero']} el día {d_func}. No es el más alto (TBG-B), sino el de "
            f"ventana relativa más estrecha: diseño 28 L/s y mínimo 25 L/s (−10,7 %), frente a 25 y 19 L/s (−24 %) en TBG-B. El detector por residuos físicos (M1) declara alarma sostenida el día {d_m1}"
            f" ({k['anticipacion_M1_dias']} días antes del fallo funcional), mientras que las reglas de umbral (M0) no lo hacen hasta el día "
            f"{d_m0}. M1 gana porque compara cada lectura con lo que EPANET espera para ese mismo estado de bombas y válvulas, así "
            f"que ve desviaciones de décimas de metro que quedan dentro de las tolerancias fijas de M0. Además, con PT-HDR, PT-ASP y "
            f"FT-TOT estimamos el factor de altura de la bomba con un error máximo de {k['error_estimacion_desgaste_max']:.3f}. "
            f"No podemos prometer el día de rotura real: depende de una tasa de desgaste que aquí es hipotética.")
    (d / "explicacion.md").write_text(expl + "\n")
    return k


# ----------------------------------------------------------------------------------------- S05
def s05(p: Params) -> dict:
    sid = "S05"
    d = outdir(sid)
    q = "Fallos encadenados: P1 degradada (−8 % altura) + fuga de 6 cm² a las 13:00 + sesgo +10 % en FT-B desde las 12:00"
    work = d / "_work"
    leak = {"area_cm2": 6.0, "cd": 0.6, "start": "13:00"}
    cfg = base_eps(sid, pump_head_factor={"P1": 0.92, "P2": 1.0}, pump_eta_factor={"P1": 0.952, "P2": 1.0}, leak=leak)
    r = run(p, cfg, work)
    ts, k = save_common(sid, p, r, d, {}, q)
    # efectos aislados y combinados (instantáneos) para ver la no aditividad
    base = steady_state(("P1",), SLIDE_IDS)
    deg = steady_state(("P1",), SLIDE_IDS, hf=0.92, ef=0.952)
    lk = steady_state(("P1",), SLIDE_IDS, leak=6.0)
    both = steady_state(("P1",), SLIDE_IDS, hf=0.92, ef=0.952, leak=6.0)
    k["efectos_Q_TBG-B_Ls"] = {"base": round(base["Q_TBG-B"], 2), "solo_degradacion": round(deg["Q_TBG-B"], 2),
                               "solo_fuga": round(lk["Q_TBG-B"], 2), "ambos": round(both["Q_TBG-B"], 2),
                               "suma_efectos_aislados": round(base["Q_TBG-B"] + (deg["Q_TBG-B"] - base["Q_TBG-B"]) + (lk["Q_TBG-B"] - base["Q_TBG-B"]), 2)}
    # sensores con el sesgo de FT-B y diagnóstico M1 en cada fase
    m1 = _m1_reference()
    sm = expand(ts, 10.5, 19.5)
    meas, labels = generate(sm, 505, CONFIG_COMPLETA, [SensorFault("FT-B", "bias", 12.0, 0.10)])
    meas.to_csv(d / "sensores.csv", index=False, float_format="%.4f")
    # diagnóstico: fase 1 contra el modelo nominal; fases 2 y 3 por incremento de residuo (diferencial)
    w = lambda a, b: meas[(meas.t_h >= a) & (meas.t_h < b)].reset_index(drop=True)
    diag = {}
    ph1 = w(10.5, 12.0)
    al1 = m1.alarms(ph1, SLIDE_IDS, CONFIG_COMPLETA)
    diag["10:30-12:00 (P1 ya degradada)"] = {"alarma": bool(al1.any()),
                                             "diagnostico_M1": m1.diagnose(ph1, SLIDE_IDS, CONFIG_COMPLETA, int(np.argmax(al1)))[0] if al1.any() else None}
    c2 = diagnose_change(m1, w(11.67, 12.0), w(12.0, 12.33), SLIDE_IDS, CONFIG_COMPLETA)
    diag["12:00 (aparece el sesgo de FT-B)"] = {"diagnostico_M1": c2[0], "sensor": c2[1], "magnitud_cambio": c2[2]}
    c3 = diagnose_change(m1, w(12.67, 13.0), w(13.0, 13.33), SLIDE_IDS, CONFIG_COMPLETA)
    diag["13:00 (aparece la fuga)"] = {"diagnostico_M1": c3[0], "sensor": c3[1], "magnitud_cambio": c3[2]}
    k["diagnostico_por_fase"] = diag
    rec = recommend(p, PlantState(pumps_available=("P1", "P2"), pump_head_factor={"P1": 0.92, "P2": 1.0},
                                  leak=dict(leak)), work, max_pumps=1)
    k["recomendacion"] = {"decision": rec["decision"], "opcion": rec.get("opcion")}
    dump_json(k, d / "kpis.json")
    fg.slide_flows(ts, p, "S05 · P1 degradada + fuga 13:00 (caudales reales EPANET)", d / "S05_caudales.png", events=[(13.0, "fuga")])
    fg.line(meas.t_h, {"TBG-B real [L/s]": sm["Q_TBG-B"], "FT-B medido (sesgo +10 %)": meas["FT-B"]}, "Hora [h]", "Caudal [L/s]",
            "S05 · El sensor sesgado oculta que TBG-B sale de su ventana", d / "S05_sensor_FTB.png",
            hlines=[(p.v("toboganes.TBG-B.Q_min"), "Q_min TBG-B")],
            src="Fuente: EPANET 2.2 + sensor virtual con FALLO_INYECTADO (results/S05/sensores.csv).")
    e = k["efectos_Q_TBG-B_Ls"]
    after = at(ts, "14:00")
    out_w = [s_ for s_ in SLIDE_IDS if not (p.v(f"toboganes.{s_}.Q_min") <= after[f"Q_{s_}"] <= p.v(f"toboganes.{s_}.Q_max"))]
    k["fuera_ventana_14h"] = {s_: round(float(after[f"Q_{s_}"]), 2) for s_ in out_w}
    dump_json(k, d / "kpis.json")
    expl = (f"Por separado, el desgaste baja TBG-B de {e['base']} a {e['solo_degradacion']} L/s y la fuga a {e['solo_fuga']} L/s; juntos "
            f"lo dejan en {e['ambos']} L/s (la suma de efectos aislados daría {e['suma_efectos_aislados']} L/s): los efectos son casi aditivos, "
            f"con una pequeña interacción porque ambos desplazan a P1 por su curva Q-H. A las 14:00 "
            + (f"{', '.join(f'{x} recibe {v} L/s' for x, v in k['fuera_ventana_14h'].items())}, fuera de su ventana. " if out_w else "los tres siguen dentro de su ventana. ")
            + f"El caudalímetro FT-B lee un 10 % más de lo real desde las 12:00. M1 diagnostica la fase inicial frente al modelo nominal y "
            f"cada cambio posterior por el incremento de residuo: "
            + "; ".join(f"{n}: {v['diagnostico_M1'] or 'sin alarma'}{' (' + v['sensor'] + ')' if v.get('sensor') else ''}" for n, v in diag.items())
            + f". La recomendación del motor es «{rec['decision']}»"
            + (f" con {', '.join(rec['opcion']['toboganes_abiertos'])} y bomba {rec['opcion']['bombas'][0]}." if rec.get("opcion") else "."))
    (d / "explicacion.md").write_text(expl + "\n")
    shutil.rmtree(work, ignore_errors=True)
    return k


# ----------------------------------------------------------------------------------------- S06
def s06(p: Params) -> dict:
    sid = "S06"
    d = outdir(sid)
    q = "Balance volumétrico del vaso: pérdidas, reposición y nivel; ¿es válida la hipótesis de carga constante?"
    work = d / "_work"
    r = run(p, base_eps(sid), work)
    ts, k = save_common(sid, p, r, d, {}, q)
    bal = simulate(p, ts)
    bal.to_csv(d / "balance_vaso.csv", index=False, float_format="%.5f")
    k["balance_normal"] = summary(bal)
    # fuga de S04 sin aislar y con la reposición averiada
    rl = run(p, base_eps("S06_fuga", leak={"area_cm2": 20.0, "cd": 0.6, "start": "13:00"}), work)
    tsl = timeseries(p, rl)
    ball = simulate(p, tsl, makeup_ok=False)
    k["balance_fuga_sin_reposicion"] = summary(ball)
    drop = -ball.nivel_rel_m.min()
    # efecto de un descenso de nivel sobre la hidráulica: R0 más bajo en EPANET
    r2 = run(p, ScenarioConfig(scenario_id="S06_R0menos20cm", duration_h=0.0, r0_offset_m=-0.20), work)
    lim = p.v("balance_agua.descenso_maximo_admisible")
    below = ball.nivel_rel_m <= -lim
    k["hora_descenso_admisible_superado"] = _clock(float(ball.t_h[below].iloc[0])) if below.any() else None
    base = steady_state(("P1",), SLIDE_IDS)
    k["sensibilidad_nivel_R0"] = {"descenso_m": 0.20, **{f"dQ_{s}_Ls": round(float(r2.link_flow[b['riser']].iloc[0]) - base[f"Q_{s}"], 3)
                                                          for s, b in r2.net["branches"].items()}}
    k["descenso_nivel_fuga_sin_reposicion_cm"] = round(100 * drop, 1)
    dump_json(k, d / "kpis.json")
    fg.line(bal.t_h, {"TOT nivel normal [cm]": 100 * bal.nivel_rel_m, "TBG-A nivel con fuga y sin reposición [cm]": 100 * ball.nivel_rel_m},
            "Hora [h]", "Nivel relativo del vaso R0 [cm]", "S06 · Nivel del vaso de llegada (balance fuera de EPANET)", d / "S06_nivel.png",
            src="Fuente: aquatwin.balance con caudales EPANET; evaporación, arrastre y lavado son hipótesis C (model/parametros.yaml).")
    bn = k["balance_normal"]
    sens = k["sensibilidad_nivel_R0"]
    expl = (f"En un día normal recirculamos {bn['volumen_recirculado_m3']:.0f} m³, pero solo perdemos {bn['perdidas_netas_m3']:.1f} m³ netos "
            f"(evaporación {bn['evaporacion_m3']:.1f}, arrastre {bn['arrastre_m3']:.1f}, lavado {bn['lavado_m3']:.1f}): confundir recirculación con "
            f"consumo inflaría el agua ~{bn['volumen_recirculado_m3'] / max(bn['perdidas_netas_m3'], 1e-6):.0f} veces. El nivel oscila entre "
            f"{bn['nivel_min_cm']} y {bn['nivel_max_cm']} cm (agua «en tránsito» en los canales al arrancar y la reposición), y bajar el vaso 20 cm "
            f"cambia los caudales como máximo {max(abs(v) for kk, v in sens.items() if kk.startswith('dQ')):.2f} L/s: la hipótesis de carga constante es "
            f"razonable en operación normal. Con la fuga de S04 sin aislar y la reposición averiada, el nivel superaría el descenso admisible "
            f"supuesto de {100 * lim:.0f} cm a las {k['hora_descenso_admisible_superado']} y llegaría a {k['descenso_nivel_fuga_sin_reposicion_cm']:.0f} cm al "
            f"cierre (un vaso de 1 m de profundidad se vaciaría: en la realidad la bomba perdería la aspiración antes). Ahí la hipótesis "
            f"de carga constante deja de valer y habría que modelar R0 como depósito.")
    (d / "explicacion.md").write_text(expl + "\n")
    shutil.rmtree(work, ignore_errors=True)
    return k


# ----------------------------------------------------------------------------------------- S07
def s07(p: Params) -> dict:
    sid = "S07"
    d = outdir(sid)
    q = "Demanda alternativa: ¿qué margen hidráulico y energético tienen otras combinaciones y horarios?"
    work = d / "_work"
    combos = [("TBG-A", "TBG-B", "TBG-C"), ("TBG-A", "TBG-B"), ("TBG-A", "TBG-C"), ("TBG-B", "TBG-C")]
    from .decision import evaluate_option
    rows = []
    for c in combos:
        st0 = PlantState(pumps_available=("P1",))
        o_fix = evaluate_option(p, st0, ("P1",), c, False, 1.0, work)
        best_vsd = None
        stv = PlantState(pumps_available=("P1",), vfd_on=("P1",))
        tgt = p.v("decision.objetivo_variador")
        for sp in np.round(np.arange(1.0, 0.69, -0.01), 2):
            o = evaluate_option(p, stv, ("P1",), c, True, float(sp), work)
            design_ok = all(o["caudales_Ls"][x] >= tgt * p.v(f"toboganes.{x}.Q_diseno") for x in c)
            if o["admisible"] and design_ok and (best_vsd is None or o["P_elec_kW"] < best_vsd["P_elec_kW"]):
                best_vsd = o
        rows.append({"combinacion": "+".join(x[-1] for x in c), "P1_fijo_admisible": o_fix["admisible"],
                     "P1_fijo_kW": o_fix["P_elec_kW"], "P1_fijo_motivos": o_fix["motivos_rechazo"],
                     "P1_fijo_caudales": o_fix["caudales_Ls"],
                     "VSD_velocidad": best_vsd["velocidad_rel"] if best_vsd else None,
                     "VSD_kW": best_vsd["P_elec_kW"] if best_vsd else None,
                     "VSD_caudales": best_vsd["caudales_Ls"] if best_vsd else None})
    df = pd.DataFrame(rows)
    df.to_json(d / "combinaciones.json", orient="records", force_ascii=False, indent=1)
    # horario alternativo: mañana con A+C (10:30-13:00) y los tres por la tarde
    cfg = base_eps(sid, slides_open={"TBG-A": True, "TBG-B": False, "TBG-C": True})
    cfg.slide_close_at = {}
    r = run(p, cfg, work)
    ts, k = save_common(sid, p, r, d, {}, q)
    k["combinaciones"] = rows
    k["nota"] = "En EPANET no podemos «abrir» con un control simple un tramo inicialmente cerrado y a la vez reequilibrar; el horario mixto se evalúa como suma de dos estados estacionarios."
    e_all = next(x for x in rows if x["combinacion"] == "A+B+C")
    e_ac = next(x for x in rows if x["combinacion"] == "A+C")
    k["horario_mixto"] = {"descripcion": "A+C de 10:00 a 13:00, A+B+C de 13:00 a 19:30 (P1 sin variador)",
                          "energia_kWh": round(e_ac["P1_fijo_kW"] * 3 + e_all["P1_fijo_kW"] * 6.5, 1),
                          "energia_todo_el_dia_kWh": round(e_all["P1_fijo_kW"] * 9.5, 1)}
    dump_json(k, d / "kpis.json")
    labs = [x["combinacion"] for x in rows]
    fg.bar([f"{l} fijo" for l in labs] + [f"{l} VSD" for l in labs],
           [x["P1_fijo_kW"] for x in rows] + [x["VSD_kW"] or 0 for x in rows], "Potencia eléctrica P1 [kW]",
           "S07 · Potencia por combinación: velocidad fija vs variador", d / "S07_potencias.png",
           colors=["#3bb273" if x["P1_fijo_admisible"] else "#c0392b" for x in rows] + ["#2e86ab"] * len(rows),
           src="Fuente: EPANET 2.2 + motor de decisión. Rojo = sin variador no cumple la ventana (exceso de caudal). Variador: rendimiento 97 % (hipótesis C).")
    ab = next(x for x in rows if x["combinacion"] == "A+B")
    expl = (f"Cerrar un tobogán no es neutro: con P1 a velocidad fija y solo A+B abiertos, TBG-A recibe {ab['P1_fijo_caudales']['TBG-A']:.1f} L/s, "
            f"por encima de su máximo de 33,3 L/s, porque al bajar el caudal total P1 sube su altura (curva Q-H) y las válvulas de "
            f"equilibrado ajustadas para tres toboganes ya no frenan lo suficiente. Con variador, P1 baja a {ab['VSD_velocidad']} de su velocidad y "
            f"la combinación A+B se vuelve admisible con {ab['VSD_kW']:.1f} kW. Con los tres abiertos, el variador reduce la potencia de "
            f"{e_all['P1_fijo_kW']:.1f} a {e_all['VSD_kW']:.1f} kW porque deja de quemar altura en las válvulas. Un horario con A+C por la mañana "
            f"gastaría {k['horario_mixto']['energia_kWh']:.0f} kWh frente a {k['horario_mixto']['energia_todo_el_dia_kWh']:.0f} kWh, a costa de servicio.")
    (d / "explicacion.md").write_text(expl + "\n")
    shutil.rmtree(work, ignore_errors=True)
    return k


# ----------------------------------------------------------------------------------------- S08
def s08(p: Params) -> dict:
    sid = "S08"
    d = outdir(sid)
    q = "Sensor averiado: ¿cuándo deja de ser fiable una recomendación?"
    work = d / "_work"
    m1 = _m1_reference()
    # base hidráulica: la fuga de S04 (20 cm2 a las 13:00) sin aislar
    r = run(p, base_eps(sid, leak={"area_cm2": 20.0, "cd": 0.6, "start": "13:00"}), work)
    ts, k = save_common(sid, p, r, d, {}, q)
    sm = expand(ts, 10.5, 19.5)
    cases = {"sanos": [], "FT-A congelado 12:30": [SensorFault("FT-A", "frozen", 12.5)],
             "PT-HDR congelado 12:30": [SensorFault("PT-HDR", "frozen", 12.5)],
             "pérdida 30 % paquetes": [SensorFault(s, "loss", 10.5, 0.3) for s in CONFIG_COMPLETA],
             "latencia 5 min": [SensorFault(s, "latency", 10.5, 5.0) for s in CONFIG_COMPLETA]}
    res = {}
    for name, faults in cases.items():
        meas, lab = generate(sm, 808, CONFIG_COMPLETA, faults)
        al = m1.alarms(meas, SLIDE_IDS, CONFIG_COMPLETA)
        after = meas.t_h >= 13.0
        idx = np.flatnonzero(al & after.to_numpy())
        first = float(meas.t_h.iloc[idx[0]]) if len(idx) else None
        early = np.flatnonzero(al & ~after.to_numpy())
        diag = m1.diagnose(meas, SLIDE_IDS, CONFIG_COMPLETA, int(idx[0])) if len(idx) else None
        diag_early, diag_first = None, None
        for j in early:  # primer diagnóstico determinado (antes M1 puede decir «indeterminado»)
            dj = m1.diagnose(meas, SLIDE_IDS, CONFIG_COMPLETA, int(j))
            diag_first = diag_first or (float(meas.t_h.iloc[j]), dj[0])
            if dj[0] != "indeterminado":
                diag_early = dj + (round(float(meas.t_h.iloc[j]), 3),)
                break
        ftb = meas["FT-A"].iloc[np.flatnonzero(after.to_numpy())[30]] if after.any() else None
        res[name] = {"primera_alarma_tras_fuga_h": first, "retardo_min": round((first - 13.0) * 60, 1) if first else None,
                     "alarma_antes_de_la_fuga": bool(len(early)), "primer_diagnostico_previo": diag_first, "diagnostico_previo": diag_early, "diagnostico": diag,
                     "FT-A_leido_13h30_Ls": round(float(ftb), 2) if ftb is not None and not np.isnan(ftb) else None,
                     "TBG-A_real_13h30_Ls": round(float(sm["Q_TBG-A"].iloc[np.flatnonzero(after.to_numpy())[30]]), 2)}
    k["casos"] = res
    # decisión con un sensor esencial no fiable
    rec_ok = recommend(p, PlantState(pumps_available=("P1",)), work, max_pumps=1)
    rec_bad = recommend(p, PlantState(pumps_available=("P1",), sensors_ok=False), work, max_pumps=1)
    k["decision_sensores_ok"] = rec_ok["decision"]
    k["decision_sensor_esencial_averiado"] = rec_bad["decision"]
    dump_json(k, d / "kpis.json")
    fr = res["FT-A congelado 12:30"]
    expl = (f"Con sensores sanos, M1 detecta la fuga en el primer minuto tras su aparición (retardo {res['sanos']['retardo_min']} min con muestreo de 1 min). "
            f"Si FT-A se congela a las 12:30, a las 13:30 sigue leyendo {fr['FT-A_leido_13h30_Ls']} L/s cuando TBG-A recibe en realidad "
            f"{fr['TBG-A_real_13h30_Ls']} L/s, por debajo de su mínimo de 25 L/s: una regla basada solo en FT-A diría que el tobogán cumple. "
            f"M1 salta antes de la fuga: a las {_clock(fr['primer_diagnostico_previo'][0])} "
            f"dice «{fr['primer_diagnostico_previo'][1]}» y, en cuanto acumula 15 lecturas idénticas (sin ruido), a las {_clock(fr['diagnostico_previo'][2])} "
            f"diagnostica «{fr['diagnostico_previo'][0]}» en {fr['diagnostico_previo'][1]}. Con un 30 % de paquetes perdidos la "
            f"fuga se detecta con {res['pérdida 30 % paquetes']['retardo_min']} min de retardo (es un salto grande y basta con los sensores que llegan) y "
            f"con 5 min de latencia, {res['latencia 5 min']['retardo_min']} min: la latencia se suma íntegra al tiempo de reacción. "
            f"Cuando un sensor esencial no es fiable, el motor ya no puede comprobar la ventana y su salida pasa de «{rec_ok['decision']}» a "
            f"«{rec_bad['decision']}»: preferimos parar a recomendar a ciegas.")
    (d / "explicacion.md").write_text(expl + "\n")
    shutil.rmtree(work, ignore_errors=True)
    return k


# ----------------------------------------------------------------------------------------- S09
def s09(p: Params) -> dict:
    sid = "S09"
    d = outdir(sid)
    q = "Mejoras técnicas: reserva igual a P1 (B), ramal B en DN200 (C), variador en P1 (D)"
    work = d / "_work"
    out = {}
    # A: instalación actual ante fallo de P1 (resultado de S03)
    s03 = json.loads((RESULTS_DIR / "S03" / "kpis.json").read_text()) if (RESULTS_DIR / "S03" / "kpis.json").exists() else {}
    out["A_actual_fallo_P1"] = {"disponibilidad": s03.get("disponibilidad_servicio"), "toboganes_tras_fallo": (s03.get("opcion_elegida") or {}).get("toboganes_abiertos")}
    # B: reserva P3 (=P1) en la posición de P2
    rB = run(p, base_eps("S09_B", pump_models={"P1": "P1", "P2": "P3_mejora"}, pump_fail_at={"P1": "14:00"},
                         pump_start_at={"P2": _clock(14 + p.v("operacion.tiempo_reaccion_operador") / 60)}), work)
    kB = kpis(p, rB)
    out["B_reserva_igual"] = {"disponibilidad": kB["disponibilidad_servicio"], "energia_kWh": kB["energia_kWh"],
                              "fuera_ventana_h": kB["horas_tobogan_fuera_ventana"]}
    # C: ramal B DN200 con P2 sola: ¿puede P2 alimentar los tres?
    recC = recommend(p, PlantState(pumps_available=("P2",), branch_diam_mm={"B": 200.0}), work, max_pumps=1)
    out["C_ramalB_DN200_con_P2"] = {"decision": recC["decision"], "opcion": recC.get("opcion"),
                                    "tres_abiertos_admisible": any(o["admisible"] and o["n_toboganes"] == 3 for o in recC["opciones"])}
    # D: variador en P1 en operación normal
    from .decision import evaluate_option
    best = None
    tgt = p.v("decision.objetivo_variador")
    for sp in np.round(np.arange(1.0, 0.85, -0.01), 2):
        o = evaluate_option(p, PlantState(pumps_available=("P1",), vfd_on=("P1",)), ("P1",), tuple(SLIDE_IDS), True, float(sp), work)
        design_ok = all(o["caudales_Ls"][x] >= tgt * p.v(f"toboganes.{x}.Q_diseno") for x in SLIDE_IDS)
        if o["admisible"] and design_ok and (best is None or o["P_elec_kW"] < best["P_elec_kW"]):
            best = o
    base = evaluate_option(p, PlantState(pumps_available=("P1",)), ("P1",), tuple(SLIDE_IDS), False, 1.0, work)
    hours = 9.5 * p.v("operacion.dias_temporada")
    out["D_variador_P1"] = {"velocidad_optima": best["velocidad_rel"], "P_kW_fijo": base["P_elec_kW"], "P_kW_variador": best["P_elec_kW"],
                            "ahorro_kWh_temporada": round((base["P_elec_kW"] - best["P_elec_kW"]) * hours, 0),
                            "ahorro_EUR_temporada": round((base["P_elec_kW"] - best["P_elec_kW"]) * hours * p.v("economia.precio_electricidad"), 0),
                            "caudales": best["caudales_Ls"]}
    # E: sensores adicionales -> resultado del experimento de IA (configuración mínima vs completa)
    ia = RESULTS_DIR.parent / "ai" / "experiments" / "resultados_ia.json"
    if ia.exists():
        rj = json.loads(ia.read_text())
        out["E_sensores"] = {cfg: {"F1_M1": rj[f"config_{cfg}"]["resumen"]["M1_residuos_fisicos"]["prueba"]["F1"]["media"],
                                   "diagnostico_M1": rj[f"config_{cfg}"]["resumen"]["M1_residuos_fisicos"]["prueba"].get("diagnostico_acierto", {}).get("media")}
                             for cfg in ("minima", "completa")}
    k = {"alternativas": out}
    dump_json(run_metadata(sid, None, {"pregunta": q}), d / "ficha.json")
    dump_json(k, d / "kpis.json")
    dd = out["D_variador_P1"]
    expl = (f"Con una reserva igual a P1 (alternativa B) el fallo de las 14:00 se resuelve con los tres toboganes: disponibilidad "
            f"{out['B_reserva_igual']['disponibilidad']:.3f} frente a {out['A_actual_fallo_P1']['disponibilidad']} con la P2 actual. Ampliar el "
            f"ramal B a DN200 (alternativa C) {'sí' if out['C_ramalB_DN200_con_P2']['tres_abiertos_admisible'] else 'no'} permite a P2 alimentar los tres: "
            f"el cuello de botella no es la tubería sino la curva de P2 (le falta altura por encima de ~75 L/s). El variador (D) baja P1 a "
            f"{dd['velocidad_optima']} de su velocidad y ahorra {dd['P_kW_fijo'] - dd['P_kW_variador']:.1f} kW, unos {dd['ahorro_kWh_temporada']:.0f} kWh por "
            f"temporada ({dd['ahorro_EUR_temporada']:.0f} € al precio de Eurostat), pero no aporta respaldo si P1 se avería.")
    (d / "explicacion.md").write_text(expl + "\n")
    shutil.rmtree(work, ignore_errors=True)
    return k
