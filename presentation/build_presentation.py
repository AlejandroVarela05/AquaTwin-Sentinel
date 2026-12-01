"""Genera presentation/AquaTwin_Presentacion.pptx (editable) desde los resultados.

Las cifras salen de reports/valores_informe.json (mismo origen que la memoria) y de los JSON de
resultados; los gráficos son nativos de PowerPoint (editables). Uso: python presentation/build_presentation.py
"""
from __future__ import annotations

import json
from pathlib import Path

from pptx import Presentation
from pptx.chart.data import CategoryChartData, XyChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION, XL_LABEL_POSITION
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
V = json.loads((ROOT / "reports" / "valores_informe.json").read_text())
NAVY, TEAL, CORAL, MINT, SKY, INK, MUTE, WHITE, PALE = (RGBColor(0x0E, 0x2A, 0x3A), RGBColor(0x0B, 0x6E, 0x99), RGBColor(0xE4, 0x57, 0x2E),
                                                      RGBColor(0x3B, 0xB2, 0x73), RGBColor(0x6F, 0xD3, 0xFF), RGBColor(0x14, 0x21, 0x2B),
                                                      RGBColor(0x5B, 0x6B, 0x78), RGBColor(0xFF, 0xFF, 0xFF), RGBColor(0xEE, 0xF4, 0xF8))
HEAD, BODY = "Cambria", "Calibri"
prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
BLANK = prs.slide_layouts[6]


def bg(slide, color):
    f = slide.background.fill
    f.solid()
    f.fore_color.rgb = color


def text(slide, x, y, w, h, runs, size=16, color=INK, bold=False, font=BODY, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, name=None):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    if name:
        tb.name = name
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = Inches(0.05)
    paras = runs if isinstance(runs, list) else [runs]
    for i, p in enumerate(paras):
        para = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        para.alignment = align
        para.space_after = Pt(6)
        segs = p if isinstance(p, tuple) else (p,)
        for seg in segs:
            r = para.add_run()
            if isinstance(seg, dict):
                r.text = seg["t"]
                r.font.bold = seg.get("b", bold)
                r.font.size = Pt(seg.get("s", size))
                r.font.color.rgb = seg.get("c", color)
                r.font.italic = seg.get("i", False)
            else:
                r.text = seg
                r.font.bold = bold
                r.font.size = Pt(size)
                r.font.color.rgb = color
            r.font.name = font
    return tb


def title(slide, t, sub=None, dark=False):
    text(slide, 0.6, 0.35, 12.1, 0.8, t, size=34, bold=True, font=HEAD, color=WHITE if dark else NAVY, name="Título")
    if sub:
        text(slide, 0.6, 1.1, 12.1, 0.5, sub, size=16, color=SKY if dark else TEAL, name="Subtítulo")


def card(slide, x, y, w, h, fill=PALE, name=None):
    s = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    s.adjustments[0] = 0.08
    s.fill.solid()
    s.fill.fore_color.rgb = fill
    s.line.fill.background()
    s.shadow.inherit = False
    if name:
        s.name = name
    return s


def stat(slide, x, y, w, big, unit, label, color=TEAL, dark=False):
    card(slide, x, y, w, 1.65, fill=RGBColor(0x16, 0x3A, 0x4F) if dark else PALE)
    text(slide, x + 0.2, y + 0.12, w - 0.4, 0.85, ({"t": big, "s": 40, "b": True, "c": color}, {"t": f" {unit}", "s": 18, "c": SKY if dark else MUTE}), font=HEAD)
    text(slide, x + 0.2, y + 0.95, w - 0.4, 0.65, label, size=14, color=WHITE if dark else INK)


def foot(slide, src, dark=False):
    text(slide, 0.6, 6.95, 12.1, 0.35, src, size=10, color=SKY if dark else MUTE, name="Fuente")


def notes(slide, who, txt):
    slide.notes_slide.notes_text_frame.text = f"[{who}] {txt}"


def pic(slide, path, x, y, w=None, h=None):
    return slide.shapes.add_picture(str(ROOT / path), Inches(x), Inches(y), width=Inches(w) if w else None, height=Inches(h) if h else None)


def style_chart(ch, legend=True):
    ch.font.size = Pt(12)
    ch.font.name = BODY
    ch.has_legend = legend
    if legend:
        ch.legend.position = XL_LEGEND_POSITION.BOTTOM
        ch.legend.include_in_layout = False


# 1 · portada
s = prs.slides.add_slide(BLANK); bg(s, NAVY)
text(s, 0.8, 1.2, 11.5, 0.5, "EMPRESA INTELIGENTE Y GEMELOS DIGITALES · AE03 / AE04", size=14, color=SKY, bold=True)
text(s, 0.8, 1.8, 11.5, 1.2, "AquaTwin Sentinel", size=60, bold=True, font=HEAD, color=WHITE)
text(s, 0.8, 3.1, 11.0, 1.2, "¿Qué hacemos si la bomba de los toboganes falla en pleno verano? Un gemelo digital que lo calcula, lo detecta y lo explica",
     size=22, color=WHITE)
