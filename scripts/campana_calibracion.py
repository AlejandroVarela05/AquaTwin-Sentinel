"""Campaña de CALIBRACIÓN y VALIDACIÓN del modelo hidráulico del gemelo (M-HID) con datos del activo.

Requiere el sistema en marcha (scripts/arrancar_todo.sh). Recorre la cadena real de datos:
  comando (API del gemelo, rol OPERADOR) -> MQTT -> activo -> MQTT -> conector -> lago/histórico -> este script.

* Configuraciones de CALIBRACIÓN (P1 con 3 combinaciones de toboganes) y de VALIDACIÓN independiente
  (otras 4 configuraciones, incluida la reserva P2 que usa el motor de decisión). Ningún dato de validación
  interviene en el ajuste.
* Ajuste: rejilla en rugosidad (mm), factor de altura de P1 y presión residual en tobera (m); mínimo chi².
* Criterios de aceptación DECLARADOS ANTES de ejecutar (hipótesis del caso, ver CRITERIOS).
* Salidas: model/calibracion_activo.yaml (parámetros + sigma del modelo = RMSE de validación por tag),
  results/validacion_modelos/m_hid_*.json|csv|png. Después pide al gemelo que recargue la calibración.
Los datos son del ACTIVO SIMULADO (sintéticos): no es una calibración de campo.
"""
from __future__ import annotations

import itertools
import json
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend" / "app"))
from aquatwin.live.config import secreto  # noqa: E402
from aquatwin.live.hydro import Fisica, Hidraulica, Operacion  # noqa: E402
from aquatwin.network import default_tcv_settings  # noqa: E402
from aquatwin.params import load_params  # noqa: E402
from aquatwin.provenance import dump_json  # noqa: E402

API = "http://127.0.0.1:8765"
OUT = ROOT / "results" / "validacion_modelos"
TAGS = ["FT-TOT", "FT-A", "FT-B", "FT-C", "PT-HDR", "PT-A", "PT-B", "PT-C", "JT-P1", "JT-P2"]
VAR = {"FT-TOT": "Q_TOT", "FT-A": "Q_TBG-A", "FT-B": "Q_TBG-B", "FT-C": "Q_TBG-C", "PT-HDR": "P_HDR_m", "PT-A": "P_A1_m",
       "PT-B": "P_B1_m", "PT-C": "P_C1_m", "JT-P1": "Pel_P1_kW", "JT-P2": "Pel_P2_kW"}
SIGMA = {"FT-TOT": 0.6, "FT-A": 0.25, "FT-B": 0.25, "FT-C": 0.35, "PT-HDR": 0.08, "PT-A": 0.08, "PT-B": 0.08, "PT-C": 0.08, "JT-P1": 0.35, "JT-P2": 0.25}
CALIBRACION = [("P1",), ("TBG-A", "TBG-B", "TBG-C")], [("P1",), ("TBG-A", "TBG-C")], [("P1",), ("TBG-B", "TBG-C")]
VALIDACION = [("P1",), ("TBG-A", "TBG-B")], [("P2",), ("TBG-A", "TBG-B")], [("P2",), ("TBG-C",)], [("P1", "P2"), ("TBG-A", "TBG-B", "TBG-C")]
# Criterios de aceptación (RMSE en validación), fijados ANTES de la primera ejecución:
CRITERIOS = {"caudal_tobogan_Ls": 1.0, "caudal_total_Ls": 2.0, "presion_m": 0.5, "potencia_kW": 1.0}
MUESTRAS_S, ESPERA_S = 30.0, 8.0


def _req(method, path, body=None, token=None):
    r = urllib.request.Request(API + path, method=method, data=None if body is None else json.dumps(body).encode(),
                               headers={"Content-Type": "application/json", **({"Authorization": f"Bearer {token}"} if token else {})})
    with urllib.request.urlopen(r, timeout=30) as f:
        return json.loads(f.read())


def medir(bombas, toboganes) -> dict:
    tok = secreto("API_TOKEN_OPERADOR")
    _req("POST", "/api/vivo/comandos", {"accion": "aplicar_configuracion", "bombas": list(bombas), "toboganes": list(toboganes),
                                        "aislar_ramales": [], "tcv_K": default_tcv_settings()}, tok)
    time.sleep(ESPERA_S)  # régimen permanente + varias publicaciones con la nueva configuración
    desde = datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")
    time.sleep(MUESTRAS_S)
    est = _req("GET", "/api/vivo/estado")
    ys = est["tags"]
    assert sorted(b for b in ("P1", "P2") if ys[f"YS-{b}"]["v"] == 1) == sorted(bombas), "el activo no aplicó la configuración"
    out = {}
    for t in TAGS:
        lec = [l["v"] for l in _req("GET", f"/api/vivo/historico/{t}?desde={desde}")["lecturas"] if l["q"] == "GOOD" and l["v"] is not None]
        out[t] = {"media": float(np.mean(lec)), "n": len(lec)}
    return out


