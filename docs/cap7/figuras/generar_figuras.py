"""Genera los diagramas de la documentación técnica (SVG editables + PNG para el PDF y las capturas del proyecto).

    .venv/bin/python docs/cap7/figuras/generar_figuras.py
Fig. 1 OV-1 · Fig. 2 arquitectura por capas · Fig. 3 flujo de datos · Fig. 4 lazo de retorno.
Diagramas originales del equipo; los identificadores coinciden con el código y el catálogo de tags.
"""
from __future__ import annotations

import asyncio
from pathlib import Path

AQUI = Path(__file__).resolve().parent
F = "font-family='Helvetica,Arial,sans-serif'"
C = {"activo": "#8d6e63", "gemelo": "#0b6e99", "usuario": "#2e7d32", "dato": "#546e7a", "fondo": "#f6f8fa", "linea": "#37474f", "alerta": "#c62828"}


def caja(x, y, w, h, titulo, lineas=(), color="#0b6e99", relleno="#ffffff", tam=13):
    s = [f"<rect x='{x}' y='{y}' width='{w}' height='{h}' rx='8' fill='{relleno}' stroke='{color}' stroke-width='2'/>",
         f"<text x='{x + w / 2}' y='{y + 20}' text-anchor='middle' {F} font-size='{tam}' font-weight='bold' fill='{color}'>{titulo}</text>"]
    for i, l in enumerate(lineas):
        s.append(f"<text x='{x + w / 2}' y='{y + 38 + 15 * i}' text-anchor='middle' {F} font-size='11' fill='#263238'>{l}</text>")
    return "\n".join(s)


def flecha(x1, y1, x2, y2, texto="", color="#37474f", dash=False, dy=-6, tam=11):
    d = " stroke-dasharray='6 4'" if dash else ""
    s = f"<line x1='{x1}' y1='{y1}' x2='{x2}' y2='{y2}' stroke='{color}' stroke-width='2'{d} marker-end='url(#m{color[1:]})'/>"
    if texto:
        s += f"<text x='{(x1 + x2) / 2}' y='{(y1 + y2) / 2 + dy}' text-anchor='middle' {F} font-size='{tam}' fill='{color}'>{texto}</text>"
    return s


def svg(w, h, cuerpo, titulo):
    cols = {C["linea"], C["activo"], C["gemelo"], C["usuario"], C["dato"], C["alerta"]}
    marcas = "".join(f"<marker id='m{c[1:]}' viewBox='0 0 10 10' refX='9' refY='5' markerWidth='7' markerHeight='7' orient='auto-start-reverse'><path d='M0,0 L10,5 L0,10 z' fill='{c}'/></marker>" for c in cols)
    return (f"<svg xmlns='http://www.w3.org/2000/svg' width='{w}' height='{h}' viewBox='0 0 {w} {h}'><defs>{marcas}</defs>"
            f"<rect width='{w}' height='{h}' fill='white'/><text x='14' y='22' {F} font-size='15' font-weight='bold' fill='#14212b'>{titulo}</text>{cuerpo}</svg>")