text(s, 0.8, 5.2, 11.5, 0.9, ["[Integrante 1] · [Integrante 2]", "Prototipo académico · parque ficticio en Galicia · EPANET 2.2 · " + V["fecha"]], size=16, color=SKY)
notes(s, "Integrante 1", "Presentamos AquaTwin Sentinel. Insistimos desde el principio: es un prototipo académico de un parque ficticio; no aprueba ni autoriza nada.")

# 2 · problema
s = prs.slides.add_slide(BLANK); bg(s, WHITE)
title(s, "Una bomba, tres toboganes y una reserva más pequeña", "La pregunta de la empresa: qué mantener abierto, cómo verlo venir y qué mejora compensa")
pic(s, "assets/capturas/02_S03_respaldo_toboganes_3D.png", 0.6, 1.75, w=7.4)
stat(s, 8.4, 1.75, 4.3, V["qP1"], "L/s", "da P1 en el caso base para los tres toboganes")
stat(s, 8.4, 3.6, 4.3, V["s2_disp"], "%", "de servicio si P1 cae a las 14:00 y no hacemos nada (S02)", color=CORAL)
stat(s, 8.4, 5.45, 4.3, "0 de 3", "", "toboganes que P2 puede alimentar dentro de su ventana con todo abierto (S03)", color=CORAL)
foot(s, "Captura auténtica del dashboard (S03, 15:00). Cifras: results/S00, S02, S03.")
notes(s, "Integrante 1", "Escena 3D: el parque es contexto; solo la zona de toboganes está calculada. P1 alimenta los tres; si cae, la reserva P2 no llega.")

# 3 · cómo funciona
s = prs.slides.add_slide(BLANK); bg(s, WHITE)
title(s, "El agua de un tobogán no se consume: se recircula", "Distinguir caudal de circulación y pérdidas reales cambia todas las cuentas")
pic(s, "engineering/P_ID/pid_zona_toboganes.png", 0.6, 1.75, w=8.0)
stat(s, 8.9, 1.75, 3.8, V["recirc"], "m³/día", "recirculados por los toboganes (S06)")
stat(s, 8.9, 3.6, 3.8, V["perd"], "m³/día", "pérdidas netas: evaporación, arrastre y lavado (hipótesis)", color=MINT)
text(s, 8.9, 5.5, 3.8, 1.3, "Confundirlos inflaría el consumo unas " + V["ratio"] + " veces.", size=16, color=INK)
foot(s, "P&ID generado desde el mismo código que el .inp (IDs idénticos). Balance: results/S06/kpis.json.")
notes(s, "Integrante 2", "El agua sube por presión y baja por gravedad. EPANET solo calcula la parte a presión; el canal del tobogán y el nivel del vaso los tratamos aparte.")

# 4 · datos y normas
s = prs.slides.add_slide(BLANK); bg(s, WHITE)
title(s, "Datos trazables y normas leídas en la fuente", "Clase A real documentado · B derivado · C hipótesis: nunca mezclados")
rows = [("Caudal y altura de toboganes", "WhiteWater y AQUARENA, con página", "A/B"), ("Curvas Q-H de P1 y P2", "Lowara e-NSC, catálogo pág. 43", "A"),
        ("Motor IE3", "Reglamento (UE) 2019/1781, cuadro 2", "A"), ("Precio electricidad / agua", "Eurostat 2026-S1 / INE 2024", "A"),
        ("Presión de tobera, cotas, CAPEX", "Hipótesis del equipo con sensibilidad", "C")]
tbl = s.shapes.add_table(len(rows) + 1, 3, Inches(0.6), Inches(1.75), Inches(6.9), Inches(3.4)).table
for j, hdr in enumerate(("Dato", "Fuente", "Clase")):
    tbl.cell(0, j).text = hdr
for i, r in enumerate(rows, 1):
    for j, v in enumerate(r):
        tbl.cell(i, j).text = v
for i in range(len(rows) + 1):
    for j in range(3):
        for p in tbl.cell(i, j).text_frame.paragraphs:
            for r_ in p.runs:
                r_.font.size = Pt(14); r_.font.name = BODY
tbl.columns[0].width, tbl.columns[1].width, tbl.columns[2].width = Inches(2.7), Inches(3.4), Inches(0.8)
items = [("RD 742/2013 vigente", "La actualización del 6/11/2026 solo deroga su disposición adicional 3.ª (RD 952/2026)"),
         ("Decreto 119/2019 de Galicia", "Aplica a todas las piscinas de Galicia; toboganes en zona acotada (art. 16.4)"),
         ("EN 1069 · UNE-EN 15288 · 13451-3", "Existen y están en vigor; no hemos leído su texto: ningún umbral se les atribuye")]