def main():
    hid = Hidraulica(load_params())
    medidas = {}
    for grupo, confs in (("calibracion", CALIBRACION), ("validacion", VALIDACION)):
        for b, s in confs:
            k = f"{grupo}|{'+'.join(b)}|{'+'.join(x[-1] for x in s)}"
            print("midiendo", k, flush=True)
            medidas[k] = {"grupo": grupo, "bombas": b, "toboganes": s, "datos": medir(b, s)}
    # vuelta a la configuración normal
    _req("POST", "/api/vivo/comandos", {"accion": "aplicar_configuracion", "bombas": ["P1"], "toboganes": ["TBG-A", "TBG-B", "TBG-C"],
                                        "aislar_ramales": [], "tcv_K": default_tcv_settings()}, secreto("API_TOKEN_OPERADOR"))

    def pred(fis, b, s):
        return hid.estado(Operacion(bombas=b, toboganes=s, tcv_K=default_tcv_settings()), fis)

    def fis_de(eps, hf, pn):
        return Fisica(rugosidad_mm=eps, factor_altura_P1=hf, factor_rend_P1=1 - 0.6 * (1 - hf), p_tobera_m=pn)

    cal = [m for m in medidas.values() if m["grupo"] == "calibracion"]
    rows = []
    for eps, hf, pn in itertools.product([0.0015, 0.01, 0.02, 0.03, 0.04, 0.05, 0.07, 0.10], np.round(np.arange(0.94, 1.0001, 0.005), 3),
                                         [1.0, 1.25, 1.5, 1.75, 2.0, 2.25]):
        f = fis_de(eps, float(hf), pn)
        chi = 0.0
        for m in cal:
            st = pred(f, m["bombas"], m["toboganes"])
            chi += sum(((st[VAR[t]] - m["datos"][t]["media"]) / SIGMA[t]) ** 2 for t in TAGS)
        rows.append({"rugosidad_mm": eps, "factor_altura_P1": float(hf), "p_tobera_m": pn, "chi2": chi})
    g = pd.DataFrame(rows).sort_values("chi2").reset_index(drop=True)
    OUT.mkdir(parents=True, exist_ok=True)
    g.to_csv(OUT / "m_hid_rejilla_calibracion.csv", index=False)
    best = g.iloc[0]
    dof = len(cal) * len(TAGS) - 3
    ok = g[g.chi2 <= best.chi2 + 4 * max(1.0, best.chi2 / dof)]
    ident = {c: [float(ok[c].min()), float(ok[c].max())] for c in ("rugosidad_mm", "factor_altura_P1", "p_tobera_m")}
    fb = fis_de(float(best.rugosidad_mm), float(best.factor_altura_P1), float(best.p_tobera_m))
    fn = Fisica()

    def errores(fis, grupo):
        e = {t: [] for t in TAGS}
        filas = []
        for k, m in medidas.items():
            if m["grupo"] != grupo:
                continue
            st = pred(fis, m["bombas"], m["toboganes"])
            for t in TAGS:
                d = st[VAR[t]] - m["datos"][t]["media"]
                e[t].append(d)
                filas.append({"configuracion": k, "tag": t, "medido": round(m["datos"][t]["media"], 3), "modelo": round(st[VAR[t]], 3), "error": round(d, 3)})
        met = {t: {"RMSE": round(float(np.sqrt(np.mean(np.square(v)))), 3), "sesgo": round(float(np.mean(v)), 3),
                   "max_abs": round(float(np.max(np.abs(v))), 3)} for t, v in e.items()}
        return met, filas

    def acepta(met):
        lim = {t: CRITERIOS["caudal_tobogan_Ls"] for t in ("FT-A", "FT-B", "FT-C")} | {"FT-TOT": CRITERIOS["caudal_total_Ls"]} | \
              {t: CRITERIOS["presion_m"] for t in ("PT-HDR", "PT-A", "PT-B", "PT-C")} | {t: CRITERIOS["potencia_kW"] for t in ("JT-P1", "JT-P2")}
        return {t: met[t]["RMSE"] <= lim[t] for t in TAGS}, lim

    res = {"aviso": "Datos del ACTIVO SIMULADO recibidos por MQTT (sintéticos), no medidas de campo.",
           "criterios_aceptacion_RMSE": CRITERIOS, "configuraciones": {k: {"grupo": m["grupo"], "bombas": m["bombas"], "toboganes": m["toboganes"],
                                                                          "n_muestras_por_tag": {t: m["datos"][t]["n"] for t in TAGS}} for k, m in medidas.items()},
           "mejor_ajuste": {k: float(best[k]) for k in ("rugosidad_mm", "factor_altura_P1", "p_tobera_m", "chi2")},
           "intervalo_identificabilidad": ident, "chi2_reducido": round(float(best.chi2 / dof), 2)}
    filas_all = []
    for nombre, fis in (("nominal", fn), ("calibrado", fb)):
        for grupo in ("calibracion", "validacion"):
            met, filas = errores(fis, grupo)
            res[f"{nombre}_{grupo}"] = met
            filas_all += [{**f, "modelo_version": nombre, "grupo": grupo} for f in filas]
    ok_tags, lim = acepta(res["calibrado_validacion"])
    res["aceptacion_validacion_calibrado"] = ok_tags
    res["acepta_global"] = all(ok_tags.values())
    pd.DataFrame(filas_all).to_csv(OUT / "m_hid_errores.csv", index=False)
    dump_json(res, OUT / "m_hid_calibracion_validacion.json")
    cal_yaml = {"modelo": "M-HID (EPANET 2.2) calibrado con la campaña de scripts/campana_calibracion.py",
                "fecha_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "datos": "activo simulado vía MQTT (sintético)",
                "parametros": {"rugosidad_mm": float(best.rugosidad_mm), "factor_altura_P1": float(best.factor_altura_P1), "p_tobera_m": float(best.p_tobera_m)},
                "sigma_modelo": {t: max(res["calibrado_validacion"][t]["RMSE"], 0.05) for t in TAGS},
                "validacion_resumen": {"acepta_global": res["acepta_global"], "RMSE_validacion": {t: res["calibrado_validacion"][t]["RMSE"] for t in TAGS}}}
    (ROOT / "model" / "calibracion_activo.yaml").write_text(
        "# Generado por scripts/campana_calibracion.py. NO editar a mano.\n" + yaml.safe_dump(cal_yaml, allow_unicode=True, sort_keys=False), encoding="utf-8")
    _figura(filas_all)
    try:
        _req("POST", "/api/vivo/calibracion/recargar", {}, secreto("API_TOKEN_ADMIN"))
    except Exception as e:  # noqa: BLE001
        print("aviso: el gemelo no recargó la calibración:", e)
    print(json.dumps({k: res[k] for k in ("mejor_ajuste", "intervalo_identificabilidad", "chi2_reducido", "acepta_global")}, indent=1, ensure_ascii=False))
    for k in ("nominal_validacion", "calibrado_validacion"):
        print(k, {t: v["RMSE"] for t, v in res[k].items()})