def ov1():
    b = []
    b.append(f"<rect x='20' y='45' width='330' height='470' rx='10' fill='#efebe9' stroke='{C['activo']}' stroke-dasharray='5 4'/>")
    b.append(f"<text x='185' y='66' text-anchor='middle' {F} font-size='13' font-weight='bold' fill='{C['activo']}'>ACTIVO · zona de 3 toboganes (simulado)</text>")
    b.append(caja(40, 80, 290, 78, "Sala de bombas", ["P1 e-NSC 150-315/300 · P2 reserva 125-250/150", "prefiltro · colector · bypass", "tags: JT-P1/2, YS, XA, PT-ASP, PT-HDR, FT-TOT"], C["activo"]))
    b.append(caja(40, 172, 290, 78, "Ramales A · B · C", ["válvulas de seccionamiento VS, equilibrado VE", "fuga posible en el ramal A", "tags: FT-A/B/C, ZS-VS, ZT-VE"], C["activo"]))
    b.append(caja(40, 264, 290, 78, "Toboganes TBG-A/B/C + vaso R0", ["ventana de caudal del fabricante (tipo)", "calidad del agua del vaso", "tags: PT-A/B/C, ZS-VA, AT-CL/PH/TUR"], C["activo"]))
    b.append(caja(40, 356, 290, 70, "Autómata / pasarela (simulador)", ["27 señales V/Q/K cada 2 s · enclavamientos", "panel local para provocar fallos (demo)"], C["activo"]))
    b.append(f"<text x='185' y='450' text-anchor='middle' {F} font-size='11' fill='#5d4037'>Resto del parque: entorno contextual NO simulado</text>")
    b.append(f"<text x='185' y='468' text-anchor='middle' {F} font-size='11' fill='#5d4037'>Parque ficticio en Galicia · datos sintéticos</text>")
    b.append(caja(420, 205, 150, 90, "Bróker MQTT", ["usuario + contraseña", "ACL por tópico · TLS", "LWT del activo"], C["dato"]))
    b.append(f"<rect x='640' y='45' width='330' height='470' rx='10' fill='#e3f2fd' stroke='{C['gemelo']}' stroke-dasharray='5 4'/>")
    b.append(f"<text x='805' y='66' text-anchor='middle' {F} font-size='13' font-weight='bold' fill='{C['gemelo']}'>GEMELO DIGITAL · AquaTwin Sentinel</text>")
    b.append(caja(660, 80, 290, 62, "Conector único + lago de datos", ["bruto antes de procesar · histórico SQLite", "calidad del dato (rango, edad, congelado)"], C["gemelo"]))
    b.append(caja(660, 154, 290, 78, "Modelos", ["M-HID EPANET 2.2 calibrado · M-BOMBA", "residuos + EWMA · diagnóstico por firmas", "estimación de fuga y de altura de P1"], C["gemelo"]))
    b.append(caja(660, 244, 290, 78, "Servicios", ["SRV-1 supervisión · SRV-2 diagnóstico", "SRV-3 recomendación (restricciones duras)", "SRV-4 calidad del agua · SRV-5 qué pasaría si"], C["gemelo"]))
    b.append(caja(660, 334, 290, 62, "Interfaz", ["dashboard 8 pestañas + «En vivo» · 3D", "maqueta glTF · AquaBot · API con roles"], C["gemelo"]))
    b.append(caja(660, 408, 290, 50, "Nivel de madurez objetivo", ["prescriptivo, lazo cerrado SUPERVISADO"], C["gemelo"], "#fff8e1"))
    for i, (u, t) in enumerate((("Operador de sala de bombas", "alertas · recomendación · aplicar"), ("Jefe de mantenimiento", "diagnóstico · histórico · revisiones"),
                                 ("Responsable de calidad del agua", "alertas RD 742/2013"), ("Dirección técnica", "escenarios · inversión"))):
        y = 85 + i * 105
        b.append(caja(1040, y, 220, 70, u, [t], C["usuario"], "#f1f8e9", 12))
        b.append(flecha(975, y + 35, 1036, y + 35, "", C["usuario"]))
    b.append(flecha(330, 375, 440, 299, "", C["dato"]))
    b.append(f"<text x='356' y='326' {F} font-size='11' fill='{C['dato']}'>medidas V/Q/K</text>")
    b.append(flecha(570, 225, 656, 112, "", C["dato"]))
    b.append(f"<text x='520' y='168' {F} font-size='11' fill='{C['dato']}'>suscripción</text>")
    b.append(flecha(656, 283, 574, 262, "", C["alerta"], dash=True))
    b.append(f"<text x='590' y='300' {F} font-size='11' fill='{C['alerta']}'>comando</text>")
    b.append(flecha(470, 299, 334, 410, "", C["alerta"], dash=True))
    b.append(f"<text x='420' y='400' {F} font-size='11' fill='{C['alerta']}'>comando</text>")
    b.append(f"<text x='420' y='414' {F} font-size='11' fill='{C['alerta']}'>(operador confirma)</text>")
    b.append(f"<text x='14' y='540' {F} font-size='11' fill='#455a64'>Fig. 1. OV-1: concepto de operación. Línea continua: flujo automático activo → gemelo. Discontinua roja: lazo de retorno, solo tras confirmación de un operador con rol OPERADOR; el activo aplica sus enclavamientos.</text>")
    return svg(1280, 555, "\n".join(b), "OV-1 · AquaTwin Sentinel: gemelo digital de la zona de toboganes")