for k, (h, b) in enumerate(items):
    card(s, 7.9, 1.75 + k * 1.6, 4.8, 1.4)
    text(s, 8.1, 1.85 + k * 1.6, 4.4, 1.25, [({"t": h, "b": True, "s": 16, "c": NAVY},), b], size=14)
foot(s, "research/FUENTES.csv (" + V["n_fuentes"] + " fuentes con fecha de consulta; descargas con SHA-256) · legal/MATRIZ_NORMATIVA.csv (33 requisitos).")
notes(s, "Integrante 2", "Leímos el BOE y el DOG. Ojo a la trampa del 6/11/2026: no se derogó el RD 742/2013, solo una disposición. Las UNE son de pago: no inventamos sus umbrales.")

# 5 · modelo y bomba
s = prs.slides.add_slide(BLANK); bg(s, WHITE)
title(s, "La bomba se elige tras calcular la red", "El ramal más alto (TBG-B) necesita ~19,9 m; P1 da " + V["hP1"] + " m a " + V["qP1"] + " L/s")
net = json.loads((ROOT / "results" / "analisis" / "seleccion_bomba.json").read_text())
import pandas as pd
cv = pd.read_csv(ROOT / "data" / "processed" / "lowara_ensc_4p50_qh.csv")
cd = XyChartData()
for mod, lab in (("e-NSC 150-315/300", "P1 · 150-315/300"), ("e-NSC 125-250/150", "P2 · 125-250/150"), ("e-NSC 150-250/300", "Descartada 150-250/300")):
    se = cd.add_series(lab)
    for q, h in cv[cv.modelo == mod][["Q_Ls", "H_m"]].itertuples(index=False):
        se.add_data_point(q, h)
gf = s.shapes.add_chart(XL_CHART_TYPE.XY_SCATTER_LINES, Inches(0.6), Inches(1.75), Inches(7.2), Inches(5.0), cd)
ch = gf.chart; style_chart(ch)
ch.has_title = True; ch.chart_title.text_frame.text = "Curvas Q-H del catálogo (H en m frente a Q en L/s)"
ch.chart_title.text_frame.paragraphs[0].runs[0].font.size = Pt(14)
for ser, col in zip(ch.series, (NAVY, CORAL, MUTE)):
    ser.format.line.color.rgb = col; ser.marker.format.fill.solid(); ser.marker.format.fill.fore_color.rgb = col
pts = [("Emisores, no demandas fijas", "Con solo P2, la demanda fija «sirve» 103 L/s con " + V["dda_p"] + " m en las toberas; con emisores, " + V["emi_tot"] + " L/s"),
       ("Retenciones y by-pass", "Corrigen el «agua mágica» y la bolsa desconectada que detectamos: 0 avisos del solver"),
       ("Verificación a mano", "Residuo de la ecuación de energía " + V["v_res"] + " m; energía " + V["eaq"] + " frente a " + V["eepa"] + " kWh")]
for k, (h, b) in enumerate(pts):
    card(s, 8.2, 1.75 + k * 1.7, 4.5, 1.5)
    text(s, 8.4, 1.85 + k * 1.7, 4.1, 1.35, [({"t": h, "b": True, "s": 16, "c": NAVY},), b], size=14)
foot(s, "Curvas: Lowara e-NSC 50 Hz, pág. 43 (clase A). Selección: results/analisis/seleccion_bomba.csv. Verificación: engineering/MEMORIA_CALCULO.md.")
notes(s, "Integrante 1", f"La 150-250/300 gastaría menos pero envejecida se queda con {V['sel250_mo']} m de margen; la 150-315/370 quema {V['sel_diff']} kW extra en válvulas. Elegimos la intermedia.")

# 6 · respaldo con P2
s = prs.slides.add_slide(BLANK); bg(s, WHITE)
title(s, "Si P1 cae, P2 sostiene dos toboganes, no tres", "El motor ejecutó EPANET en " + V["s3_nopt"] + " opciones y descartó las que salen de la ventana")
k3 = json.loads((ROOT / "results" / "S03" / "kpis.json").read_text())
ops = [o for o in k3["opciones"] if not o["reequilibrado"]]
cd = CategoryChartData()
cd.categories = ["+".join(x[-1] for x in o["toboganes_abiertos"]) for o in ops]
cd.add_series("Potencia de P2 [kW]", [o["P_elec_kW"] for o in ops])
gf = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(0.6), Inches(1.75), Inches(7.2), Inches(5.0), cd)
ch = gf.chart; style_chart(ch, legend=False)
ch.has_title = True; ch.chart_title.text_frame.text = "Potencia de P2 por combinación sin reequilibrar (verde = admisible)"
ch.chart_title.text_frame.paragraphs[0].runs[0].font.size = Pt(14)
pl = ch.plots[0]; pl.has_data_labels = True; pl.data_labels.font.size = Pt(12); pl.data_labels.number_format = "0.0"; pl.data_labels.number_format_is_linked = False
pl.data_labels.position = XL_LABEL_POSITION.OUTSIDE_END
for i, o in enumerate(ops):
    pt = pl.series[0].points[i]; pt.format.fill.solid(); pt.format.fill.fore_color.rgb = MINT if o["admisible"] else CORAL
