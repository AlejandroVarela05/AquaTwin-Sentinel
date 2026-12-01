"""Prueba de EXTREMO A EXTREMO con el sistema en marcha (scripts/arrancar_todo.sh).

activo simulado -> MQTT -> conector -> lago/histórico -> modelo -> diagnóstico -> servicio -> usuario -> comando -> activo

Casos (cada uno parte de «reparar todo» y de la configuración normal):
  E2E-01 operación normal: ningún diagnóstico anómalo ni alerta durante 60 s (falsas alarmas)
  E2E-02 disparo de P1: alerta crítica, recomendación EPANET, el OPERADOR la aplica, el activo la ejecuta
  E2E-03 fuga de 20 cm² en el ramal A: diagnóstico «fuga_ramal_A», estimación del caudal de fuga, aislamiento
  E2E-04 sensor FT-B congelado: calidad UNCERTAIN (posible_congelado) y alerta a mantenimiento
  E2E-05 corte de comunicaciones: datos BAD (obsoleto/desconectado), recomendaciones suspendidas,
         reconexión y reenvío de lo guardado con su marca temporal original
  E2E-06 seguridad: comando sin token -> 401; con token LECTOR -> 403
  E2E-07 cloro por debajo del valor paramétrico (dosificadora parada): alerta al responsable de calidad
Salida: docs/evidencias/e2e_resultados.json (tiempos de detección incluidos).
"""
from __future__ import annotations

import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend" / "app"))
from aquatwin.live.config import secreto  # noqa: E402

GEMELO, ACTIVO = "http://127.0.0.1:8765", "http://127.0.0.1:8766"
NORMAL = {"accion": "aplicar_configuracion", "bombas": ["P1"], "toboganes": ["TBG-A", "TBG-B", "TBG-C"], "aislar_ramales": [], "tcv_K": {}}


def req(base, method, path, body=None, token=None):
    r = urllib.request.Request(base + path, method=method, data=None if body is None else json.dumps(body).encode(),
                               headers={"Content-Type": "application/json", **({"Authorization": f"Bearer {token}"} if token else {})})
    try:
        with urllib.request.urlopen(r, timeout=30) as f:
            return f.status, json.loads(f.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b"{}")


def estado():
    return req(GEMELO, "GET", "/api/vivo/estado")[1]


def esperar(cond, timeout=60.0, paso=1.0):
    t0 = time.time()
    while time.time() - t0 < timeout:
        d = estado()
        if cond(d):
            return round(time.time() - t0, 1), d
        time.sleep(paso)
    return None, estado()


def base():
    """Estado de partida limpio: sin corte, sin fallos, configuración normal y gemelo estabilizado (o la prueba se detiene)."""
    req(ACTIVO, "POST", "/api/fallos", {"tipo": "corte_comunicaciones", "activo": False})
    req(ACTIVO, "POST", "/api/fallos", {"tipo": "reparar_todo"})
    from aquatwin.network import default_tcv_settings
    req(GEMELO, "POST", "/api/vivo/comandos", {**NORMAL, "tcv_K": default_tcv_settings()}, secreto("API_TOKEN_OPERADOR"))
    t, d = esperar(lambda d: d["activo"]["estado"] == "online" and d["diagnostico"].get("estado") == "normal"
                   and not d["alertas_activas"], 120)
    if t is None:
        raise RuntimeError(f"El gemelo no llega al estado normal de partida: {d['diagnostico']} {d['alertas_activas']}")
    time.sleep(4)
    return t


