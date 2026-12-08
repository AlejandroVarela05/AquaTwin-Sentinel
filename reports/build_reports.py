"""Genera MEMORIA_FINAL.md/.pdf, RESUMEN_EJECUTIVO.pdf e INFORME_DECISIONES.pdf desde los resultados.

Cada cifra del texto se toma de results/**.json, ai/experiments/resultados_ia.json o model/parametros.yaml
mediante marcadores {{clave}}. Si un marcador no se resuelve, el script se detiene: así ningún número
del informe puede quedar escrito a mano o desactualizado respecto a las simulaciones.
Uso:  python reports/build_reports.py
"""
from __future__ import annotations

import csv
import datetime as dt
import json
import re
import sys
from pathlib import Path

import markdown

ROOT = Path(__file__).resolve().parents[1]
REP = ROOT / "reports"
RES = ROOT / "results"
sys.path.insert(0, str(ROOT / "backend" / "app"))


def J(p):
    return json.loads((ROOT / p).read_text())


def f(x, d=1):
    """Formato español: coma decimal y punto de miles."""
    if x is None:
        return "—"
    s = f"{x:,.{d}f}"
    return s.replace(",", "§").replace(".", ",").replace("§", ".")


def pct(x, d=1):
    return f(100 * x, d)


def numbers() -> dict:
    k = {s: J(f"results/{s}/kpis.json") for s in ("S00", "S01", "S02", "S03", "S04", "S05", "S06", "S07", "S08", "S09")}
    an = {n: J(f"results/analisis/{n}.json") for n in ("verificacion", "seleccion_bomba", "calibracion_sintetica", "sensibilidad", "economia")}
    ia = J("ai/experiments/resultados_ia.json")
    man = J("results/manifest.json")
    N = {}
    s0 = k["S00"]
    N.update(fecha=dt.date.today().strftime("%d/%m/%Y"), motor=man["motor"], hash=man["hash_parametros"],
             qA=f(s0["eps_13h_Q_Ls"]["TBG-A"]), qB=f(s0["eps_13h_Q_Ls"]["TBG-B"]), qC=f(s0["eps_13h_Q_Ls"]["TBG-C"]),
             qP1=f(s0["punto_P1"]["Q_Ls"]), hP1=f(s0["punto_P1"]["H_m"], 2), etaP1=pct(s0["punto_P1"]["eta"]), pelP1=f(s0["punto_P1"]["P_elec_kW"]),
             qtot0=f(s0["Q_total_medio_Ls"]), e0=f(s0["energia_kWh"]), c0=f(s0["coste_energia_EUR"]), disip=f(s0["P_hidraulica_disipada_valvulas_kW"], 2),
             eepa=f(an["verificacion"]["energia_dia_S00"]["epanet_kWh_aprox"], 2), eaq=f(an["verificacion"]["energia_dia_S00"]["aquatwin_kWh"], 2),
             effepa=f(an["verificacion"]["energia_dia_S00"]["epanet_eficiencia_media_pct"], 2))
    v = an["verificacion"]
    N.update(v_dif=f(v["max_dif_perdida_tramo_m"], 3), v_cont=f"{v['max_error_continuidad_Ls']:.1e}".replace(".", ","),
             v_res=f"{abs(v['ecuacion_energia_ramal_B']['residuo_m']):.0e}", v_hcurva=f(v["bomba_P1"]["H_curva_manual_m"], 3),
             v_hepa=f(v["bomba_P1"]["H_epanet_m"], 3), v_ph=f(v["bomba_P1"]["P_hidraulica_kW"], 2), v_loss=f(v["ecuacion_energia_ramal_B"]["suma_perdidas_camino_m"], 2))
    sel = {(r["candidata"], r["estado"][:5]): r for r in an["seleccion_bomba"]["tabla"]}
    N.update(sel250_m=f(sel[("e-NSC 150-250/300", "nueva")]["margen_TBG-B_m"], 2), sel250_mo=f(sel[("e-NSC 150-250/300", "envej")]["margen_TBG-B_m"], 2),
             sel250_p=f(sel[("e-NSC 150-250/300", "nueva")]["P_elec_kW"], 2), sel315_m=f(sel[("e-NSC 150-315/300", "nueva")]["margen_TBG-B_m"], 2),
             sel315_mo=f(sel[("e-NSC 150-315/300", "envej")]["margen_TBG-B_m"], 2), sel315_p=f(sel[("e-NSC 150-315/300", "nueva")]["P_elec_kW"], 2),
             sel370_m=f(sel[("e-NSC 150-315/370", "nueva")]["margen_TBG-B_m"], 2), sel370_p=f(sel[("e-NSC 150-315/370", "nueva")]["P_elec_kW"], 2),
             sel_diff=f(sel[("e-NSC 150-315/370", "nueva")]["P_elec_kW"] - sel[("e-NSC 150-315/300", "nueva")]["P_elec_kW"], 1))
    s1 = k["S01"]
    N.update(d_func=str(s1["dia_fallo_funcional"]), d_m1=str(s1["dia_deteccion_M1"]), d_m0=str(s1["dia_deteccion_M0"]),
             ant_m1=str(s1["anticipacion_M1_dias"]), ant_m0=str(s1["anticipacion_M0_dias"]), s1_err=f(s1["error_estimacion_desgaste_max"], 3),
             s1_first=s1["tobogan_que_falla_primero"])
    s2 = k["S02"]
    d = s2["comparacion_DDA_bomba_parada"]
    N.update(s2_pre_p=f(s2["pre_13h55"]["P_HDR_m"], 2), s2_post_p=f(s2["post_14h05"]["P_HDR_m"], 2), s2_disp=pct(s2["disponibilidad_servicio"]),
             s2_e=f(s2["energia_kWh"]), dda_p=f(d["p_tobera_DDA_m"]["TBG-B"]), emi_tot=f(sum(d["Q_servido_emisores_Ls"].values())),
             emi_A=f(d["Q_servido_emisores_Ls"]["TBG-A"]), emi_B=f(d["Q_servido_emisores_Ls"]["TBG-B"]), emi_C=f(d["Q_servido_emisores_Ls"]["TBG-C"]))
    s3 = k["S03"]
    b = s3["opcion_elegida"]
    adm2 = [o for o in s3["opciones"] if o["admisible"] and len(o["toboganes_abiertos"]) == 2]
    N.update(s3_best="+".join(x[-1] for x in b["toboganes_abiertos"]), s3_kw=f(b["P_elec_kW"]), s3_qA=f(b["caudales_Ls"]["TBG-A"]),
             s3_qB=f(b["caudales_Ls"]["TBG-B"]), s3_nopt=str(s3["recomendacion"]["n_opciones_evaluadas"]), s3_nadm2=str(len(adm2)),
             s3_disp=pct(s3["disponibilidad_servicio"]), s3_e=f(s3["energia_kWh"]), s3_nv_disp=pct(s3["politica_ingenua"]["disponibilidad_servicio"]),
             s3_nv_fuera=f(s3["politica_ingenua"]["horas_tobogan_fuera_ventana"], 2), s3_hora=s3["hora_reaccion"])
    rows = []
    for o in s3["opciones"]:
        q = o["caudales_Ls"]
        rows.append(f"| {'+'.join(x[-1] for x in o['toboganes_abiertos'])} | {'sí' if o['reequilibrado'] else 'no'} | {f(q['TBG-A'])} | {f(q['TBG-B'])} | {f(q['TBG-C'])} | {f(o['P_elec_kW'], 2)} | {'**sí**' if o['admisible'] else 'no'} | {(o['motivos_rechazo'] or ['—'])[0]} |")
    N["tabla_s03"] = "\n".join(rows)
    ab = next(o for o in s3["opciones"] if o["toboganes_abiertos"] == ["TBG-A", "TBG-B"] and not o["reequilibrado"])
    N["s3_ab_A"] = f(ab["caudales_Ls"]["TBG-A"])
    s4 = k["S04"]
    N.update(s4_qf=f(s4["durante"]["Q_fuga"]), s4_qtot0=f(s4["pre"]["Q_TOT"]), s4_qtot=f(s4["durante"]["Q_TOT"]), s4_p0=f(s4["pre"]["P_HDR_m"], 2),
             s4_p=f(s4["durante"]["P_HDR_m"], 2), s4_qA=f(s4["durante"]["Q_TBG-A"]), s4_qB=f(s4["durante"]["Q_TBG-B"]), s4_qC=f(s4["durante"]["Q_TBG-C"]),
             s4_qB2=f(s4["tras_aislar"]["Q_TBG-B"]), s4_qC2=f(s4["tras_aislar"]["Q_TBG-C"]), s4_p2=f(s4["tras_aislar"]["P_HDR_m"], 2),
             s4_vol=f(s4["sin_aislar"]["fuga_volumen_m3"], 0), s4_fuera=f(s4["sin_aislar"]["horas_tobogan_fuera_ventana"], 2),
             s4_disp=pct(s4["disponibilidad_servicio"]), s4_disp_n=pct(s4["sin_aislar"]["disponibilidad_servicio"]), s4_vol_iso=f(s4["fuga_volumen_m3"], 1),
             s4_rec="+".join(x[-1] for x in s4["recomendacion_tras_aislar"]["opcion"]["toboganes_abiertos"]),
             s4_rec_p=s4["recomendacion_tras_aislar"]["opcion"]["bombas"][0], s4_rec_kw=f(s4["recomendacion_tras_aislar"]["opcion"]["P_elec_kW"]))
    s5 = k["S05"]
    e = s5["efectos_Q_TBG-B_Ls"]
    dg = list(s5["diagnostico_por_fase"].values())
    N.update(s5_base=f(e["base"], 2), s5_deg=f(e["solo_degradacion"], 2), s5_lk=f(e["solo_fuga"], 2), s5_both=f(e["ambos"], 2), s5_sum=f(e["suma_efectos_aislados"], 2),
             s5_d1=dg[0]["diagnostico_M1"], s5_d2=f"{dg[1]['diagnostico_M1']} ({dg[1]['sensor']})", s5_d3=dg[2]["diagnostico_M1"],
             s5_vol=f(s5["fuga_volumen_m3"], 0))
    s6 = k["S06"]
    bn, bf = s6["balance_normal"], s6["balance_fuga_sin_reposicion"]
    N.update(recirc=f(bn["volumen_recirculado_m3"], 0), perd=f(bn["perdidas_netas_m3"], 2), evap=f(bn["evaporacion_m3"], 2), arr=f(bn["arrastre_m3"], 2),
             lav=f(bn["lavado_m3"], 1), nmin=f(bn["nivel_min_cm"], 2), ratio=f(bn["volumen_recirculado_m3"] / bn["perdidas_netas_m3"], 0),
             dq20=f(max(abs(x) for kk, x in s6["sensibilidad_nivel_R0"].items() if kk.startswith("dQ")), 2), s6_drop=f(-bf["nivel_min_cm"], 0),
             s6_hora=s6["hora_descenso_admisible_superado"])
    s7 = {r["combinacion"]: r for r in k["S07"]["combinaciones"]}
    N.update(s7_AB_A=f(s7["A+B"]["P1_fijo_caudales"]["TBG-A"]), s7_AB_v=f(s7["A+B"]["VSD_velocidad"], 2), s7_AB_kw=f(s7["A+B"]["VSD_kW"]),
             s7_all_v=f(s7["A+B+C"]["VSD_velocidad"], 2), s7_all_kw=f(s7["A+B+C"]["VSD_kW"], 2), s7_all_fix=f(s7["A+B+C"]["P1_fijo_kW"], 2),
             s7_BC_C=f(s7["B+C"]["P1_fijo_caudales"]["TBG-C"]))
    s8 = k["S08"]["casos"]
    fr = s8["FT-A congelado 12:30"]
    N.update(s8_ftA=f(fr["FT-A_leido_13h30_Ls"], 2), s8_real=f(fr["TBG-A_real_13h30_Ls"], 2), s8_t1=f"{int(fr['primer_diagnostico_previo'][0])}:{round(fr['primer_diagnostico_previo'][0] % 1 * 60):02d}",
             s8_t2=f"{int(fr['diagnostico_previo'][2])}:{round(fr['diagnostico_previo'][2] % 1 * 60):02d}", s8_lat=f(s8["latencia 5 min"]["retardo_min"], 0),
             s8_dec=k["S08"]["decision_sensor_esencial_averiado"], s8_vol=f(k["S08"]["fuga_volumen_m3"], 0))
    a9 = k["S09"]["alternativas"]
    N.update(s9_dispB=pct(a9["B_reserva_igual"]["disponibilidad"]), s9_dispA=pct(a9["A_actual_fallo_P1"]["disponibilidad"]),
             s9_v=f(a9["D_variador_P1"]["velocidad_optima"], 2), s9_kwf=f(a9["D_variador_P1"]["P_kW_fijo"]), s9_kwv=f(a9["D_variador_P1"]["P_kW_variador"], 2),
             s9_kwh=f(a9["D_variador_P1"]["ahorro_kWh_temporada"], 0), s9_eur=f(a9["D_variador_P1"]["ahorro_EUR_temporada"], 0))
    eco = an["economia"]
    D_ = eco["alternativas"]["D_variador_P1"]
    B_ = eco["alternativas"]["B_reserva_igual_P1"]
    N.update(e_temp=f(eco["energia_temporada_base_kWh"], 0), c_temp=f(eco["coste_energia_temporada_EUR"], 0), a_temp=f(eco["agua_neta_temporada_m3"], 0),
             ca_temp=f(eco["coste_agua_temporada_EUR"], 0), vanD1=f(D_["VAN_EUR"][0], 0), vanD2=f(D_["VAN_EUR"][1], 0), pbD1=f(D_["retorno_simple_anios"][0]),
             pbD2=f(D_["retorno_simple_anios"][1]), cB1=f(B_["coste_por_hora_tobogan_recuperada_EUR"]["3d/temporada"][0]),
             cB2=f(B_["coste_por_hora_tobogan_recuperada_EUR"]["3d/temporada"][1]), capB=f"{f(B_['capex_EUR'][0], 0)}-{f(B_['capex_EUR'][1], 0)}",
             capD=f"{f(D_['capex_EUR'][0], 0)}-{f(D_['capex_EUR'][1], 0)}", capC=f"{f(eco['alternativas']['C_ramal_B_DN200']['capex_EUR'][0], 0)}-{f(eco['alternativas']['C_ramal_B_DN200']['capex_EUR'][1], 0)}",
             capE=f"{f(eco['alternativas']['E_sensores_ramal']['capex_EUR'][0], 0)}-{f(eco['alternativas']['E_sensores_ramal']['capex_EUR'][1], 0)}")
    c = an["calibracion_sintetica"]
    N.update(cal_eps=f(c["mejor_ajuste"]["eps_mm"], 3), cal_hf=f(c["mejor_ajuste"]["factor_altura"], 3), cal_pn=f(c["mejor_ajuste"]["p_tobera_m"], 1),
             cal_eps_i=f"{f(c['intervalo_identificabilidad']['eps_mm'][0], 4)}-{f(c['intervalo_identificabilidad']['eps_mm'][1], 2)}",
             cal_rmse0=f(c["errores_nominal"]["FT-TOT"]["RMSE"], 2), cal_rmse1=f(c["errores_calibrado"]["FT-TOT"]["RMSE"], 2),
             cal_al0=pct(c["M1_fraccion_jornada_en_alarma_sin_fallo"]["modelo_nominal"]), cal_al1=pct(c["M1_fraccion_jornada_en_alarma_sin_fallo"]["modelo_calibrado"]),
             cal_al2=pct(c["M1_fraccion_jornada_en_alarma_sin_fallo"]["calibrado_y_sesgo_corregido"]), cal_n0=str(c["admisibles_nominal"]), cal_n1=str(c["admisibles_calibrado"]))
    sen = an["sensibilidad"]["tabla"]
    N["tabla_sens"] = "\n".join(f"| {r['parametro']} | {r['valor']} | {f(r['Q_base_TBG-A'], 2)} | {f(r['Q_base_TBG-B'], 2)} | {f(r['Q_base_TBG-C'], 2)} | {r['mejor_opcion_P2']} | {r['n_admisibles_P2']} |" for r in sen)
    R = ia["config_completa"]["resumen"]
    Rm = ia["config_minima"]["resumen"]
    mv = lambda m, key, s="prueba", R=R, d=3: f(R[m][s][key]["media"], d) if key in R[m][s] else "—"
    rows = []
    for m, lab in (("M0_umbrales", "M0 umbrales"), ("M1_residuos_fisicos", "M1 residuos físicos"), ("M2_random_forest", "M2 bosque aleatorio"), ("M2b_isolation_forest", "M2b Isolation Forest")):
        rows.append(f"| {lab} | {mv(m, 'F1')} ± {f(R[m]['prueba']['F1']['desv'], 3)} | {mv(m, 'precision')} | {mv(m, 'recall')} | {mv(m, 'falsas_alarmas_por_100h', d=2)} | "
                    f"{pct(R[m]['prueba']['tasa_no_detectados']['media'])} % | {mv(m, 'retardo_mediano_min', d=1)} | "
                    f"{pct(R[m]['prueba']['diagnostico_acierto']['media']) + ' %' if 'diagnostico_acierto' in R[m]['prueba'] else '—'} | {mv(m, 'F1', R=Rm)} |")
    N["tabla_ia"] = "\n".join(rows)
    N.update(m1_f1=mv("M1_residuos_fisicos", "F1"), m0_f1=mv("M0_umbrales", "F1"), m2_f1=mv("M2_random_forest", "F1"),
             m1_diag=pct(R["M1_residuos_fisicos"]["prueba"]["diagnostico_acierto"]["media"]), m1_min=mv("M1_residuos_fisicos", "F1", R=Rm),
             m1_diag_min=pct(Rm["M1_residuos_fisicos"]["prueba"]["diagnostico_acierto"]["media"]),
             m1_x3=f(ia["sensibilidad_ruido"]["x3"]["M1_residuos_fisicos"]["F1"], 3))
    from aquatwin.params import load_params
    p = load_params()
    N.update(precio_e=f(p.v("economia.precio_electricidad"), 4), precio_a=f(p.v("economia.precio_agua"), 2), dias=str(p.v("operacion.dias_temporada")))
    # referencias APA 7 desde research/FUENTES.csv (solo fuentes leídas)
    refs = []
    for r in csv.DictReader((ROOT / "research" / "FUENTES.csv").open()):
        if r["estado_verificacion"] not in ("VERIFICADA_DESCARGADA", "DOCUMENTO_LOCAL_LEIDO"):
            continue
        year = r["fecha_documento"][:4] if r["fecha_documento"][:4].isdigit() else "s. f."
        url = f" {r['url']}" if r["url"] else ""
        cons = f" Consultado el {r['fecha_consulta']}." if r["url"] else ""
        refs.append(f"- {r['autor_institucion']}. ({year}). *{r['titulo']}* [{r['tipo_documento']}].{url}{cons} `{r['fuente_id']}`")
    N["referencias"] = "\n".join(sorted(refs))
    N["n_fuentes"] = str(len(refs))
    N["repo_url"] = REPO_URL
    N["n_tests"] = re.search(r"(\d+) passed", (ROOT / "docs" / "evidencias" / "pytest_log.txt").read_text()).group(1)
    return N


