"""Genera presentation/AquaTwin_Presentacion.pptx: exposición de 5-7 minutos (máximo 7) con demo en vivo.

Estilo pedido por el equipo: colores de agua (aguamarina y azules), poco texto por diapositiva y más diapositivas,
de modo que toda la información se pueda leer y no haya que memorizar nada. Cada diapositiva lleva en sus notas la
frase exacta que se dice. Todas las cifras salen de los resultados (reports/valores_informe.json, results/, docs/evidencias/).
Uso: .venv/bin/python presentation/build_presentation.py
"""
from __future__ import annotations

import json
from pathlib import Path

from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
V = json.loads((ROOT / "reports" / "valores_informe.json").read_text())
MB = json.loads((ROOT / "results/validacion_modelos/m_bomba_validacion.json").read_text())["familias"]["e-NSC 150-315"]["afinidad_generalizada"]["validacion"]
MH = json.loads((ROOT / "results/validacion_modelos/m_hid_calibracion_validacion.json").read_text())
E2E = json.loads((ROOT / "docs/evidencias/e2e_resultados.json").read_text())
EST = json.loads((ROOT / "docs/evidencias/estabilidad.json").read_text())
N_TESTS = V["n_tests"]
es = lambda x, d=1: f"{x:.{d}f}".replace(".", ",")  # noqa: E731

# ------------------------------------------------------------------ paleta «agua»
DEEP = RGBColor(0x07, 0x2B, 0x3D)      # azul abisal (fondos oscuros)
OCEAN = RGBColor(0x00, 0x6D, 0x77)     # azul océano
AQUA = RGBColor(0x2E, 0xC4, 0xB6)      # aguamarina (acento dominante)
LAGOON = RGBColor(0x83, 0xE8, 0xD8)    # aguamarina clara
SKY = RGBColor(0x4C, 0xC9, 0xF0)       # azul cielo
FOAM = RGBColor(0xEA, 0xF8, 0xF6)      # espuma (fondo claro)
INK = RGBColor(0x0B, 0x2A, 0x36)       # texto
MUTE = RGBColor(0x4E, 0x6E, 0x78)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
CORAL = RGBColor(0xFF, 0x6B, 0x6B)     # solo para avisos
SUN = RGBColor(0xFF, 0xB7, 0x03)
FONT = "Calibri"

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
BLANK = prs.slide_layouts[6]


def nueva(fondo=FOAM):
    s = prs.slides.add_slide(BLANK)
    f = s.background.fill
    f.solid()
    f.fore_color.rgb = fondo
    return s


def texto(s, x, y, w, h, contenido, size=20, color=INK, bold=False, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, name=None):
    tb = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    if name:
        tb.name = name
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = Inches(0.04)
    tf.margin_top = tf.margin_bottom = Inches(0.02)
    paras = contenido if isinstance(contenido, list) else [contenido]
    for i, p in enumerate(paras):
        para = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        para.alignment = align
        para.space_after = Pt(4)
        for seg in (p if isinstance(p, tuple) else (p,)):
            r = para.add_run()
            if isinstance(seg, dict):
                r.text = seg["t"]
                r.font.size = Pt(seg.get("s", size))
                r.font.bold = seg.get("b", bold)
                r.font.color.rgb = seg.get("c", color)
            else:
                r.text = seg
                r.font.size = Pt(size)
                r.font.bold = bold
                r.font.color.rgb = color
            r.font.name = FONT
    return tb


def titulo(s, t, sub=None, oscuro=False):
    texto(s, 0.6, 0.35, 12.1, 0.9, t, size=34, bold=True, color=WHITE if oscuro else DEEP, name="Título")
    if sub:
        texto(s, 0.6, 1.2, 12.1, 0.5, sub, size=18, color=LAGOON if oscuro else OCEAN, name="Subtítulo")


def caja(s, x, y, w, h, fill=WHITE, radio=0.12):
    sh = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    sh.adjustments[0] = radio
    sh.fill.solid()
    sh.fill.fore_color.rgb = fill
    sh.line.fill.background()
    sh.shadow.inherit = False
    return sh


def gota(s, x, y, d, etiqueta, fill=AQUA, color=WHITE, size=20):
    """Motivo visual: «gota» circular con un número o una palabra."""
    c = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x), Inches(y), Inches(d), Inches(d))
    c.fill.solid()
    c.fill.fore_color.rgb = fill
    c.line.fill.background()
    c.shadow.inherit = False
    tf = c.text_frame
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = etiqueta
    r.font.size = Pt(size)
    r.font.bold = True
    r.font.color.rgb = color
    r.font.name = FONT
    return c


