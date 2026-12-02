"""Previsualización aproximada del PPTX sin PowerPoint ni LibreOffice: dibuja cada diapositiva en HTML
(posiciones, colores, textos, imágenes, gráficos de barras y tablas) y la captura con Chromium.

    .venv/bin/python presentation/previsualizar.py  ->  presentation/previsualizacion/diapo_NN.png + hoja.png

Sirve para revisar la maqueta (desbordes, solapes, legibilidad). No es el render exacto de PowerPoint: si Calibri no
está instalada, el navegador usa una fuente algo más ancha, así que los desbordes que aparezcan aquí son pesimistas.
"""
from __future__ import annotations

import base64
import html
from pathlib import Path

from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "presentation" / "previsualizacion"
PX = 96  # píxeles por pulgada
EMU = 914400


def px(v):
    return (v or 0) / EMU * PX


def color(c, defecto="#000"):
    try:
        return "#" + str(c.rgb)
    except Exception:  # noqa: BLE001
        return defecto


def fill_css(shape):
    try:
        if shape.fill.type == 1:
            return color(shape.fill.fore_color)
    except Exception:  # noqa: BLE001
        pass
    return "transparent"


def text_html(tf):
    out = []
    for p in tf.paragraphs:
        al = {PP_ALIGN.CENTER: "center", PP_ALIGN.RIGHT: "right"}.get(p.alignment, "left")
        runs = []
        for r in p.runs:
            f = r.font
            size = f.size.pt if f.size else 18
            col = color(f.color, "#0B2A36") if f.color and f.color.type is not None else "#0B2A36"
            runs.append(f"<span style='font-size:{size * 4 / 3:.1f}px;color:{col};font-weight:{700 if f.bold else 400}'>{html.escape(r.text)}</span>")
        out.append(f"<div style='text-align:{al};margin-bottom:5px;line-height:1.15'>{''.join(runs) or '&nbsp;'}</div>")
    return "".join(out)


def anchor_css(tf):
    return {MSO_ANCHOR.MIDDLE: "center", MSO_ANCHOR.BOTTOM: "flex-end"}.get(tf.vertical_anchor, "flex-start")


def chart_html(ch, w, h):
    s = ch.plots[0].series[0]
    vals = list(s.values)
    cats = list(ch.plots[0].categories)
    mx = ch.value_axis.maximum_scale or max(vals) * 1.2
    filas = []
    for i, (c, v) in enumerate(zip(cats, vals)):
        try:
            col = color(s.points[i].format.fill.fore_color, "#2EC4B6")
        except Exception:  # noqa: BLE001
            col = "#2EC4B6"
        filas.append(f"<div style='display:flex;align-items:center;margin:10px 0'><div style='width:30%;font-size:21px;text-align:right;padding-right:10px'>{html.escape(str(c))}</div>"
                     f"<div style='height:46px;width:{60 * v / mx:.1f}%;background:{col}'></div><div style='font-size:24px;font-weight:700;padding-left:8px'>{v:.2f}</div></div>")
    return f"<div style='width:{w}px;height:{h}px;display:flex;flex-direction:column;justify-content:center'>{''.join(filas)}</div>"


def slide_html(s, W, H):
    bg = "#FFFFFF"
    try:
        bg = color(s.background.fill.fore_color, "#FFFFFF")
    except Exception:  # noqa: BLE001
        pass
    partes = []
    for sh in s.shapes:
        x, y, w, h = px(sh.left), px(sh.top), px(sh.width), px(sh.height)
        base = f"position:absolute;left:{x:.1f}px;top:{y:.1f}px;width:{w:.1f}px;height:{h:.1f}px;"
        if sh.shape_type == MSO_SHAPE_TYPE.PICTURE:
            b64 = base64.b64encode(sh.image.blob).decode()
            partes.append(f"<img style='{base}object-fit:fill' src='data:{sh.image.content_type};base64,{b64}'>")
        elif sh.has_chart:
            partes.append(f"<div style='{base}'>{chart_html(sh.chart, w, h)}</div>")
        elif sh.has_table:
            filas = []
            for r in sh.table.rows:
                celdas = "".join(f"<td style='border:1px solid #ccd;padding:6px;font-size:22px;background:{fill_css(c) if fill_css(c) != 'transparent' else '#fff'}'>{text_html(c.text_frame)}</td>" for c in r.cells)
                filas.append(f"<tr>{celdas}</tr>")
            partes.append(f"<table style='{base}border-collapse:collapse;height:auto'>{''.join(filas)}</table>")
        else:
            forma = ""
            try:
                ast = sh.auto_shape_type
                if ast is not None:
                    nombre = str(ast)
                    if "OVAL" in nombre:
                        forma = "border-radius:50%;"
                    elif "ROUNDED" in nombre:
                        forma = f"border-radius:{min(w, h) * 0.12:.0f}px;"
                    elif "ARROW" in nombre:
                        forma = "clip-path:polygon(0 25%,60% 25%,60% 0,100% 50%,60% 100%,60% 75%,0 75%);"
            except Exception:  # noqa: BLE001
                pass
            fondo = fill_css(sh) if sh.shape_type == MSO_SHAPE_TYPE.AUTO_SHAPE else "transparent"
            contenido = ""
            if sh.has_text_frame and sh.text_frame.text.strip():
                tf = sh.text_frame
                contenido = text_html(tf)
                partes.append(f"<div style='{base}background:{fondo};{forma}display:flex;flex-direction:column;justify-content:{anchor_css(tf)};"
                              f"overflow:visible;box-sizing:border-box;padding:2px 4px;outline:{'1px dashed rgba(255,0,0,.0)'}'>{contenido}</div>")
            else:
                partes.append(f"<div style='{base}background:{fondo};{forma}'></div>")
    return (f"<div class='s' style='position:relative;width:{W}px;height:{H}px;background:{bg};overflow:hidden;"
            f"font-family:Calibri,Carlito,\"Helvetica Neue\",Arial,sans-serif'>{''.join(partes)}</div>")


def main():
    p = Presentation(ROOT / "presentation" / "AquaTwin_Presentacion.pptx")
    W, H = round(px(p.slide_width)), round(px(p.slide_height))
    OUT.mkdir(parents=True, exist_ok=True)
    pagina = "<html><body style='margin:0'>" + "".join(slide_html(s, W, H) for s in p.slides) + "</body></html>"
    f = OUT / "_preview.html"
    f.write_text(pagina, encoding="utf-8")
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        pg = b.new_page(viewport={"width": W, "height": H})
        pg.goto(f.as_uri())
        for i, el in enumerate(pg.query_selector_all("div.s"), 1):
            el.screenshot(path=str(OUT / f"diapo_{i:02d}.png"))
        b.close()
    f.unlink()
    from PIL import Image
    imgs = [Image.open(OUT / f"diapo_{i:02d}.png") for i in range(1, len(p.slides) + 1)]
    cols, tw = 4, 480
    th = round(tw * H / W)
    rows = (len(imgs) + cols - 1) // cols
    hoja = Image.new("RGB", (cols * (tw + 10) + 10, rows * (th + 10) + 10), "white")
    for k, im in enumerate(imgs):
        hoja.paste(im.resize((tw, th)), (10 + (k % cols) * (tw + 10), 10 + (k // cols) * (th + 10)))
    hoja.save(OUT / "hoja.png")
    print(len(imgs), "diapositivas en", OUT)


if __name__ == "__main__":
    main()