ch.value_axis.has_major_gridlines = False
stat(s, 8.2, 1.75, 4.5, V["s3_best"], "", "con P2 reequilibrada: " + V["s3_kw"] + " kW, caudales " + V["s3_qA"] + " y " + V["s3_qB"] + " L/s", color=MINT)
stat(s, 8.2, 3.6, 4.5, V["s3_disp"], "%", "disponibilidad de la jornada con la recomendación (" + V["s3_nv_disp"] + " % todo abierto)")
text(s, 8.2, 5.45, 4.5, 1.3, "Todo abierto: " + V["emi_A"] + " / " + V["emi_B"] + " / " + V["emi_C"] + " L/s, los tres bajo su mínimo. TBG-B, la tobera más alta, es la que más pierde.", size=15)
foot(s, "results/S03/kpis.json · EPANET 2.2 en cada opción · margen de seguridad del 5 % dentro de cada ventana (hipótesis).")
notes(s, "Integrante 2", "Aquí está la decisión central. Rojo: alguna tobera fuera de ventana. A+B gana a igual servicio por menor energía. Mantener los tres abiertos es lo peor: 15,75 horas·tobogán con agua insuficiente.")

# 7 · fuga
s = prs.slides.add_slide(BLANK); bg(s, WHITE)
title(s, "Una fuga en un ramal afecta a todos los toboganes", "Rotura de 20 cm² en la zanja del ramal A a las 13:00; aislamiento VS-A a las 13:15 (S04)")
pic(s, "results/S04/S04_caudales.png", 0.6, 1.75, w=7.4)
stat(s, 8.4, 1.75, 4.3, V["s4_qf"], "L/s", "salen por la rotura; P1 se va a la derecha de su curva y pierde presión", color=CORAL)
stat(s, 8.4, 3.6, 4.3, V["s4_qB"], "L/s", "le quedan a TBG-B, aguas arriba de la fuga (diseño 25)")
stat(s, 8.4, 5.45, 4.3, V["s4_vol"], "m³", "perdidos en el día si no se aísla", color=CORAL)
foot(s, "results/S04/timeseries.csv · área de rotura y Cd 0,6: hipótesis (clase C).")
notes(s, "Integrante 1", f"Al cerrar VS-A, B y C recuperan {V['s4_qB2']} y {V['s4_qC2']} L/s. La disponibilidad no cambia (TBG-A queda fuera igual), pero sí el agua perdida y el riesgo: sin aislar, TBG-A opera {V['s4_fuera']} h con caudal insuficiente.")

# 8 · IA
s = prs.slides.add_slide(BLANK); bg(s, WHITE)
title(s, "El residuo físico detecta antes y explica la causa", "Medida sintética menos lo que EPANET espera para ese mismo estado de bombas y válvulas")
ia = json.loads((ROOT / "ai" / "experiments" / "resultados_ia.json").read_text())["config_completa"]["resumen"]
cd = CategoryChartData()
cd.categories = ["M0 umbrales", "M1 residuos físicos", "M2 bosque aleatorio", "Isolation Forest"]
cd.add_series("F1 en prueba (media de 3 réplicas)", [ia[m]["prueba"]["F1"]["media"] for m in ("M0_umbrales", "M1_residuos_fisicos", "M2_random_forest", "M2b_isolation_forest")])
gf = s.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED, Inches(0.6), Inches(1.75), Inches(7.2), Inches(4.6), cd)
ch = gf.chart; style_chart(ch, legend=False)
ch.has_title = True; ch.chart_title.text_frame.text = "F1 de detección (0-1), datos sintéticos, división por episodio"
ch.chart_title.text_frame.paragraphs[0].runs[0].font.size = Pt(14)
pl = ch.plots[0]; pl.has_data_labels = True; pl.data_labels.number_format = "0.000"; pl.data_labels.number_format_is_linked = False; pl.data_labels.font.size = Pt(12)
for i, col in enumerate((MUTE, TEAL, NAVY, MUTE)):
    pt = pl.series[0].points[i]; pt.format.fill.solid(); pt.format.fill.fore_color.rgb = col