def cifra(s, x, y, w, valor, unidad, etiqueta, color=OCEAN, fondo=WHITE, tam=54):
    caja(s, x, y, w, 2.1, fill=fondo)
    texto(s, x + 0.2, y + 0.15, w - 0.4, 1.1, ({"t": valor, "s": tam, "b": True, "c": color}, {"t": f" {unidad}" if unidad else "", "s": 22, "c": MUTE}),
          align=PP_ALIGN.CENTER)
    texto(s, x + 0.2, y + 1.25, w - 0.4, 0.8, etiqueta, size=16, color=INK, align=PP_ALIGN.CENTER)


def fuente(s, t, oscuro=False):
    texto(s, 0.6, 6.95, 12.1, 0.35, t, size=10, color=LAGOON if oscuro else MUTE, name="Fuente")


def notas(s, quien, t):
    s.notes_slide.notes_text_frame.text = f"[{quien}] {t}"


def imagen(s, ruta, x, y, w=None, h=None):
    return s.shapes.add_picture(str(ROOT / ruta), Inches(x), Inches(y), width=Inches(w) if w else None, height=Inches(h) if h else None)


def flecha(s, x, y, w=0.55, color=AQUA):
    a = s.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(x), Inches(y), Inches(w), Inches(0.45))
    a.fill.solid()
    a.fill.fore_color.rgb = color
    a.line.fill.background()
    a.shadow.inherit = False


def barras(s, x, y, w, h, cats, vals, colores, fmt="0.00", maximo=None):
    cd = CategoryChartData()
    cd.categories = cats
    cd.add_series("valor", vals)
    ch = s.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED, Inches(x), Inches(y), Inches(w), Inches(h), cd).chart
    ch.has_legend = False
    ch.font.size = Pt(16)
    ch.font.name = FONT
    ch.font.color.rgb = INK
    pl = ch.plots[0]
    pl.gap_width = 60
    pl.has_data_labels = True
    pl.data_labels.number_format = fmt
    pl.data_labels.number_format_is_linked = False
    pl.data_labels.font.size = Pt(18)
    pl.data_labels.font.bold = True
    pl.data_labels.position = XL_LABEL_POSITION.OUTSIDE_END
    for i, c in enumerate(colores):
        pt = pl.series[0].points[i]
        pt.format.fill.solid()
        pt.format.fill.fore_color.rgb = c
    va = ch.value_axis
    va.has_major_gridlines = False
    va.visible = False
    va.minimum_scale = 0
    if maximo:
        va.maximum_scale = maximo
    ch.category_axis.format.line.fill.background()
    return ch


def tres_tarjetas(s, items, y=1.6, alto=4.4):
    for k, (h, t, c, simbolo) in enumerate(items):
        x = 0.6 + k * 4.15
        caja(s, x, y, 3.95, alto)
        gota(s, x + 1.4, y + 0.25, 1.1, simbolo, fill=c, size=30)
        texto(s, x + 0.2, y + 1.55, 3.55, 0.9, h, size=22, bold=True, color=DEEP, align=PP_ALIGN.CENTER)
        texto(s, x + 0.2, y + 2.45, 3.55, 1.8, t, size=18, align=PP_ALIGN.CENTER)


A, N = "Alejandro", "Nicolás"

# 1 · portada ---------------------------------------------------------------------------------------------
s = nueva(DEEP)
for xx, yy, dd, cc in ((10.6, 0.6, 2.2, OCEAN), (11.9, 2.4, 1.1, AQUA), (10.2, 3.2, 0.7, SKY)):
    gota(s, xx, yy, dd, "", fill=cc)
texto(s, 0.8, 1.3, 9.5, 0.5, "GEMELOS DIGITALES · PROYECTO FINAL", size=16, color=LAGOON, bold=True)
texto(s, 0.8, 1.9, 9.5, 1.3, "AquaTwin Sentinel", size=66, bold=True, color=WHITE)
texto(s, 0.8, 3.3, 9.0, 1.2, "El gemelo digital de los toboganes de un parque acuático", size=28, color=LAGOON)
texto(s, 0.8, 5.0, 11.0, 1.0, ["Alejandro Varela García · Nicolás Bentosinos Bouchot",
                               ({"t": "Prototipo académico · parque ficticio en Galicia · datos simulados", "s": 16, "c": SKY},)], size=20, color=WHITE)
notas(s, A, "Somos Alejandro y Nicolás. Presentamos AquaTwin Sentinel, el gemelo digital de la zona de toboganes de un parque acuático. Es un prototipo académico: el parque es ficticio y los datos de la planta son simulados.")

# 2 · el problema -----------------------------------------------------------------------------------------
s = nueva()
titulo(s, "Si falla la bomba en pleno agosto, ¿qué hacemos?")
imagen(s, "assets/capturas/02_S03_respaldo_toboganes_3D.png", 0.6, 1.5, w=7.4)
for k, (n, t) in enumerate((("1", "bomba principal (P1) para todo"), ("3", "toboganes, cada uno con su caudal seguro"), ("1", "bomba de reserva (P2), más pequeña"))):
    gota(s, 8.4, 1.65 + k * 1.6, 1.1, n, fill=[OCEAN, AQUA, SKY][k], size=34)
    texto(s, 9.7, 1.8 + k * 1.6, 3.2, 1.0, t, size=20, anchor=MSO_ANCHOR.MIDDLE)