def main():
    res = {}
    op = secreto("API_TOKEN_OPERADOR")
    # E2E-01
    base()
    malos, n = 0, 0
    t0 = time.time()
    while time.time() - t0 < 60:
        d = estado()
        n += 1
        malos += d["diagnostico"].get("estado") != "normal" or bool(d["alertas_activas"])
        time.sleep(1)
    res["E2E-01_normal"] = {"muestras": n, "muestras_con_alarma": malos, "ok": malos == 0}
    # E2E-02
    base()
    req(ACTIVO, "POST", "/api/fallos", {"tipo": "disparo_bomba", "bomba": "P1"})
    t_det, d = esperar(lambda d: any(a["id"] == "disparo_P1" for a in d["alertas_activas"]), 20, 0.5)
    t_rec, d = esperar(lambda d: (d.get("recomendacion") or {}).get("estado") == "propuesta", 30, 0.5)
    rec = d.get("recomendacion") or {}
    code, ap = req(GEMELO, "POST", f"/api/vivo/recomendacion/{rec.get('id')}/aplicar", {}, op)
    t_apl, d2 = esperar(lambda d: (d.get("recomendacion") or {}).get("estado") == "aplicada", 20, 0.5)
    time.sleep(6)
    d3 = estado()
    res["E2E-02_disparo_P1"] = {"t_alerta_s": t_det, "t_recomendacion_s": t_rec, "recomendacion": rec.get("resumen"), "aplicar_http": code,
                               "t_aplicada_s": t_apl, "bombas_tras_aplicar": [p for p in ("P1", "P2") if d3["tags"]["YS-" + p]["v"] == 1],
                               "toboganes_tras_aplicar": [s for s in "ABC" if d3["tags"]["ZS-VA-" + s]["v"] == 1],
                               "caudales_tras_aplicar": {s: d3["tags"]["FT-" + s]["v"] for s in "ABC"},
                               "ok": None not in (t_det, t_rec, t_apl) and code == 200}
    # rearme: sin confirmación en campo debe rechazarse
    _, r1 = req(GEMELO, "POST", "/api/vivo/comandos", {"accion": "rearmar", "bomba": "P1"}, op)
    time.sleep(3)
    cmds = estado()["comandos"]
    res["E2E-02_disparo_P1"]["rearme_sin_confirmar"] = next((c["estado"] for c in cmds if c["comando"]["id"] == r1.get("id")), None)
    # E2E-03
    base()
    req(ACTIVO, "POST", "/api/fallos", {"tipo": "fuga_ramal_A", "area_cm2": 20})
    t_det, d = esperar(lambda d: d["diagnostico"].get("estado") == "fuga_ramal_A", 60, 0.5)
    t_rec, d = esperar(lambda d: (d.get("recomendacion") or {}).get("estado") == "propuesta", 30, 0.5)
    rec = d.get("recomendacion") or {}
    est = d["estimaciones"].get("fuga") or estado()["estimaciones"].get("fuga")
    fuga_real = req(ACTIVO, "GET", "/api/estado")[1]["verdad_fisica"].get("Q_fuga")  # antes de aislar
    code, _ = req(GEMELO, "POST", f"/api/vivo/recomendacion/{rec.get('id')}/aplicar", {}, op)
    t_apl, _ = esperar(lambda d: (d.get("recomendacion") or {}).get("estado") == "aplicada", 20, 0.5)
    res["E2E-03_fuga_A"] = {"t_diagnostico_s": t_det, "fuga_estimada": est, "fuga_real_Ls_segun_activo": fuga_real,
                            "maqueta": d["diagnostico"].get("maqueta"), "recomendacion": rec.get("resumen"), "t_aplicada_s": t_apl,
                            "ok": None not in (t_det, t_rec, t_apl)}
    # E2E-04
    base()
    req(ACTIVO, "POST", "/api/fallos", {"tipo": "sensor", "tag": "FT-B", "modo": "congelado"})
    t_det, d = esperar(lambda d: d["tags"]["FT-B"]["motivo"] == "posible_congelado"
                       and any(a["id"] == "sensor_FT-B" for a in d["alertas_activas"]), 60, 0.5)
    res["E2E-04_FT-B_congelado"] = {"t_deteccion_s": t_det, "alerta": [a["texto"] for a in d["alertas_activas"] if a["id"] == "sensor_FT-B"],
                                    "ok": t_det is not None and any(a["id"] == "sensor_FT-B" for a in d["alertas_activas"])}
    # E2E-05
    base()
    req(ACTIVO, "POST", "/api/fallos", {"tipo": "corte_comunicaciones", "activo": True})
    t_det, d = esperar(lambda d: d["activo"]["estado"] == "offline" or d["tags"]["FT-A"]["q"] == "BAD", 30, 0.5)
    motivo, activo_corte = d["tags"]["FT-A"]["motivo"], dict(d["activo"])
    time.sleep(15)
    req(ACTIVO, "POST", "/api/fallos", {"tipo": "corte_comunicaciones", "activo": False})
    t_rec, d = esperar(lambda d: d["activo"]["estado"] == "online" and d["tags"]["FT-A"]["q"] == "GOOD", 40, 0.5)
    time.sleep(4)
    h = req(GEMELO, "GET", "/api/vivo/historico/FT-A?limite=200")[1]["lecturas"]
    res["E2E-05_corte"] = {"t_deteccion_s": t_det, "motivo_calidad": motivo, "estado_activo_en_corte": activo_corte,
                           "t_recuperacion_s": t_rec, "lecturas_reenviadas_en_historico": sum(l["retrasado"] for l in h),
                           "ok": None not in (t_det, t_rec) and sum(l["retrasado"] for l in h) > 0}
    # E2E-06
    c1, _ = req(GEMELO, "POST", "/api/vivo/comandos", NORMAL)
    c2, _ = req(GEMELO, "POST", "/api/vivo/comandos", NORMAL, secreto("API_TOKEN_LECTOR"))
    res["E2E-06_seguridad"] = {"sin_token": c1, "token_lector": c2, "ok": c1 == 401 and c2 == 403}
    # E2E-07
    base()
    req(ACTIVO, "POST", "/api/fallos", {"tipo": "dosificadora_parada", "activo": True})
    t_det, d = esperar(lambda d: any(a["id"].startswith(("calidad_AT-CL", "cierre_AT-CL")) for a in d["alertas_activas"]), 240, 1)
    res["E2E-07_cloro"] = {"t_alerta_s": t_det, "alertas": [a["texto"] for a in d["alertas_activas"] if "AT-CL" in a["id"]],
                           "destinatario": next((a["destinatario"] for a in d["alertas_activas"] if "AT-CL" in a["id"]), None), "ok": t_det is not None}
    base()
    res["resumen"] = {k: v["ok"] for k, v in res.items()}
    out = ROOT / "docs" / "evidencias" / "e2e_resultados.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(res, indent=1, ensure_ascii=False, default=str), encoding="utf-8")
    print(json.dumps(res["resumen"], indent=1))
    return 0 if all(res["resumen"].values()) else 1


if __name__ == "__main__":
    sys.exit(main())