def arquitectura():
    capas = [("Presentación", "Dashboard (8 pestañas + En vivo) · escena 3D Three.js · visor de maqueta glTF · AquaBot", "#e8f5e9", C["usuario"]),
             ("Servicios", "Supervisión · diagnóstico y alertas · recomendación (motor de decisión) · laboratorio de escenarios · informes", "#e3f2fd", C["gemelo"]),
             ("Modelos", "M-HID EPANET 2.2 (calibrado) · M-BOMBA (semejanza) · M1 residuos+EWMA · M0/M2 · balance del vaso", "#e3f2fd", C["gemelo"]),
             ("Datos", "Lago en bruto JSONL (antes de procesar) · histórico SQLite · auditoría · resultados de escenarios", "#eceff1", C["dato"]),
             ("Integración", "Conector MQTT único (paho) · API REST + SSE (FastAPI) con roles · bróker MQTT (amqtt) con ACL y TLS", "#eceff1", C["dato"]),
             ("Activo", "Simulador de la planta (EPANET + verdad oculta + instrumentos + enclavamientos) · panel local", "#efebe9", C["activo"])]
    b = []
    for i, (n, d, fill, col) in enumerate(capas):
        y = 45 + i * 70
        b.append(f"<rect x='20' y='{y}' width='180' height='58' rx='6' fill='{col}'/><text x='110' y='{y + 34}' text-anchor='middle' {F} font-size='14' font-weight='bold' fill='white'>{n}</text>")
        b.append(f"<rect x='210' y='{y}' width='770' height='58' rx='6' fill='{fill}' stroke='{col}'/><text x='595' y='{y + 34}' text-anchor='middle' {F} font-size='12' fill='#263238'>{d}</text>")
    b.append(f"<rect x='995' y='45' width='235' height='408' rx='6' fill='#fff8e1' stroke='#b26a00'/>")
    for i, t in enumerate(["TRANSVERSAL", "Seguridad: credenciales Argon2,", "ACL MQTT, TLS, tokens por rol", "Trazabilidad: procedencia A/B/C,", "hash de parámetros, auditoría", "Despliegue: Docker Compose,", "entornos desarrollo/producción", "Calidad: 100+ pruebas, E2E,", "matrices generadas"]):
        b.append(f"<text x='1112' y='{75 + i * 22}' text-anchor='middle' {F} font-size='{13 if i == 0 else 11.5}' font-weight='{'bold' if i == 0 else 'normal'}' fill='#5d4037'>{t}</text>")
    b.append(f"<text x='14' y='478' {F} font-size='11' fill='#455a64'>Fig. 2. Arquitectura por capas (orientación a servicios). Hardware: un PC/servidor x86-64 o ARM con Docker o Python 3.11; en una planta real, PLC + pasarela MQTT sustituirían a la capa «Activo».</text>")
    return svg(1250, 490, "\n".join(b), "Arquitectura por capas y componentes")


def secuencia(titulo, actores, pasos, pie, alto=470):
    w = 160 + 170 * len(actores)
    b = []
    xs = {a: 110 + 170 * i for i, a in enumerate(actores)}
    for a, x in xs.items():
        b.append(f"<rect x='{x - 70}' y='40' width='140' height='34' rx='6' fill='#e3f2fd' stroke='{C['gemelo']}'/><text x='{x}' y='62' text-anchor='middle' {F} font-size='12' font-weight='bold'>{a}</text>")
        b.append(f"<line x1='{x}' y1='74' x2='{x}' y2='{alto - 40}' stroke='#b0bec5' stroke-dasharray='4 4'/>")
    for i, (a, d, txt, col) in enumerate(pasos):
        y = 100 + i * ((alto - 150) / max(1, len(pasos) - 1))
        if a == d:
            b.append(f"<rect x='{xs[a] - 6}' y='{y - 10}' width='12' height='20' fill='{col}'/><text x='{xs[a] + 12}' y='{y + 4}' {F} font-size='11' fill='{col}'>{txt}</text>")
        else:
            b.append(flecha(xs[a], y, xs[d] + (-4 if xs[d] > xs[a] else 4), y, txt, col))
    b.append(f"<text x='14' y='{alto - 12}' {F} font-size='11' fill='#455a64'>{pie}</text>")
    return svg(w, alto, "\n".join(b), titulo)