REPO_URL = "https://github.com/AlejandroVarela05/AquaTwin-Sentinel"
REPO_TXT = "github.com/AlejandroVarela05/AquaTwin-Sentinel"


def bloque_repositorio() -> str:
    """Recuadro con el enlace y el QR del repositorio, para las portadas (los PDF se renderizan desde reports/)."""
    return (f"<div class='repo'><img src='../assets/qr_repositorio_github.png' alt='Código QR del repositorio'>"
            f"<div><p class='repo-tit'>Repositorio del proyecto en GitHub</p>"
            f"<p class='repo-url'><a href='{REPO_URL}'>{REPO_URL}</a></p>"
            "<p class='repo-txt'>Contiene el código completo, el historial de versiones, la documentación técnica, los resultados "
            "y las evidencias de las pruebas. Se puede abrir con el enlace o escaneando el código QR. "
            "El enlace aparece también en el pie de todas las páginas.</p></div></div>")


CSS = """
@page { size: A4; margin: 22mm 18mm 20mm 18mm; }
body { font-family: 'Helvetica Neue', Arial, sans-serif; font-size: 10.5pt; line-height: 1.45; color: #1b2a35; }
h1 { font-size: 19pt; color: #0e2a3a; border-bottom: 2px solid #0b6e99; padding-bottom: 4px; page-break-before: always; margin-top: 0; }
h1.nobreak { page-break-before: avoid; }
h2 { font-size: 13.5pt; color: #0b6e99; margin-top: 18px; } h3 { font-size: 11.5pt; color: #24485c; }
table { border-collapse: collapse; width: 100%; font-size: 8.6pt; margin: 8px 0 12px; page-break-inside: auto; }
th, td { border: 1px solid #c9d4dc; padding: 3px 5px; vertical-align: top; } th { background: #e8f0f5; }
tr { page-break-inside: avoid; }
img { max-width: 100%; display: block; margin: 8px auto 2px; border: 1px solid #dde4ea; }
figure { margin: 8px 0 12px; page-break-inside: avoid; } figcaption { font-size: 8.6pt; color: #47596a; text-align: center; }
code { font-size: 8.6pt; background: #f2f5f8; padding: 0 3px; } pre { font-size: 8pt; background: #f6f8fa; padding: 8px; white-space: pre-wrap; }
blockquote { border-left: 4px solid #f0b400; background: #fff8e1; margin: 8px 0; padding: 6px 10px; }
.cover { break-after: page; page-break-after: always; height: 250mm; display: flex; flex-direction: column; justify-content: space-between; }
.cover h1 { border: 0; font-size: 30pt; page-break-before: avoid; color: #0e2a3a; margin: 0; }
.cover .sub { font-size: 14pt; color: #0b6e99; } .cover .band { background: #0e2a3a; color: #fff; padding: 16px 20px; border-radius: 6px; }
.repo { display: flex; align-items: center; gap: 16px; border: 2px solid #0b6e99; border-radius: 8px; padding: 12px 16px; background: #eef7fb; }
.repo img { width: 34mm; height: 34mm; margin: 0; border: 0; flex: none; }
.repo p { margin: 3px 0; } .repo-tit { font-size: 13pt; font-weight: bold; color: #0e2a3a; }
.repo-url { font-size: 11.5pt; font-weight: bold; } .repo-url a { color: #0b6e99; text-decoration: none; word-break: break-all; }
.repo-txt { font-size: 9pt; color: #24485c; }
h2, h3 { break-after: avoid; page-break-after: avoid; }
.toc { font-size: 10pt; } .toc ul { list-style: none; padding-left: 14px; } .toc a { color: #1b2a35; text-decoration: none; }
.badge { font-size: 8pt; font-weight: bold; color: #fff; padding: 1px 5px; border-radius: 3px; }
"""