def _figura(filas):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    df = pd.DataFrame(filas)
    v = df[df.grupo == "validacion"]
    fig, axs = plt.subplots(1, 2, figsize=(10, 4))
    for ax, unidad, tags in ((axs[0], "Caudal (L/s)", ["FT-TOT", "FT-A", "FT-B", "FT-C"]), (axs[1], "Presión (m)", ["PT-HDR", "PT-A", "PT-B", "PT-C"])):
        for ver, mk in (("nominal", "x"), ("calibrado", "o")):
            d = v[(v.modelo_version == ver) & v.tag.isin(tags) & (v.medido > 0.5)]
            ax.plot(d.medido, d.modelo, mk, ms=5, alpha=0.8, label=f"modelo {ver}")
        lo, hi = ax.get_xlim()
        ax.plot([lo, hi], [lo, hi], "k-", lw=0.6)
        ax.set_xlabel(f"Medido por el activo — {unidad}")
        ax.set_ylabel(f"Predicho por el gemelo — {unidad}")
        ax.grid(alpha=0.3)
        ax.legend(fontsize=8)
    fig.suptitle("M-HID: validación con 4 configuraciones NO usadas en la calibración", fontsize=10)
    fig.text(0.01, 0.01, "Fuente: campaña scripts/campana_calibracion.py; datos del activo simulado vía MQTT (sintéticos); results/validacion_modelos/m_hid_errores.csv", fontsize=7)
    fig.tight_layout(rect=(0, 0.04, 1, 0.95))
    fig.savefig(OUT / "m_hid_validacion.png", dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    main()