ch.value_axis.maximum_scale = 1.0; ch.value_axis.has_major_gridlines = False
stat(s, 8.2, 1.75, 4.5, "día " + V["d_m1"], "", "M1 avisa de la degradación de P1 (M0: día " + V["d_m0"] + "; fallo funcional día " + V["d_func"] + ")")
stat(s, 8.2, 3.6, 4.5, V["cal_al0"], "%", "de la jornada en alarma si el modelo no se calibra: la ventaja de M1 es optimista", color=CORAL)
text(s, 8.2, 5.45, 4.5, 1.2, "Fallo encadenado (S05): M1 separa desgaste, sesgo de FT-B y fuga. Diagnóstico correcto " + V["m1_diag"] + " %.", size=15)
foot(s, "ai/experiments/resultados_ia.json · results/S01 · results/analisis/calibracion_sintetica.json.")
notes(s, "Integrante 2", "No es un chatbot decorativo: medimos precisión, recall, falsas alarmas y retardo. Y reconocemos el límite: sin calibrar, M1 sería inservible.")

# 9 · demo
s = prs.slides.add_slide(BLANK); bg(s, NAVY)
title(s, "Demo en directo: 3D, cálculo y explicación", "Laboratorio → EPANET en vivo → escena 3D sincronizada → AquaBot con citas", dark=True)
pic(s, "assets/capturas/07_laboratorio_fuga_20cm2.png", 0.6, 1.8, w=6.0)
pic(s, "assets/capturas/11_aquabot_S03.png", 6.75, 1.8, w=6.0)
foot(s, "Capturas auténticas (assets/capturas). Plan B sin red: estas capturas, el GIF assets/demo_S03.gif y los PDF.", dark=True)
notes(s, "Ambos", "Pasos exactos y tiempos en presentation/DEMO_EN_DIRECTO.md. AquaBot responde solo con resultados y dice «no sabemos» o rechaza aprobar atracciones.")

# 10 · inversiones
s = prs.slides.add_slide(BLANK); bg(s, WHITE)
title(s, "Qué mejora compensa: medir primero, reserva después", "CAPEX = hipótesis de orden de magnitud; efectos medidos con EPANET y con la IA")
rows = [("E · Caudalímetros por ramal", V["capE"] + " €", "Diagnóstico " + V["m1_diag_min"] + " % → " + V["m1_diag"] + " %", "1.ª"),
        ("B · Reserva igual a P1", V["capB"] + " €", "Servicio el día del fallo " + V["s9_dispA"] + " % → " + V["s9_dispB"] + " %", "2.ª"),
        ("D · Variador en P1", V["capD"] + " €", "−" + V["s9_kwh"] + " kWh/temporada · VAN " + V["vanD1"] + " a " + V["vanD2"] + " €", "Condicional"),
        ("C · Ramal B en DN200", V["capC"] + " €", "P2 sigue sin abrir los tres toboganes", "Descartada")]
tbl = s.shapes.add_table(len(rows) + 1, 4, Inches(0.6), Inches(1.8), Inches(12.1), Inches(3.6)).table
for j, hdr in enumerate(("Alternativa", "CAPEX supuesto", "Efecto medido", "Prioridad")):
    tbl.cell(0, j).text = hdr
for i, r in enumerate(rows, 1):
    for j, v in enumerate(r):
        tbl.cell(i, j).text = v
for i in range(len(rows) + 1):
    for j in range(4):
        for p in tbl.cell(i, j).text_frame.paragraphs:
            for r_ in p.runs:
                r_.font.size = Pt(16); r_.font.name = BODY
for j, w in enumerate((3.4, 2.3, 4.9, 1.5)):
    tbl.columns[j].width = Inches(w)
text(s, 0.6, 5.7, 12.1, 1.0, "La seguridad es una restricción, no una moneda: ninguna opción gana por ahorrar a costa de abrir fuera de ventana.", size=16, color=NAVY, bold=True)
foot(s, "results/analisis/economia.json · Eurostat " + V["precio_e"] + " €/kWh · " + V["dias"] + " días de temporada (hipótesis).")
notes(s, "Integrante 1", "Sin caudalímetros por ramal no se puede comprobar ninguna recomendación: por eso van primero. El variador ahorra energía pero no se amortiza solo por ello con nuestros supuestos.")

