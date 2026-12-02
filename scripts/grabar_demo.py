"""Graba la DEMO del gemelo en vivo como vídeo (plan B de la exposición o vídeo si el profesor lo admite).

    .venv/bin/python scripts/grabar_demo.py   ->  presentation/demo/demo_aquatwin.mp4 (+ .webm) y fotogramas de control

Reinicia el sistema (estado limpio), espera a que el gemelo tenga historia y graba, en 1920x1080:
la PLANTA simulada a la izquierda y el GEMELO a la derecha, con un subtítulo de cada paso abajo. Los clics se hacen
en las interfaces reales (los botones pulsados se resaltan) y la clave del operador se introduce en su diálogo.
Todo lo que se ve es el sistema funcionando de verdad; nada está montado.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend" / "app"))
from aquatwin.live.config import secreto  # noqa: E402

G, A = "http://127.0.0.1:8765", "http://127.0.0.1:8766"
OUT = ROOT / "presentation" / "demo"
W, H = 1920, 1080

PAGINA = f"""<!doctype html><html><head><meta charset='utf-8'><style>
body{{margin:0;background:#072B3D;font-family:-apple-system,'Helvetica Neue',Arial,sans-serif;overflow:hidden}}
.cab{{position:absolute;top:0;height:44px;color:#83E8D8;font-size:20px;font-weight:700;display:flex;align-items:center;padding-left:16px}}
iframe{{position:absolute;top:44px;border:0;background:#fff}}
#paso{{position:absolute;left:0;right:0;bottom:0;height:96px;background:#006D77;color:#fff;display:flex;align-items:center;gap:22px;padding:0 28px;font-size:34px;font-weight:700}}
#num{{background:#2EC4B6;color:#072B3D;border-radius:50%;width:64px;height:64px;display:flex;align-items:center;justify-content:center;font-size:34px;flex:none}}
#sub{{font-size:22px;font-weight:400;color:#EAF8F6}}
</style></head><body>
<div class='cab' style='left:0;width:600px'>PLANTA (simulada) · panel local</div>
<div class='cab' style='left:604px;width:1316px'>GEMELO DIGITAL · AquaTwin Sentinel · pestaña «En vivo»</div>
<iframe id='a' src='{A}/' style='left:0;width:600px;height:940px'></iframe>
<iframe id='g' src='{G}/' style='left:604px;width:1316px;height:940px'></iframe>
<div id='paso'><div id='num'>·</div><div><div id='tit'>Demo en vivo</div><div id='sub'></div></div></div>
</body></html>"""


def api(base, metodo, ruta, cuerpo=None, token=None):
    r = urllib.request.Request(base + ruta, method=metodo, data=None if cuerpo is None else json.dumps(cuerpo).encode(),
                               headers={"Content-Type": "application/json", **({"Authorization": f"Bearer {token}"} if token else {})})
    with urllib.request.urlopen(r, timeout=20) as f:
        return json.loads(f.read())


def estado():
    return api(G, "GET", "/api/vivo/estado")


def esperar(cond, t=60):
    t0 = time.time()
    while time.time() - t0 < t:
        try:
            if cond(estado()):
                return True
        except Exception:  # noqa: BLE001
            pass
        time.sleep(0.5)
    return False


def reiniciar_sistema():
    subprocess.run([str(ROOT / "scripts" / "parar_todo.sh")], check=False, capture_output=True)
    subprocess.run([str(ROOT / "scripts" / "arrancar_todo.sh")], check=True, capture_output=True)
    if not esperar(lambda d: d["activo"]["estado"] == "online" and d["diagnostico"].get("estado") == "normal" and not d["alertas_activas"], 90):
        raise SystemExit("El gemelo no llega al estado normal")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    print("reiniciando el sistema (estado limpio)…", flush=True)
    reiniciar_sistema()
    time.sleep(45)  # el gráfico «medido frente a modelo» acumula historia
    token = secreto("API_TOKEN_OPERADOR")
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        ctx = b.new_context(viewport={"width": W, "height": H}, record_video_dir=str(OUT / "_raw"), record_video_size={"width": W, "height": H})
        page = ctx.new_page()
        page.on("dialog", lambda d: d.accept(token) if d.type == "prompt" else d.accept())
        page.on("pageerror", lambda e: print("ERROR JS:", e, flush=True))
        t_inicio = time.time()
        page.set_content(PAGINA)
        page.wait_for_timeout(6000)
        fa = next(f for f in page.frames if f.url.startswith(A))
        fg = next(f for f in page.frames if f.url.startswith(G))
        fg.wait_for_selector("body[data-ready='1']", timeout=60000)
        page.wait_for_timeout(3000)
        t_util = time.time() - t_inicio  # a partir de aquí empieza el vídeo útil

        marcas = []

        def paso(n, tit, sub=""):
            page.evaluate("([n,t,s]) => {document.getElementById('num').textContent=n; document.getElementById('tit').textContent=t; document.getElementById('sub').textContent=s;}", [n, tit, sub])
            marcas.append((round(time.time() - t_inicio - t_util, 1), n, tit))

        def pulsar(frame, texto):
            el = frame.locator("button", has_text=texto).first.element_handle(timeout=30000)
            el.evaluate("e => {e.style.outline='5px solid #FF6B6B'; e.style.outlineOffset='2px'; e.scrollIntoView({block:'center'});}")
            page.wait_for_timeout(1200)
            el.click()
            page.wait_for_timeout(600)
            if frame is not page.main_frame and frame.url.startswith(G):
                frame.evaluate("window.scrollTo({top: 0})")
            try:  # tras pulsar, el botón puede desaparecer (p. ej. «Aplicar»): es lo esperado
                el.evaluate("e => {e.style.outline='';}", timeout=1000)
            except Exception:  # noqa: BLE001
                pass

        paso("0", "Izquierda: la planta (simulada) · Derecha: el gemelo", "Solo se comunican por MQTT: 27 señales cada 2 segundos")
        page.wait_for_timeout(7000)
        paso("1", "Todo normal: cada medida coincide con el modelo", "Calidad GOOD, valor esperado por EPANET y residuo cerca de cero")
        fg.evaluate("window.scrollTo({top: 520, behavior: 'smooth'})")
        page.wait_for_timeout(5000)
        fg.evaluate("window.scrollTo({top: 0, behavior: 'smooth'})")
        page.wait_for_timeout(3500)
        paso("2", "Provocamos un fallo: salta la protección de la bomba P1", "El gemelo avisa al operador y propone qué hacer")
        pulsar(fa, "Disparo de la protección de P1")
        esperar(lambda d: (d.get("recomendacion") or {}).get("estado") == "propuesta", 30)
        page.wait_for_timeout(7000)
        paso("3", "El operador aplica la recomendación", "La orden viaja a la planta, que comprueba sus protecciones y la ejecuta")
        pulsar(fg, "Aplicar en el activo")
        esperar(lambda d: (d.get("recomendacion") or {}).get("estado") == "aplicada", 20)
        page.wait_for_timeout(8000)
        paso("4", "Cortamos la red de la planta", "El gemelo marca los datos como no fiables y deja de recomendar")
        pulsar(fa, "Cortar comunicaciones")
        esperar(lambda d: d["activo"]["estado"] == "offline", 20)
        page.wait_for_timeout(8000)
        paso("5", "Vuelve la conexión", "Los datos vuelven a ser fiables y se recupera lo guardado durante el corte")
        pulsar(fa, "Restablecer comunicaciones")
        esperar(lambda d: d["activo"]["estado"] == "online", 20)
        page.wait_for_timeout(7000)
        paso("✓", "Fin de la demo", "Planta → MQTT → gemelo → recomendación → operador → planta")
        page.wait_for_timeout(3000)
        duracion = time.time() - t_inicio - t_util
        video = page.video.path()
        ctx.close()
        b.close()
    # recorte del arranque y conversión a MP4 (H.264) para PowerPoint/QuickTime
    import imageio_ffmpeg
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    webm = OUT / "demo_aquatwin.webm"
    shutil.move(video, webm)
    shutil.rmtree(OUT / "_raw", ignore_errors=True)
    mp4 = OUT / "demo_aquatwin.mp4"
    subprocess.run([ff, "-y", "-ss", f"{t_util:.2f}", "-i", str(webm), "-t", f"{duracion:.2f}", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                    "-preset", "medium", "-crf", "20", "-movflags", "+faststart", str(mp4)], check=True, capture_output=True)
    for t, n, tit in marcas:  # un fotograma de control por paso
        subprocess.run([ff, "-y", "-ss", f"{max(0.0, t + 3.5):.1f}", "-i", str(mp4), "-frames:v", "1", str(OUT / f"control_paso_{n if n.isalnum() else 'fin'}.png")],
                       check=True, capture_output=True)
    (OUT / "marcas_de_tiempo.json").write_text(json.dumps([{"segundo": t, "paso": n, "texto": tit} for t, n, tit in marcas], ensure_ascii=False, indent=1))
    # dejar la planta en estado normal
    api(A, "POST", "/api/fallos", {"tipo": "reparar_todo"})
    print(json.dumps({"mp4": str(mp4.relative_to(ROOT)), "duracion_s": round(duracion, 1), "marcas": marcas}, ensure_ascii=False))


if __name__ == "__main__":
    main()