def flujo_datos():
    A = ["Activo", "Bróker", "Conector", "Lago", "Gemelo (ciclo)", "API/SSE", "Operador"]
    P = [("Activo", "Bróker", "PUBLISH medidas/FT-A {k,v,q,t,seq} QoS1", C["dato"]), ("Bróker", "Conector", "entrega (ACL de recepción)", C["dato"]),
         ("Conector", "Lago", "1) bruto JSONL (aceptado/rechazado)", C["dato"]), ("Conector", "Gemelo (ciclo)", "2) ingerir: validar + calidad", C["gemelo"]),
         ("Gemelo (ciclo)", "Lago", "histórico (v, q_origen, q, motivo)", C["dato"]), ("Gemelo (ciclo)", "Gemelo (ciclo)", "EPANET(config) → residuo → EWMA → firma", C["gemelo"]),
         ("Gemelo (ciclo)", "API/SSE", "foto: tags, esperado, diagnóstico, alertas", C["gemelo"]), ("API/SSE", "Operador", "SSE cada 1 s (panel En vivo)", C["usuario"])]
    return secuencia("Flujo de ejecución 1 · del dato del activo al usuario", A, P, "Fig. 3. Flujo de datos (cada 2 s). El lago guarda el mensaje ANTES de procesarlo; un mensaje mal formado se registra como rechazado y no detiene el conector.")


def flujo_lazo():
    A = ["Activo", "Bróker", "Gemelo", "Motor decisión", "API", "Operador"]
    P = [("Activo", "Bróker", "XA-P1 = 1 (disparo)", C["alerta"]), ("Bróker", "Gemelo", "entrega", C["dato"]), ("Gemelo", "Operador", "alerta CRÍTICA (SSE)", C["alerta"]),
         ("Gemelo", "Motor decisión", "PlantState(P2 disponible)", C["gemelo"]), ("Motor decisión", "Motor decisión", "14 opciones × EPANET · restricciones duras", C["gemelo"]),
         ("Motor decisión", "Gemelo", "P2 + A + B reequilibrado", C["gemelo"]), ("Operador", "API", "POST aplicar (token OPERADOR)", C["usuario"]),
         ("API", "Gemelo", "comando + auditoría", C["gemelo"]), ("Gemelo", "Bróker", "PUBLISH comandos/solicitud", C["alerta"]), ("Bróker", "Activo", "entrega", C["alerta"]),
         ("Activo", "Activo", "enclavamientos → ejecuta", C["activo"]), ("Activo", "Gemelo", "comandos/respuesta EJECUTADO (vía bróker)", C["dato"])]
    return secuencia("Flujo de ejecución 2 · lazo de retorno supervisado", A, P, "Fig. 4. Lazo de retorno: el gemelo propone, una persona con rol OPERADOR confirma y el activo aplica sus propios enclavamientos. Nada se ejecuta sin confirmación.", 560)


async def a_png(nombres):
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        b = await p.chromium.launch()
        pg = await b.new_page(device_scale_factor=2)
        for n in nombres:
            await pg.goto((AQUI / f"{n}.svg").as_uri())
            el = await pg.query_selector("svg")
            await el.screenshot(path=str(AQUI / f"{n}.png"))
        await b.close()


def main():
    figs = {"fig1_ov1": ov1(), "fig2_arquitectura": arquitectura(), "fig3_flujo_datos": flujo_datos(), "fig4_lazo_retorno": flujo_lazo()}
    for n, s in figs.items():
        (AQUI / f"{n}.svg").write_text(s, encoding="utf-8")
    asyncio.run(a_png(list(figs)))
    print("figuras:", ", ".join(figs))


if __name__ == "__main__":
    main()