# 11 · decisión
s = prs.slides.add_slide(BLANK); bg(s, NAVY)
title(s, "Decisión: sí, con condiciones", "Condiciones escritas para que alguien pueda cumplirlas y comprobarlas", dark=True)
conds = ["Antes de usarlo en una instalación real: medir presión de toberas y curva de P2, instalar caudal por ramal y calibrar con tres configuraciones",
         "Si P1 falla: arrancar P2 en ≤ 15 min y abrir solo " + V["s3_best"] + " con las consignas de reequilibrado; nunca los tres",
         "Si hay fuga en un ramal: cerrar su válvula de seccionamiento en ≤ 15 min",
         "Si un sensor esencial falla o se congela: parada y revisión",
         "Nunca abrir sin el control de rutina del agua (RD 742/2013) y la verificación de personal competente"]
for k, c in enumerate(conds):
    circ = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(0.7), Inches(1.85 + k * 0.98), Inches(0.55), Inches(0.55))
    circ.fill.solid(); circ.fill.fore_color.rgb = TEAL; circ.line.fill.background()
    circ.text_frame.text = str(k + 1); circ.text_frame.paragraphs[0].alignment = PP_ALIGN.CENTER
    circ.text_frame.paragraphs[0].runs[0].font.size = Pt(16); circ.text_frame.paragraphs[0].runs[0].font.bold = True
    text(s, 1.5, 1.82 + k * 0.98, 11.2, 0.9, c, size=17, color=WHITE)
foot(s, "Memoria §16 · reports/INFORME_DECISIONES.pdf", dark=True)
notes(s, "Integrante 2", "Respuesta en una línea: sí, con condiciones. Lo primero que haríamos: medir caudal por ramal.")

# 12 · límites
s = prs.slides.add_slide(BLANK); bg(s, WHITE)
title(s, "Lo que el prototipo es y lo que no es", "Madurez: descriptivo, predictivo y prescriptivo en simulación; todavía no es el gemelo de un parque real")
cols = [("Lo que sí demostramos", MINT, ["Modelo EPANET trazable y verificado a mano", "10 escenarios reproducibles con causas", V["n_tests"] + " pruebas automáticas pasadas", "3D sincronizado y AquaBot con citas"]),
        ("Lo que no sabemos", CORAL, ["Presión real de las toberas (cifra en la que menos confiamos)", "Datos de campo: sensores y calibración son sintéticos", "Contenido de EN 1069 y UNE-EN", "Precios reales de las mejoras"]),
        ("Lo que no decidiríamos nunca con él", NAVY, ["Abrir una atracción", "Declarar apta el agua", "Aprobar una instalación", "Actuar sobre equipos reales"])]
for k, (h, col, its) in enumerate(cols):
    card(s, 0.6 + k * 4.1, 1.85, 3.9, 4.8)
    dot = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(0.85 + k * 4.1), Inches(2.05), Inches(0.35), Inches(0.35))
    dot.fill.solid(); dot.fill.fore_color.rgb = col; dot.line.fill.background()
    text(s, 1.3 + k * 4.1, 1.98, 3.1, 0.6, h, size=17, bold=True, color=NAVY)
    text(s, 0.85 + k * 4.1, 2.7, 3.5, 3.8, [(i,) for i in its], size=15)
foot(s, "docs/LIMITACIONES.md · docs/CALIBRACION_PENDIENTE.md · docs/GUIA_DEFENSA.md (10 preguntas difíciles).")
notes(s, "Ambos", "Cerramos con los límites y abrimos preguntas. Cada uno indica sus aportaciones reales (docs/REPARTO_TAREAS.md).")

# ====================================================================== diapositivas añadidas para la rúbrica (B1-B5)
import yaml  # noqa: E402
MB = json.loads((ROOT / "results" / "validacion_modelos" / "m_bomba_validacion.json").read_text())["familias"]["e-NSC 150-315"]["afinidad_generalizada"]["validacion"]
MH = json.loads((ROOT / "results" / "validacion_modelos" / "m_hid_calibracion_validacion.json").read_text())
E2E = json.loads((ROOT / "docs" / "evidencias" / "e2e_resultados.json").read_text())
es = lambda x, d=1: f"{x:.{d}f}".replace(".", ",")  # noqa: E731

# 13 · CONOPS: propósito, usuarios y servicios
s = prs.slides.add_slide(BLANK); bg(s, WHITE)
title(s, "Para quién es y qué servicio le da", "Concepto de operación: cuatro usuarios identificados y un lazo de retorno supervisado")
pic(s, "docs/cap7/figuras/fig1_ov1.png", 0.5, 1.7, w=8.6)
us = [("Operador de sala de bombas", "Recomendación segura en < 1 s cuando cae P1; la aplica con su token"),
      ("Jefe de mantenimiento", "Qué falla y dónde (maqueta): fuga estimada, P1 desgastada, sensor congelado"),
      ("Responsable de calidad", "Alerta con el umbral del RD 742/2013; decide él")]
for k, (h, b) in enumerate(us):
    card(s, 9.35, 1.75 + k * 1.62, 3.4, 1.45)
    text(s, 9.5, 1.82 + k * 1.62, 3.15, 1.35, [({"t": h, "b": True, "s": 15, "c": NAVY},), b], size=13)