def render(md_text: str, title: str, out_pdf: Path, cover_html: str = "", toc: bool = True):
    md = markdown.Markdown(extensions=["tables", "toc", "attr_list", "fenced_code", "md_in_html"], extension_configs={"toc": {"toc_depth": "1-2"}})
    body = md.convert(md_text)
    toc_html = f'<div class="toc"><h1 class="nobreak">Índice</h1>{md.toc}</div>' if toc else ""
    html = f"<!doctype html><html lang='es'><head><meta charset='utf-8'><title>{title}</title><style>{CSS}</style></head><body>{cover_html}{toc_html}{body}</body></html>"
    tmp = out_pdf.with_suffix(".html")
    tmp.write_text(html)
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        pg = b.new_page()
        pg.goto(tmp.resolve().as_uri())
        pg.wait_for_load_state("networkidle")
        pg.pdf(path=str(out_pdf), format="A4", display_header_footer=True, print_background=True,
               header_template=f"<div style='font-family:Helvetica Neue,Arial,sans-serif;font-size:7px;width:100%;text-align:right;padding-right:18mm;color:#7a8a96'>AquaTwin Sentinel · {title}</div>",
               footer_template=f"<div style='font-family:Helvetica Neue,Arial,sans-serif;font-size:8px;width:100%;padding:0 18mm;display:flex;justify-content:space-between;color:#7a8a96'><span>Repositorio: <b style='color:#0b6e99'>{REPO_TXT}</b></span><span>Página <span class='pageNumber'></span> de <span class='totalPages'></span></span></div>",
               margin={"top": "22mm", "bottom": "20mm", "left": "18mm", "right": "18mm"})
        b.close()
    tmp.unlink()