fuente(s, "Escena 3D del gemelo (captura real). Solo la zona de toboganes está calculada; el resto del parque es decorado.")
notas(s, A, "Una sola bomba alimenta los tres toboganes. Hay una reserva, pero es más pequeña. La pregunta es qué hacer si falla la principal en plena temporada.")

# 3 · el riesgo -------------------------------------------------------------------------------------------
s = nueva()
titulo(s, "«Arrancar la reserva y abrirlo todo» no funciona", "Lo dice el modelo físico, no ningún sensor")
cifra(s, 0.8, 2.1, 3.7, "0 de 3", "", "toboganes con caudal seguro si P2 los alimenta a todos", color=CORAL)
cifra(s, 4.8, 2.1, 3.7, V["s2_disp"], "%", "del servicio del día si no hacemos nada", color=CORAL)
cifra(s, 8.8, 2.1, 3.7, V["s3_nv_fuera"], "h", "de toboganes con agua insuficiente si lo abrimos todo", color=SUN)
texto(s, 0.8, 4.8, 11.7, 1.2, "Necesitamos saber, en minutos y con cifras, qué abrir y qué cerrar.", size=26, bold=True, color=OCEAN, align=PP_ALIGN.CENTER)
fuente(s, "Escenarios S02 y S03 (results/S02, results/S03), calculados con EPANET 2.2.")
notas(s, A, "Lo intuitivo, arrancar la reserva y dejarlo todo abierto, deja los tres toboganes sin su caudal seguro. Sin hacer nada, el servicio del día cae al 38,9 %. Necesitamos decidir rápido y con cifras.")

# 4 · usuarios --------------------------------------------------------------------------------------------
s = nueva()
titulo(s, "Cuatro usuarios, cada uno con su servicio")
us = [("Operador de sala de bombas", "Recibe la configuración segura y la aplica con un clic", OCEAN),
      ("Jefe de mantenimiento", "Sabe qué falla y dónde: fuga, bomba gastada, sensor roto", AQUA),
      ("Responsable de calidad del agua", "Alerta con el umbral del RD 742/2013; decide él", SKY),
      ("Dirección técnica", "Compara inversiones con cifras antes de gastar", DEEP)]
for k, (u, t, c) in enumerate(us):
    x = 0.6 + k * 3.1
    caja(s, x, 1.7, 2.9, 4.3)
    gota(s, x + 0.95, 1.95, 1.0, str(k + 1), fill=c, size=30)
    texto(s, x + 0.15, 3.15, 2.6, 1.0, u, size=20, bold=True, color=DEEP, align=PP_ALIGN.CENTER)
    texto(s, x + 0.15, 4.25, 2.6, 1.6, t, size=17, align=PP_ALIGN.CENTER)
fuente(s, "Concepto de operación: docs/cap7/01_CONOPS.md.")
notas(s, A, "Empezamos por las personas. El operador recibe qué hacer, mantenimiento sabe qué falla y dónde, calidad del agua recibe sus alertas y dirección compara inversiones.")

# 5 · cómo funciona ---------------------------------------------------------------------------------------
s = nueva()
titulo(s, "Cómo funciona: del agua al operador, y de vuelta", "27 señales cada 2 segundos, cada una con su valor, su calidad y su hora")
pasos = [("Planta", "simulada", OCEAN), ("MQTT", "mensajería segura", SKY), ("Gemelo", "modelo EPANET", AQUA), ("Aviso", "qué hacer", OCEAN), ("Operador", "confirma", DEEP)]
for k, (t, sub, c) in enumerate(pasos):
    x = 0.7 + k * 2.55
    gota(s, x, 2.2, 1.7, t, fill=c, size=20)
    texto(s, x - 0.3, 4.05, 2.3, 0.5, sub, size=17, color=MUTE, align=PP_ALIGN.CENTER)
    if k < 4:
        flecha(s, x + 1.8, 2.85)