foot(s, "docs/cap7/01_CONOPS.md · capacidades CAP-01..07 · objetivos priorizados: seguridad > servicio > mantenimiento > dato > energía.")
notes(s, "Integrante 1", "Empezamos por el usuario, no por la tecnología. Cada servicio responde a una persona concreta. El lazo de vuelta existe, pero siempre lo confirma un operador: son atracciones con personas dentro.")

# 14 · arquitectura
s = prs.slides.add_slide(BLANK); bg(s, WHITE)
title(s, "Arquitectura: un conector, un lago, un motor físico", "Activo → MQTT (usuario, ACL, TLS) → conector único → lago en bruto → EPANET → servicios → panel")
pic(s, "docs/cap7/figuras/fig2_arquitectura.png", 0.5, 1.7, w=8.9)
pr = [("Lago antes de procesar", "Todo mensaje se guarda en bruto, también los rechazados"),
      ("Seguro por defecto", "Sin anónimos; mínimo privilegio; la prueba de ACL destapó una fuga de mensajes retenidos en amqtt y la corregimos"),
      ("Una sola verdad física", "EPANET 2.2 da el valor esperado de cada señal y evalúa cada opción")]
for k, (h, b) in enumerate(pr):
    card(s, 9.6, 1.75 + k * 1.62, 3.15, 1.45)
    text(s, 9.75, 1.82 + k * 1.62, 2.9, 1.35, [({"t": h, "b": True, "s": 15, "c": NAVY},), b], size=12)
foot(s, "docs/cap7/03_DOCUMENTO_DISENO.md (principios, componentes, flujos, alternativas descartadas) · docs/cap7/04 (interfaces, V/Q/K).")
notes(s, "Integrante 2", "Elegimos MQTT por su testamento y su QoS; OPC UA sería la opción para un PLC real y solo cambiaría el conector. Llevarlo a contenedores Linux destapó una carrera entre hilos en EPANET que podía tumbar el gemelo: la corregimos con un cerrojo y lo probamos 3 veces.")

# 15 · modelos validados
s = prs.slides.add_slide(BLANK); bg(s, WHITE)
title(s, "Dos modelos validados con datos que no usaron para ajustarse", "M-BOMBA con datos reales del fabricante; M-HID con el activo, en configuraciones nuevas")
pic(s, "results/validacion_modelos/m_bomba_validacion.png", 0.5, 1.75, w=6.4)
pic(s, "results/validacion_modelos/m_hid_validacion.png", 6.95, 1.75, w=5.85)
stat(s, 0.6, 4.35, 3.0, es(MB["error_max_pct"], 2), "%", "error máx. de M-BOMBA en el rodete /370 (catálogo, no usado)", color=MINT)
stat(s, 3.75, 4.35, 3.0, es(MB["RMSE_m"], 2), "m", "RMSE de M-BOMBA (criterio: ≤ 5 % de H)")
stat(s, 7.0, 4.35, 2.8, es(MH["calibrado_validacion"]["FT-A"]["RMSE"], 2), "L/s", "RMSE caudal tobogán A, 4 configuraciones nuevas", color=MINT)
stat(s, 9.95, 4.35, 2.8, es(MH["nominal_validacion"]["FT-TOT"]["RMSE"], 1), "L/s", "error del modelo SIN calibrar (caudal total)", color=CORAL)
foot(s, "results/validacion_modelos/ · M-HID: activo simulado (sintético), criterios fijados antes de ejecutar · docs/cap7/06_FICHAS_MODELOS.md.")
notes(s, "Integrante 1", "El dato real que tenemos es el catálogo del fabricante: validamos la curva de un rodete que el ajuste no vio. Confesión: primero probamos un polinomio de grado 2 y falló; elegimos el 3 con una regla solo de calibración, pero ya habíamos visto la validación. El modelo hidráulico se valida contra el simulador, no contra un parque real.")

# 16 · demo en vivo de extremo a extremo
s = prs.slides.add_slide(BLANK); bg(s, NAVY)
title(s, "Demo en vivo: del activo al operador y de vuelta", "Activo → bróker → conector → lago → EPANET → diagnóstico → recomendación → operador → comando → activo", dark=True)
pic(s, "assets/capturas/12_en_vivo_recomendacion.png", 0.6, 1.75, w=7.3)
pasos = [f"1 · Normal: 0 alarmas en 60 s (medida = modelo)",
         f"2 · Provocamos el disparo de P1 → alerta en {es(E2E['E2E-02_disparo_P1']['t_alerta_s'])} s",
         "3 · Recomendación EPANET: P2 + A + B → el operador la aplica → el activo la ejecuta",
         f"4 · Fuga de 20 cm² → diagnóstico en {es(E2E['E2E-03_fuga_A']['t_diagnostico_s'])} s, fuga estimada {es(E2E['E2E-03_fuga_A']['fuga_estimada']['caudal_fuga_estimado_Ls'])} L/s",
         f"5 · Cortamos la red → datos BAD, recomendaciones suspendidas; al volver, {E2E['E2E-05_corte']['lecturas_reenviadas_en_historico']} lecturas reenviadas"]