def fix_lists(text: str) -> str:
    """Python-Markdown exige una línea en blanco antes de una lista que sigue a un párrafo."""
    lines, out = text.split("\n"), []
    item = re.compile(r"^(\s*[-*] |\s*\d+\. )")
    for i, ln in enumerate(lines):
        if item.match(ln) and out and out[-1].strip() and not item.match(out[-1]) and not out[-1].startswith("|"):
            out.append("")
        out.append(ln)
    return "\n".join(out)


def fill(template: str, N: dict) -> str:
    template = fix_lists(template)
    out = re.sub(r"\{\{(\w+)\}\}", lambda m: N[m.group(1)] if m.group(1) in N else f"<<FALTA {m.group(1)}>>", template)
    missing = re.findall(r"<<FALTA (\w+)>>", out)
    if missing:
        sys.exit(f"Marcadores sin dato: {sorted(set(missing))}")
    return out


def main():
    N = numbers()
    (REP / "valores_informe.json").write_text(json.dumps(N, ensure_ascii=False, indent=1))
    for tpl, out, title in (("plantilla_memoria.md", "MEMORIA_FINAL", "Memoria del proyecto"),
                            ("plantilla_resumen.md", "RESUMEN_EJECUTIVO", "Resumen ejecutivo"),
                            ("plantilla_decisiones.md", "INFORME_DECISIONES", "Informe de decisiones")):
        text = fill((REP / tpl).read_text(), N)
        (REP / f"{out}.md").write_text(text)
        cover = ""
        if out == "MEMORIA_FINAL":
            cover = (f"<div class='cover'><div><p class='sub'>Empresa Inteligente y Gemelos Digitales · AE03 Proyecto</p><h1>AquaTwin Sentinel</h1>"
                     f"<p class='sub'>Gemelo digital inteligente para prevención de fallos, resiliencia hidráulica, optimización energética y decisiones operativas en la zona de toboganes de un parque acuático ficticio en Galicia</p></div>"
                     f"{bloque_repositorio()}"
                     f"<div class='band'><b>Autores:</b> Alejandro Varela García · Nicolás Bentosinos Bouchot<br><b>Profesores:</b> Rubén Ferreiroa García y Roi Ferreiroa García<br>"
                     f"<b>Fecha de realización:</b> diciembre de 2026 · <b>Motor:</b> {N['motor']} · <b>Parámetros:</b> {N['hash']}</div>"
                     f"<p style='font-size:9pt;color:#555'>Prototipo académico. No es un proyecto visado, ni una autorización sanitaria, ni una certificación de seguridad. "
                     f"Todas las cifras se regeneran con <code>python scripts/run_validation.py</code> y <code>python reports/build_reports.py</code>.</p></div>")
        render(text, title, REP / f"{out}.pdf", cover, toc=(out == "MEMORIA_FINAL"))
        print("generado", out)


if __name__ == "__main__":
    main()