caja(s, 1.5, 5.0, 10.3, 0.95, fill=DEEP)
texto(s, 1.6, 5.05, 10.1, 0.85, "↩  La orden vuelve a la planta solo si el operador la confirma", size=22, bold=True, color=LAGOON, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
fuente(s, "Diseño: docs/cap7/03_DOCUMENTO_DISENO.md · interfaces y catálogo de señales: docs/cap7/04.")
notas(s, N, "La planta, aquí simulada, envía 27 señales cada dos segundos por MQTT. El gemelo las compara con lo que dice el modelo físico y avisa. Si recomienda algo, solo vuelve a la planta cuando el operador lo confirma.")

# 6 · por dentro ------------------------------------------------------------------------------------------
s = nueva()
titulo(s, "Por dentro: conector, lago de datos y modelo")
imagen(s, "docs/cap7/figuras/fig2_arquitectura.png", 0.6, 1.5, w=8.6)
for k, (h, t) in enumerate((("Todo se guarda", "cada mensaje, antes de procesarlo"), ("Seguro", "usuario, permisos y cifrado"), ("Un solo motor", "EPANET 2.2 para todo"))):
    caja(s, 9.6, 1.5 + k * 1.75, 3.1, 1.55)
    texto(s, 9.75, 1.6 + k * 1.75, 2.8, 1.4, [({"t": h, "b": True, "s": 20, "c": OCEAN},), t], size=17)
fuente(s, "Fig. 2 de la documentación técnica (capas, componentes y principios de diseño).")
notas(s, N, "Por dentro hay un único conector con la planta, un lago donde se guarda todo lo que llega y un único motor físico, EPANET. La comunicación tiene usuarios, permisos y cifrado.")

# 7 · modelo físico ---------------------------------------------------------------------------------------
s = nueva()
titulo(s, "El modelo calcula lo que la planta debería medir")
imagen(s, "engineering/P_ID/pid_zona_toboganes.png", 0.6, 1.4, w=7.6)
cifra(s, 8.6, 1.5, 4.1, V["qP1"], "L/s", "da la bomba principal")
cifra(s, 8.6, 3.85, 4.1, V["e0"].split(",")[0], "kWh/día", "consumo en un día normal")
fuente(s, "Esquema P&ID generado con los mismos identificadores que el modelo · caso base S00, EPANET 2.2.")
notas(s, A, "Este es el modelo de la zona con EPANET. En un día normal la bomba principal da 104 litros por segundo y el sistema consume unos 286 kWh al día.")

# 8 · validación con datos reales ------------------------------------------------------------------------
s = nueva()
titulo(s, "Validado con datos reales del fabricante", "Ajustamos la curva de la bomba y la probamos con un rodete que el ajuste nunca vio")
imagen(s, "results/validacion_modelos/m_bomba_validacion.png", 0.6, 1.9, w=7.6)
cifra(s, 8.6, 1.9, 4.1, es(MB["error_max_pct"], 2), "%", "error máximo en datos nuevos", color=AQUA)
cifra(s, 8.6, 4.25, 4.1, "≤ 5", "%", "era nuestro criterio de aceptación")
fuente(s, "Catálogo Lowara e-NSC, pág. 43 (dato real) · ficha M-BOMBA en docs/cap7/06_FICHAS_MODELOS.md.")
notas(s, A, "El dato real que tenemos es el catálogo del fabricante de la bomba. Probamos nuestro modelo con un tamaño de rodete que no usamos para ajustarlo y el error máximo fue de menos del 1 %.")

# 9 · calibración ----------------------------------------------------------------------------------------
s = nueva()
titulo(s, "Calibrar el modelo con los datos de la planta", "Error medio en configuraciones nuevas (caudal total)")
nom, cal = MH["nominal_validacion"]["FT-TOT"]["RMSE"], MH["calibrado_validacion"]["FT-TOT"]["RMSE"]
barras(s, 0.8, 1.9, 7.4, 3.8, ["Calibrado", "Sin calibrar"], [cal, nom], [AQUA, CORAL], fmt='0.00" L/s"', maximo=nom * 1.3)
cifra(s, 8.7, 2.0, 4.0, f"{round(nom / cal)}×", "", "menos error tras calibrar", color=AQUA)
texto(s, 8.7, 4.4, 4.0, 1.5, "Validado en 4 configuraciones que no se usaron para calibrar", size=18, color=MUTE, align=PP_ALIGN.CENTER)
fuente(s, "Campaña de calibración por MQTT · results/validacion_modelos/m_hid_calibracion_validacion.json · datos del activo simulado.")
notas(s, A, f"Calibramos el modelo con los datos que llegan de la planta y lo comprobamos en cuatro configuraciones nuevas. El error baja de {es(nom)} a {es(cal, 2)} litros por segundo.")

# 10 · detectar ------------------------------------------------------------------------------------------
s = nueva()
titulo(s, "Comparar con el modelo detecta mejor", "Puntuación F1 (de 0 a 1) detectando fallos simulados")
ia = [float(V["m0_f1"].replace(",", ".")), float(V["m2_f1"].replace(",", ".")), float(V["m1_f1"].replace(",", "."))]
barras(s, 0.8, 1.9, 8.0, 4.0, ["Umbrales fijos", "Aprendizaje automático", "Residuo frente al modelo"], ia, [MUTE, SKY, AQUA], fmt="0.000", maximo=1.15)
cifra(s, 9.2, 2.0, 3.5, "día " + V["d_m1"], "", f"aviso del desgaste de la bomba (umbrales: día {V['d_m0']})", color=AQUA)
fuente(s, "ai/experiments/resultados_ia.json · 3 réplicas · episodios de entrenamiento y prueba separados · datos sintéticos.")
notas(s, N, "Comparamos tres formas de detectar fallos. La mejor es comparar cada medida con lo que espera el modelo: acierta mucho más y avisa del desgaste de la bomba el día 2, frente al día 30 de los umbrales.")

# 11 · decidir -------------------------------------------------------------------------------------------
s = nueva()
titulo(s, "Si falla P1, el gemelo elige la mejor opción segura", f"Prueba {V['s3_nopt']} combinaciones con EPANET en menos de 1 segundo")
cifra(s, 0.8, 1.9, 3.8, V["s3_best"], "", "toboganes abiertos con la reserva P2", color=AQUA)
cifra(s, 4.8, 1.9, 3.8, V["s3_disp"], "%", "de servicio con la recomendación", color=OCEAN)
cifra(s, 8.8, 1.9, 3.8, V["s2_disp"], "%", "sin hacer nada", color=CORAL)
texto(s, 0.8, 4.5, 11.8, 1.0, "Nunca elige una opción que saque un tobogán de su caudal seguro, aunque gaste menos.", size=22, bold=True, color=DEEP, align=PP_ALIGN.CENTER)
fuente(s, "Motor de decisión con restricciones duras · escenario S03 · results/S03/kpis.json.")
notas(s, N, "Si cae la bomba principal, el gemelo prueba catorce combinaciones con el modelo y elige abrir A y B con la reserva. El servicio sube del 38,9 % al 77,8 %. La seguridad va siempre primero.")

# 12 · fuga ----------------------------------------------------------------------------------------------
s = nueva()
f3 = E2E["E2E-03_fuga_A"]
titulo(s, "Ve una fuga que ningún sensor mide")
imagen(s, "assets/capturas/14_maqueta_fuga.png", 0.6, 1.4, w=7.2)
cifra(s, 8.2, 1.5, 4.5, es(f3["fuga_estimada"]["caudal_fuga_estimado_Ls"]), "L/s", f"fuga estimada (real: {es(f3['fuga_real_Ls_segun_activo'])} L/s)", color=AQUA)
cifra(s, 8.2, 3.85, 4.5, es(f3["t_diagnostico_s"], 0), "s", "hasta el diagnóstico, con su ubicación en la maqueta 3D", color=OCEAN)
fuente(s, "Prueba de extremo a extremo E2E-03 (docs/evidencias/e2e_resultados.json) · maqueta glTF con los mismos identificadores.")
notas(s, N, "Si se rompe una tubería, el gemelo lo detecta en segundos, estima cuánto se pierde aunque ningún sensor lo mida y la marca en la maqueta 3D. Después recomienda aislar ese ramal.")

# 13 · demo en vivo -------------------------------------------------------------------------------------
s = nueva(DEEP)
titulo(s, "Demo en vivo", "La planta a la izquierda, el gemelo a la derecha", oscuro=True)
imagen(s, "assets/capturas/12_en_vivo_recomendacion.png", 0.6, 1.8, w=7.0)
dem = [("1", "Todo normal: medidas = modelo"), ("2", "Fallo de P1 → recomendación"), ("3", "El operador la aplica"), ("4", "Cortamos la red → no recomienda")]
for k, (n, t) in enumerate(dem):
    gota(s, 8.0, 1.9 + k * 1.2, 0.85, n, fill=[AQUA, SKY, AQUA, CORAL][k], color=DEEP if k != 3 else WHITE, size=24)
    texto(s, 9.05, 1.97 + k * 1.2, 3.8, 0.75, t, size=20, color=WHITE, anchor=MSO_ANCHOR.MIDDLE)
fuente(s, "Guion: presentation/DEMO_EN_DIRECTO.md · si falla algo: capturas reales en assets/capturas.", oscuro=True)
notas(s, "Ambos", "Hacemos la demo siguiendo los cuatro pasos de la diapositiva (DEMO_EN_DIRECTO.md). Duración: 1 minuto y 45 segundos.")

# 13 bis · demo grabada (plan B, OCULTA: solo se muestra si la demo en directo falla) -------------------------
VIDEO = ROOT / "presentation" / "demo" / "demo_aquatwin.mp4"
indice_demo_grabada = None
if VIDEO.exists():
    s = nueva(DEEP)
    titulo(s, "Demo grabada (plan B)", "Grabación real del sistema: solo si la demo en directo falla", oscuro=True)
    poster = ROOT / "presentation" / "demo" / "control_paso_3.png"
    s.shapes.add_movie(str(VIDEO), Inches(1.67), Inches(1.7), Inches(10.0), Inches(5.625), poster_frame_image=str(poster) if poster.exists() else None, mime_type="video/mp4")
    notas(s, "Ambos", "Plan B: reproducir el vídeo (61 s) y leer presentation/LOCUCION_DEMO.md siguiendo los subtítulos.")
    indice_demo_grabada = len(prs.slides) - 1

# 14 · robusto -------------------------------------------------------------------------------------------
s = nueva()
c5 = E2E["E2E-05_corte"]
titulo(s, "Si algo falla, el gemelo no se inventa nada")
tres_tarjetas(s, [("Se corta la red", f"En {es(c5['t_deteccion_s'])} s marca los datos como no fiables y deja de recomendar", CORAL, "!"),
                  ("Un sensor se congela", f"Lo detecta en {es(E2E['E2E-04_FT-B_congelado']['t_deteccion_s'], 0)} s y avisa a mantenimiento", SUN, "!"),
                  ("Alguien sin permiso", "No puede enviar órdenes: usuario, permisos y cifrado", OCEAN, "✕")])
fuente(s, "Pruebas E2E-04, E2E-05 y E2E-06 · prueba de seguridad del bróker 7/7 (docs/evidencias).")
notas(s, N, "Si se corta la red, el gemelo lo detecta enseguida y deja de recomendar, porque sin datos fiables no decide. Si un sensor se congela, avisa. Y nadie sin permiso puede mandar órdenes.")

# 15 · probado -------------------------------------------------------------------------------------------
s = nueva()
titulo(s, "Todo está probado, y se puede repetir")
cifra(s, 0.6, 1.6, 2.9, N_TESTS, "", "pruebas automáticas superadas", color=AQUA)
cifra(s, 3.7, 1.6, 2.9, "7/7", "", "casos de extremo a extremo", color=OCEAN)
cifra(s, 6.8, 1.6, 2.9, str(EST["muestras_con_alarma"]), "", f"falsas alarmas en {int(EST['minutos'])} minutos", color=AQUA)
cifra(s, 9.9, 1.6, 2.9, "32/32", "", "requisitos cumplidos", color=OCEAN)
caja(s, 0.6, 4.2, 12.2, 1.6, fill=DEEP)
texto(s, 0.8, 4.3, 11.8, 1.4, ["Funciona en nuestro ordenador y en contenedores Linux (Docker)",
                               ({"t": "Al probarlo encontramos y corregimos 4 fallos reales", "s": 18, "c": LAGOON},)], size=22, bold=True, color=WHITE,
      align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
fuente(s, "docs/INFORME_PRUEBAS.md · matriz de verificación docs/cap7/08b · evidencias en docs/evidencias.")
notas(s, N, f"Todo lo que contamos tiene una prueba que se puede volver a ejecutar: {N_TESTS} pruebas automáticas, siete casos de principio a fin, diez minutos sin falsas alarmas y los 32 requisitos cumplidos.")

# 16 · madurez -------------------------------------------------------------------------------------------
s = nueva()
titulo(s, "Nivel de madurez: 4 de 5", "Sobre una planta simulada; frente a un parque real sería solo un modelo")
niv = [("0", "modelo"), ("1", "ve"), ("2", "explica"), ("3", "predice"), ("4", "recomienda"), ("5", "actúa solo")]
for k, (n, t) in enumerate(niv):
    x = 0.8 + k * 2.05
    on = k <= 4
    gota(s, x, 2.0, 1.5, n, fill=AQUA if k == 4 else (LAGOON if on else WHITE), color=DEEP, size=40)
    texto(s, x - 0.25, 3.65, 2.0, 0.6, t, size=20, bold=(k == 4), color=DEEP if on else MUTE, align=PP_ALIGN.CENTER)
caja(s, 0.8, 4.6, 11.8, 1.3)
texto(s, 1.0, 4.65, 11.4, 1.2, ["Es un gemelo, no una sombra: la información vuelve a la planta",
                               ({"t": "pero siempre la confirma una persona: son atracciones con gente dentro", "s": 18, "c": MUTE},)], size=22, bold=True, color=OCEAN,
      align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
fuente(s, "Escala de trabajo 0-5 (docs/cap7/01_CONOPS.md §1.8) · sombra frente a gemelo según Kritzinger et al. (2018).")
notas(s, N, "Estamos en el nivel 4 de 5: el gemelo ve, explica, predice y recomienda. No actúa solo a propósito: son atracciones con personas. Y todo esto es sobre una planta simulada.")

# 17 · aprendimos ----------------------------------------------------------------------------------------
s = nueva()
titulo(s, "Lo que aprendimos")
tres_tarjetas(s, [("Probar contra el fallo", "Las pruebas encontraron errores que nosotros no veíamos", OCEAN, "1"),
                  ("Calibrar es imprescindible", f"Sin calibrar, el detector daba alarma el {V['cal_al0']} % del tiempo", AQUA, "2"),
                  ("Decir los límites", "Planta simulada: el siguiente paso es medir una real", SKY, "3")])
fuente(s, "Errores y correcciones: docs/REGISTRO_EJECUCION.md · limitaciones: docs/LIMITACIONES.md.")
notas(s, A, "Aprendimos tres cosas: que hay que probar buscando el fallo, que un modelo sin calibrar no sirve para vigilar y que hay que decir claramente los límites.")

# 18 · decisión y siguientes pasos ------------------------------------------------------------------------
s = nueva(DEEP)
titulo(s, "Respuesta: sí, con condiciones", "Lo siguiente que haríamos", oscuro=True)
sig = [("1", "Medir el caudal de cada tobogán", "para comprobar cada recomendación"),
       ("2", "Una reserva igual a la bomba principal", f"servicio el día del fallo: {V['s9_dispA']} % → {V['s9_dispB']} %"),
       ("3", "Calibrar con una planta real", "tres configuraciones bastan")]
for k, (n, h, t) in enumerate(sig):
    gota(s, 0.9, 1.95 + k * 1.55, 1.05, n, fill=AQUA, color=DEEP, size=30)
    texto(s, 2.25, 1.95 + k * 1.55, 10.3, 1.2, [({"t": h, "b": True, "s": 24, "c": WHITE},), ({"t": t, "s": 18, "c": LAGOON},)])
fuente(s, "Memoria §16 e informe de decisiones (reports/) · análisis económico en results/analisis/economia.json.", oscuro=True)
notas(s, A, "Nuestra respuesta es sí, con condiciones. Lo siguiente: medir el caudal de cada tobogán, poner una reserva igual a la principal y calibrar con una planta real.")

# 19 · cierre --------------------------------------------------------------------------------------------
s = nueva(DEEP)
for xx, yy, dd, cc in ((10.9, 4.6, 2.0, OCEAN), (10.1, 5.9, 0.9, AQUA)):
    gota(s, xx, yy, dd, "", fill=cc)
texto(s, 0.8, 1.0, 11.0, 1.2, "Gracias", size=60, bold=True, color=WHITE)
texto(s, 0.8, 2.2, 11.0, 0.6, "¿Preguntas?", size=30, color=LAGOON)
cols = [("Alejandro Varela García", "Concepto de operación · modelo EPANET · calibración y validación · motor de decisión · documentación"),
        ("Nicolás Bentosinos Bouchot", "Gemelo en vivo (MQTT) · detección e IA · interfaz · pruebas y despliegue · escenarios")]
for k, (n_, t) in enumerate(cols):
    caja(s, 0.8 + k * 4.9, 3.4, 4.6, 2.3, fill=RGBColor(0x0E, 0x3E, 0x55))
    texto(s, 1.0 + k * 4.9, 3.5, 4.2, 2.1, [({"t": n_, "b": True, "s": 20, "c": AQUA},), ({"t": t, "s": 16, "c": WHITE},)])
fuente(s, "Trabajamos casi todo juntos; cada bloque lo revisó el otro (docs/REPARTO_TAREAS.md) · uso de IA declarado (docs/PROCEDENCIA_IA.md).", oscuro=True)
notas(s, "Ambos", "Cada uno resume en una frase su parte (está en la diapositiva). Gracias; quedamos a vuestra disposición para preguntas.")

# ---------------------------------------------------------------- anexo para preguntas (oculto en la proyección)
anexo_inicio = len(prs.slides)
s = nueva(DEEP)
titulo(s, "Anexo para preguntas", "Diapositivas ocultas: se muestran solo si nos preguntan", oscuro=True)
notas(s, "Ambos", "Anexo: normativa, inversiones, límites y dónde está cada cosa.")

s = nueva()
titulo(s, "Normativa consultada en la fuente")
nor = [("RD 742/2013 (piscinas)", "Vigente. El 6/11/2026 solo se derogó su disposición adicional 3.ª"),
       ("Decreto 119/2019 (Galicia)", "Aplica a las piscinas de Galicia; toboganes en zona acotada"),
       ("RD 487/2022 (legionela)", "Solo si el agua está a 24 ºC o más y hay aerosoles"),
       ("Normas EN / UNE de toboganes", "Existen, pero no hemos leído su texto: no les atribuimos umbrales")]
for k, (h, t) in enumerate(nor):
    caja(s, 0.6, 1.5 + k * 1.3, 12.1, 1.15)
    texto(s, 0.8, 1.55 + k * 1.3, 11.7, 1.05, [({"t": h, "b": True, "s": 20, "c": OCEAN},), t], size=17)
fuente(s, "legal/MATRIZ_NORMATIVA.csv (33 requisitos) · legal/INFORME_NORMATIVO.md.")
notas(s, "Ambos", "Si preguntan por normativa: leímos el BOE y el DOG; las normas de pago no las hemos leído y no les atribuimos ningún umbral.")

s = nueva()
titulo(s, "Qué inversión compensa")
inv = [("Caudalímetros por ramal", f"{V['capE']} €", "Diagnóstico mucho más fiable", "1.ª"),
       ("Reserva igual a P1", f"{V['capB']} €", f"Servicio el día del fallo {V['s9_dispA']} → {V['s9_dispB']} %", "2.ª"),
       ("Variador en P1", f"{V['capD']} €", f"Ahorra {V['s9_kwh']} kWh/temporada; no se amortiza", "Condicional"),
       ("Tubería más grande en B", f"{V['capC']} €", "No resuelve el problema", "Descartada")]
tb = s.shapes.add_table(len(inv) + 1, 4, Inches(0.6), Inches(1.5), Inches(12.1), Inches(3.6)).table
for j, h in enumerate(("Alternativa", "Coste supuesto", "Efecto medido", "Prioridad")):
    tb.cell(0, j).text = h
for i, r in enumerate(inv, 1):
    for j, v in enumerate(r):
        tb.cell(i, j).text = v
for i in range(len(inv) + 1):
    for j in range(4):
        c = tb.cell(i, j)
        c.fill.solid()
        c.fill.fore_color.rgb = OCEAN if i == 0 else (WHITE if i % 2 else FOAM)
        for p in c.text_frame.paragraphs:
            for r in p.runs:
                r.font.size = Pt(18)
                r.font.name = FONT
                r.font.bold = i == 0
                r.font.color.rgb = WHITE if i == 0 else INK
for j, w in enumerate((3.4, 2.6, 4.6, 1.5)):
    tb.columns[j].width = Inches(w)
fuente(s, "Costes = hipótesis de orden de magnitud (sin ofertas reales) · results/analisis/economia.json.")
notas(s, "Ambos", "Si preguntan por inversiones: primero medir, después la reserva; el variador ahorra energía pero no se amortiza solo por eso.")

s = nueva()
titulo(s, "Lo que el prototipo es y lo que no es")
lim = [("Sí demostramos", ["Gemelo en vivo con datos, modelo y vuelta", "Modelos validados con métrica", "Todo reproducible y probado"], AQUA),
       ("No sabemos", ["Datos de una planta real", "Texto de las normas de pago", "Costes reales de las mejoras"], SUN),
       ("Nunca decidiríamos con él", ["Abrir una atracción", "Declarar apta el agua", "Actuar sin una persona"], CORAL)]
for k, (h, its, c) in enumerate(lim):
    x = 0.6 + k * 4.15
    caja(s, x, 1.5, 3.95, 4.6)
    gota(s, x + 0.25, 1.7, 0.55, "", fill=c)
    texto(s, x + 0.95, 1.72, 2.9, 0.6, h, size=20, bold=True, color=DEEP)
    texto(s, x + 0.3, 2.55, 3.45, 3.3, [(i,) for i in its], size=18)
fuente(s, "docs/LIMITACIONES.md · docs/GUIA_DEFENSA.md (preguntas difíciles preparadas).")
notas(s, "Ambos", "Si preguntan por los límites: planta simulada, normas de pago no leídas, costes supuestos. Nunca lo usaríamos para abrir una atracción.")

s = nueva()
titulo(s, "Dónde está cada cosa")
donde = [("Documentación técnica", "reports/DOCUMENTACION_TECNICA.pdf"), ("Memoria del caso", "reports/MEMORIA_FINAL.pdf"),
         ("Código del gemelo", "backend/app/aquatwin/live/"), ("Planta simulada", "simulador/"),
         ("Pruebas", "tests/ · scripts/prueba_extremo_a_extremo.py"), ("Arrancar todo", "./scripts/arrancar_todo.sh")]
for k, (h, t) in enumerate(donde):
    col, fila = k % 2, k // 2
    caja(s, 0.6 + col * 6.15, 1.5 + fila * 1.6, 5.95, 1.4)
    texto(s, 0.8 + col * 6.15, 1.58 + fila * 1.6, 5.6, 1.25, [({"t": h, "b": True, "s": 20, "c": OCEAN},), ({"t": t, "s": 16, "c": INK},)])
fuente(s, "README.md y QUICKSTART.md explican cómo instalarlo y ejecutarlo.")
notas(s, "Ambos", "Mapa del repositorio por si piden ver algo concreto.")

for sl in list(prs.slides)[anexo_inicio:]:
    sl._element.set("show", "0")
if indice_demo_grabada is not None:
    list(prs.slides)[indice_demo_grabada]._element.set("show", "0")

out = ROOT / "presentation" / "AquaTwin_Presentacion.pptx"
prs.save(out)
ocultas = sum(1 for sl in prs.slides if sl._element.get("show") == "0")
print("guardado", out, len(prs.slides), "diapositivas;", len(prs.slides) - ocultas, "en la exposición y", ocultas, "ocultas (demo grabada + anexo)")