text(s, 8.15, 1.75, 4.6, 4.9, [(p,) for p in pasos], size=14, color=WHITE)
foot(s, "Guion: presentation/DEMO_EN_DIRECTO.md · tiempos medidos: docs/evidencias/e2e_resultados.json · plan B: capturas y GIF.", dark=True)
notes(s, "Ambos", "Dos ventanas: el panel del ACTIVO (puerto 8766), que hace de planta, y el GEMELO (8765). Lo que el modelo aporta y los datos crudos no: el valor esperado de cada señal, la causa, el caudal de fuga y la configuración segura.")

# 17 · madurez y reflexión crítica
s = prs.slides.add_slide(BLANK); bg(s, WHITE)
title(s, "Madurez 4 de 5, sobre un activo simulado", "Gemelo con lazo cerrado supervisado; frente a un parque real hoy sería solo un modelo digital")
niveles = [("0", "modelo sin datos"), ("1", "descriptivo · sombra"), ("2", "diagnóstico"), ("3", "predictivo"), ("4", "prescriptivo + lazo supervisado"), ("5", "autónomo")]
for k, (n, d) in enumerate(niveles):
    on = k <= 4
    c = card(s, 0.6 + k * 2.05, 1.8, 1.9, 1.3, fill=TEAL if k == 4 else (PALE if on else RGBColor(0xF4, 0xF4, 0xF4)))
    text(s, 0.7 + k * 2.05, 1.85, 1.7, 1.2, [({"t": n, "s": 28, "b": True, "c": WHITE if k == 4 else NAVY},), ({"t": d, "s": 12, "c": WHITE if k == 4 else INK},)], align=PP_ALIGN.CENTER)
lec = [("Errores que cometimos", ["Agua que «entraba» por las toberas con las bombas paradas", "El variador no actuaba: un [STATUS] lo anulaba", "Sin calibrar, el detector daba alarma el 99,7 % del tiempo"]),
       ("Lo que aprendimos", ["Probar contra lo que debería fallar (ACL, retenidos)", "Validar con datos que el ajuste no vio, y declararlo", "La seguridad es una restricción, no un peso"]),
       ("Evolución propuesta", ["Caudalímetros por ramal y pasarela OPC UA → MQTT", "Calibrar con una campaña real de 3 configuraciones", "Probar el despliegue en otra máquina y en contenedores"])]
for k, (h, its) in enumerate(lec):
    card(s, 0.6 + k * 4.1, 3.35, 3.9, 3.4)
    text(s, 0.8 + k * 4.1, 3.45, 3.5, 3.2, [({"t": h, "b": True, "s": 16, "c": NAVY},)] + [(i,) for i in its], size=13)
foot(s, "Escala de trabajo 0-5 propia (la de la guía no estaba disponible) · docs/cap7/01_CONOPS.md §1.7-1.8 · docs/REGISTRO_EJECUCION.md.")
notes(s, "Integrante 2", "Kritzinger (2018): sombra = datos automáticos hacia el modelo; gemelo = también de vuelta. El nuestro vuelve, pero solo con confirmación humana. Y todo es sobre un simulador.")

# 18-19 · anexo (oculto en la proyección)
s = prs.slides.add_slide(BLANK); bg(s, NAVY)
title(s, "Anexo para preguntas", "Diapositivas ocultas en la proyección; se muestran si nos preguntan", dark=True)
notes(s, "Ambos", "Anexo: datos y normas, recirculación, selección de bomba y fuga en detalle.")

# orden final: relato de 12 diapositivas + anexo oculto
orden = [0, 1, 12, 13, 14, 5, 7, 15, 16, 9, 10, 11, 17, 3, 2, 4, 6]
lst = prs.slides._sldIdLst
ids = list(lst)
for el in ids:
    lst.remove(el)
for i in orden:
    lst.append(ids[i])
for i, el in enumerate(ids):  # la antigua diapositiva de demo (capturas estáticas) se sustituye por la demo en vivo
    if i not in orden:
        prs.part.drop_rel(el.rId)
for sl in list(prs.slides)[12:]:
    sl._element.set("show", "0")

out = ROOT / "presentation" / "AquaTwin_Presentacion.pptx"
prs.save(out)
print("guardado", out, len(prs.slides), "diapositivas")
