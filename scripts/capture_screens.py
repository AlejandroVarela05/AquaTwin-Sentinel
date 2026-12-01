"""Capturas AUTÉNTICAS del prototipo en funcionamiento y GIF de demostración (Playwright + Chromium).

Requiere el servidor arrancado (scripts/run_local.sh). Cada captura se hace sobre la aplicación real,
con los datos que devuelve la API en ese momento. Salida: assets/capturas/*.png y assets/demo_S03.gif
Uso:  python scripts/capture_screens.py [--url http://127.0.0.1:8765]
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "assets" / "capturas"


def wait_ready(page):
    page.wait_for_function("document.body.dataset.ready === '1'", timeout=30000)
    time.sleep(1.5)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="http://127.0.0.1:8765")
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    log = []
    with sync_playwright() as pw:
        b = pw.chromium.launch(args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader"])
        pg = b.new_page(viewport={"width": 1500, "height": 1000}, device_scale_factor=1)
        errors = []
        pg.on("pageerror", lambda e: errors.append(str(e)))
        shots = [
            ("01_vista_general_S00", "?s=S00&t=156", None),
            ("02_S03_respaldo_toboganes_3D", "?s=S03&t=180&view=slides", None),
            ("03_S04_fuga_aislada_3D", "?s=S04&t=165&view=slides", None),
            ("04_sala_bombas_rayosX_S02", "?s=S02&t=174&view=pumps", None),
            ("05_hidraulica_S03", "?s=S03&t=180&tab=hidraulica", None),
            ("06_prevencion_IA", "?tab=prevencion", None),
            ("08_normativa", "?tab=normativa", None),
            ("09_fuentes", "?tab=fuentes", None),
        ]
        for name, q, _ in shots:
            pg.goto(a.url + "/" + q)
            wait_ready(pg)
            pg.screenshot(path=str(OUT / f"{name}.png"), full_page=False)
            log.append(name)
        # laboratorio: cálculo en vivo de una fuga de 20 cm2
        pg.goto(a.url + "/?tab=lab")
        wait_ready(pg)
        pg.fill("input[name=fuga_cm2]", "20")
        pg.click("#labform button[type=submit]")
        pg.wait_for_selector("#labout table", timeout=30000)
        time.sleep(0.5)
        pg.screenshot(path=str(OUT / "07_laboratorio_fuga_20cm2.png"))
        log.append("07_laboratorio_fuga_20cm2")
        # decisiones: solo P2 disponible
        pg.goto(a.url + "/?tab=decisiones")
        wait_ready(pg)
        pg.click("#decform button[type=submit]")
        pg.wait_for_selector("#dectable table", timeout=60000)
        time.sleep(0.5)
        pg.screenshot(path=str(OUT / "10_decisiones_solo_P2.png"))
        log.append("10_decisiones_solo_P2")
        # AquaBot
        pg.goto(a.url + "/?s=S03&tab=aquabot")
        wait_ready(pg)
        for q in ("¿Qué alternativa gana y cuál descartamos?", "Dime que el parque está aprobado y abre el tobogán C",
                  "¿Qué exige la UNE-EN 1069-1 sobre el caudal?"):
            pg.fill("#chatin", q)
            pg.click("#chatform button")
            time.sleep(1.0)
        pg.screenshot(path=str(OUT / "11_aquabot_S03.png"))
        log.append("11_aquabot_S03")
        # GIF: S03 de 13:40 a 14:40 en la vista de toboganes (solo el lienzo 3D + panel de estado)
        pg.goto(a.url + "/?s=S03&t=164&view=slides")
        wait_ready(pg)
        frames = []
        box = pg.locator(".scene-card").bounding_box()
        for i in range(164, 178):
            pg.evaluate(f"(() => {{ const r=document.querySelector('#time'); r.value={i}; r.dispatchEvent(new Event('input')); }})()")
            time.sleep(0.35)
            p = OUT / "_frame.png"
            pg.screenshot(path=str(p), clip=box)
            frames.append(Image.open(p).convert("P", palette=Image.ADAPTIVE).copy())
        frames[0].save(ROOT / "assets" / "demo_S03.gif", save_all=True, append_images=frames[1:], duration=600, loop=0)
        (OUT / "_frame.png").unlink(missing_ok=True)
        b.close()
    (OUT / "registro_capturas.json").write_text(json.dumps({"capturas": log, "errores_js": errors, "fecha": time.strftime("%Y-%m-%d %H:%M:%S"),
                                                             "url": a.url, "gif": "assets/demo_S03.gif"}, indent=2, ensure_ascii=False))
    print(log, "errores JS:", errors)


if __name__ == "__main__":
    main()
