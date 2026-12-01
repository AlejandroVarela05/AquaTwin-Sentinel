"""Capturas AUTÉNTICAS del gemelo en vivo (sistema en marcha con scripts/arrancar_todo.sh).

12_en_vivo_normal · 12_en_vivo_recomendacion (disparo de P1) · 13_en_vivo_fuga · 14_maqueta_fuga · 15_panel_activo
Registra los errores de JavaScript en assets/capturas/registro_capturas_vivo.json. Deja el activo reparado al final.
"""
import json
import sys
import time
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "assets" / "capturas"
G, A = "http://127.0.0.1:8765", "http://127.0.0.1:8766"


def fallo(body):
    r = urllib.request.Request(A + "/api/fallos", data=json.dumps(body).encode(), headers={"Content-Type": "application/json"}, method="POST")
    urllib.request.urlopen(r, timeout=10).read()


def estado():
    return json.loads(urllib.request.urlopen(G + "/api/vivo/estado", timeout=10).read())


def esperar(cond, t=60):
    t0 = time.time()
    while time.time() - t0 < t:
        if cond(estado()):
            return True
        time.sleep(0.5)
    return False


def main():
    errores, hechas = [], []
    fallo({"tipo": "reparar_todo"})
    sys.path.insert(0, str(ROOT / "backend" / "app"))
    from aquatwin.live.config import secreto
    from aquatwin.network import default_tcv_settings
    r = urllib.request.Request(G + "/api/vivo/comandos", method="POST", data=json.dumps({"accion": "aplicar_configuracion", "bombas": ["P1"],
                               "toboganes": ["TBG-A", "TBG-B", "TBG-C"], "aislar_ramales": [], "tcv_K": default_tcv_settings()}).encode(),
                               headers={"Content-Type": "application/json", "Authorization": f"Bearer {secreto('API_TOKEN_OPERADOR')}"})
    urllib.request.urlopen(r, timeout=10).read()
    esperar(lambda d: d["diagnostico"].get("estado") == "normal" and not d["alertas_activas"], 60)
    time.sleep(20)  # que el gráfico tenga historia
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 1500, "height": 1000})
        pg.on("pageerror", lambda e: errores.append(str(e)))
        pg.goto(G + "/")
        pg.wait_for_selector("body[data-ready='1']", timeout=60000)
        time.sleep(4)
        pg.screenshot(path=str(OUT / "12_en_vivo_normal.png"))
        hechas.append("12_en_vivo_normal.png")
        fallo({"tipo": "disparo_bomba", "bomba": "P1"})
        esperar(lambda d: (d.get("recomendacion") or {}).get("estado") == "propuesta", 40)
        time.sleep(3)
        pg.screenshot(path=str(OUT / "12_en_vivo_recomendacion.png"))
        hechas.append("12_en_vivo_recomendacion.png")
        fallo({"tipo": "reparar_todo"})
        r2 = urllib.request.Request(G + "/api/vivo/comandos", method="POST", data=r.data, headers=dict(r.header_items()))
        urllib.request.urlopen(r2, timeout=10).read()
        esperar(lambda d: d["diagnostico"].get("estado") == "normal", 60)
        fallo({"tipo": "fuga_ramal_A", "area_cm2": 20})
        esperar(lambda d: d["diagnostico"].get("estado") == "fuga_ramal_A" and (d.get("recomendacion") or {}).get("estado") == "propuesta", 60)
        time.sleep(3)
        pg.screenshot(path=str(OUT / "13_en_vivo_fuga.png"))
        hechas.append("13_en_vivo_fuga.png")
        m = b.new_page(viewport={"width": 1500, "height": 900})
        m.on("pageerror", lambda e: errores.append(str(e)))
        m.goto(G + "/maqueta.html")
        m.wait_for_selector("body[data-ready='1']", timeout=60000)
        time.sleep(4)
        xy = m.evaluate("""() => { const {objs, cam, el, THREE} = window.__maqueta; const o = objs['TBG-B'];
            const p = new THREE.Box3().setFromObject(o).getCenter(new THREE.Vector3()).project(cam); const b = el.getBoundingClientRect();
            return [b.left + (p.x + 1) / 2 * b.width, b.top + (1 - p.y) / 2 * b.height]; }""")
        m.mouse.click(xy[0], xy[1])
        time.sleep(1)
        m.screenshot(path=str(OUT / "14_maqueta_fuga.png"))
        hechas.append("14_maqueta_fuga.png")
        a = b.new_page(viewport={"width": 1300, "height": 800})
        a.goto(A + "/")
        time.sleep(3)
        a.screenshot(path=str(OUT / "15_panel_activo.png"))
        hechas.append("15_panel_activo.png")
        b.close()
    fallo({"tipo": "reparar_todo"})
    r3 = urllib.request.Request(G + "/api/vivo/comandos", method="POST", data=r.data, headers=dict(r.header_items()))
    urllib.request.urlopen(r3, timeout=10).read()
    (OUT / "registro_capturas_vivo.json").write_text(json.dumps({"capturas": hechas, "errores_js": errores, "fecha": time.strftime("%Y-%m-%dT%H:%M:%S")}, indent=1, ensure_ascii=False))
    print(hechas, "errores JS:", errores)


if __name__ == "__main__":
    main()
