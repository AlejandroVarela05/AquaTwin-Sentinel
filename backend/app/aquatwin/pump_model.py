"""M-BOMBA: modelo paramétrico de curva H-Q con leyes de semejanza, CALIBRADO y VALIDADO con datos reales.

Datos reales disponibles (clase A): tablas H-Q del catálogo Lowara e-NSC 4 polos 50 Hz (pág. 43, ensayo
según ISO 9906:2012 grado 3B declarado por el fabricante), en data/processed/lowara_ensc_4p50_qh.csv.
No son medidas de NUESTRA instalación (que es ficticia), sino del producto del fabricante.

Modelo (semejanza por recorte de rodete con exponentes calibrables):
    H(Q; D) = r^m · P_g(q'),   r = D/D0,   q' = Q / r^n,   P_g polinomio de grado g en q'
  * Estructura (grado g) elegida SOLO con los datos de calibración: validación cruzada «deja uno fuera»
    en cada curva de calibración (grado 2 frente a 3). La curva de validación no interviene en la elección.
  * Variante clásica: m = 2, n = 1 (leyes de afinidad de los libros), calibrada con UNA curva (D0).
  * Variante generalizada: (coeficientes, m, n) calibrados con DOS curvas del mismo cuerpo.
Validación INDEPENDIENTE: la curva de un tercer rodete que NO interviene en el ajuste.
Métricas declaradas: RMSE (m), sesgo (m), error máximo relativo (%), R². Criterio de aceptación PROPIO
del caso (hipótesis): error máximo ≤ 5 % de H en el rango de caudal del catálogo. No usamos la tolerancia
de la norma ISO 9906 porque no hemos leído su texto.
"""
from __future__ import annotations

from functools import lru_cache

import numpy as np
import pandas as pd

from . import DATA_DIR, RESULTS_DIR
from .provenance import dump_json

CSV = DATA_DIR / "processed" / "lowara_ensc_4p50_qh.csv"
CRITERIO_ERROR_MAX_PCT = 5.0
# cuerpo -> rodetes de calibración (el primero es D0) y rodete de validación independiente
FAMILIAS = {"e-NSC 150-315": {"calibracion": ["e-NSC 150-315/450", "e-NSC 150-315/300"], "validacion": "e-NSC 150-315/370"},
            "e-NSC 125-250": {"calibracion": ["e-NSC 125-250/150"], "validacion": "e-NSC 125-250/110"}}
FICHAS = {"P1": "e-NSC 150-315/300", "P2": "e-NSC 125-250/150"}


def _datos() -> pd.DataFrame:
    return pd.read_csv(CSV)


def _base(q: np.ndarray, g: int) -> np.ndarray:
    return np.c_[[q ** k for k in range(g + 1)]].T


def ajustar(q: np.ndarray, h: np.ndarray, g: int = 3) -> np.ndarray:
    return np.linalg.lstsq(_base(q, g), h, rcond=None)[0]


def predecir(coef, d0: float, d: float, q: np.ndarray, m: float = 2.0, n: float = 1.0) -> np.ndarray:
    r = d / d0
    qs = np.asarray(q, float) / r ** n
    return r ** m * (_base(qs, len(coef) - 1) @ np.asarray(coef))


def loo_rmse(q: np.ndarray, h: np.ndarray, g: int) -> float:
    e = []
    for i in range(len(q)):
        k = np.ones(len(q), bool)
        k[i] = False
        e.append(float((_base(q[i:i + 1], g) @ ajustar(q[k], h[k], g))[0]) - h[i])
    return round(float(np.sqrt(np.mean(np.square(e)))), 3)


def elegir_grado(curvas) -> tuple[int, dict]:
    tabla = {g: [loo_rmse(q, h, g) for _, q, h in curvas] for g in (2, 3)}
    g = min(tabla, key=lambda k: np.mean(tabla[k]))
    return g, {f"grado_{k}": v for k, v in tabla.items()}


def ajustar_generalizado(curvas: list[tuple[float, np.ndarray, np.ndarray]], d0: float, g: int = 3) -> tuple[np.ndarray, float, float]:
    """Rejilla en (m, n) y mínimos cuadrados lineales en (a, b, c) para cada pareja."""
    best = None
    for m in np.arange(1.0, 3.501, 0.02):
        for n in np.arange(0.0, 2.001, 0.02):
            rows, ys = [], []
            for d, q, h in curvas:
                r = d / d0
                qs = q / r ** n
                rows.append(_base(qs, g) * r ** m)
                ys.append(h)
            A, y = np.vstack(rows), np.concatenate(ys)
            coef = np.linalg.lstsq(A, y, rcond=None)[0]
            sse = float(np.sum((A @ coef - y) ** 2))
            if best is None or sse < best[0]:
                best = (sse, coef, float(m), float(n))
    return best[1], round(best[2], 2), round(best[3], 2)


def metricas(h_obs: np.ndarray, h_pred: np.ndarray) -> dict:
    e = h_pred - h_obs
    return {"n": int(len(e)), "RMSE_m": round(float(np.sqrt(np.mean(e ** 2))), 3), "sesgo_m": round(float(e.mean()), 3),
            "error_max_pct": round(float(np.max(np.abs(e) / h_obs) * 100), 2),
            "R2": round(float(1 - np.sum(e ** 2) / np.sum((h_obs - h_obs.mean()) ** 2)), 4)}


def _curva(df, modelo):
    g = df[df.modelo == modelo]
    return float(g.diametro_rodete_mm.iloc[0]), g.Q_Ls.to_numpy(), g.H_m.to_numpy()


def _puntos(q, h, hp):
    return [{"Q_Ls": float(a), "H_catalogo_m": float(b), "H_modelo_m": round(float(c), 2)} for a, b, c in zip(q, h, hp)]


@lru_cache(maxsize=1)
def validar() -> dict:
    df = _datos()
    out = {"datos": "Catálogo Lowara e-NSC (B02_LOWARA_ENSC_2015_DE, pág. 43), clase A",
           "criterio_aceptacion": f"error máximo ≤ {CRITERIO_ERROR_MAX_PCT} % de H (criterio propio del caso)", "familias": {}}
    for fam, cfg in FAMILIAS.items():
        cal = [_curva(df, m) for m in cfg["calibracion"]]
        d0, q0, h0 = cal[0]
        dv, qv, hv = _curva(df, cfg["validacion"])
        g, loo = elegir_grado(cal)
        coef = ajustar(q0, h0, g)
        res = {"rodete_referencia": cfg["calibracion"][0], "D0_mm": d0, "rodete_validacion": cfg["validacion"], "Dv_mm": dv,
               "estructura": {"grado_polinomio": g, "RMSE_LOO_m_por_curva_de_calibracion": loo,
                              "regla": "menor RMSE medio «deja uno fuera» en las curvas de calibración"}}
        # 1) validación intra-curva (ajuste con puntos pares, prueba con impares; grado 2 para no sobreajustar 5 puntos)
        c2 = ajustar(q0[::2], h0[::2], 2)
        res["intra_curva"] = metricas(h0[1::2], predecir(c2, d0, d0, q0[1::2]))
        # 2) afinidad clásica (m=2, n=1) calibrada con D0
        hp = predecir(coef, d0, dv, qv)
        res["afinidad_clasica"] = {"coeficientes": [round(float(x), 6) for x in coef], "m": 2.0, "n": 1.0,
                                   "calibracion": metricas(h0, predecir(coef, d0, d0, q0)),
                                   "validacion": {**metricas(hv, hp), "puntos": _puntos(qv, hv, hp)}}
        res["afinidad_clasica"]["validacion"]["acepta"] = res["afinidad_clasica"]["validacion"]["error_max_pct"] <= CRITERIO_ERROR_MAX_PCT
        # 3) afinidad generalizada, si hay dos curvas de calibración
        if len(cal) >= 2:
            cg, m, n = ajustar_generalizado(cal, d0, g)
            hpg = predecir(cg, d0, dv, qv, m, n)
            hcal = np.concatenate([predecir(cg, d0, d, q, m, n) for d, q, _ in cal])
            res["afinidad_generalizada"] = {"coeficientes": [round(float(x), 6) for x in cg], "m": m, "n": n,
                                            "calibracion": metricas(np.concatenate([h for *_, h in cal]), hcal),
                                            "validacion": {**metricas(hv, hpg), "puntos": _puntos(qv, hv, hpg)}}
            res["afinidad_generalizada"]["validacion"]["acepta"] = res["afinidad_generalizada"]["validacion"]["error_max_pct"] <= CRITERIO_ERROR_MAX_PCT
            res["rango_validez_D_mm"] = [min(d for d, *_ in cal), max(d for d, *_ in cal)]
        out["familias"][fam] = res
    return out


def modelo_bomba(ficha: str) -> dict:
    """Modelo para una bomba del caso (P1/P2) o un modelo de catálogo: coeficientes y función H(Q)."""
    nombre = FICHAS.get(ficha, ficha)
    df = _datos()
    g = df[df.modelo == nombre]
    if g.empty:
        raise KeyError(f"modelo de bomba desconocido: {ficha}")
    fam = next((f for f in FAMILIAS if nombre.startswith(f)), None)
    val = validar()["familias"].get(fam) if fam else None
    grado = val["estructura"]["grado_polinomio"] if val else 3
    coef = ajustar(g.Q_Ls.to_numpy(), g.H_m.to_numpy(), grado)
    return {"coeficientes": {"polinomio_en_Q": [float(c) for c in coef], "unidades": "H en m, Q en L/s; H = sum(c_k Q^k)"},
            "H": lambda q: float(_base(np.array([q], float), grado)[0] @ coef),
            "validacion": None if val is None else {"intra_curva": val["intra_curva"],
                                                    **{k: {kk: vv for kk, vv in val[k]["validacion"].items() if kk != "puntos"}
                                                       for k in ("afinidad_clasica", "afinidad_generalizada") if k in val}}}


def guardar() -> dict:
    out = validar()
    outdir = RESULTS_DIR / "validacion_modelos"
    outdir.mkdir(parents=True, exist_ok=True)
    dump_json(out, outdir / "m_bomba_validacion.json")
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    df = _datos()
    fig, axs = plt.subplots(1, 2, figsize=(10.5, 3.9))
    for ax, (fam, cfg) in zip(axs, FAMILIAS.items()):
        r = out["familias"][fam]
        mod = r.get("afinidad_generalizada") or r["afinidad_clasica"]
        cg, m, n = np.array(mod["coeficientes"]), mod["m"], mod["n"]
        for name in cfg["calibracion"] + [cfg["validacion"]]:
            d, q, h = _curva(df, name)
            qq = np.linspace(0, q.max(), 60)
            val = name == cfg["validacion"]
            ax.plot(q, h, "s" if val else "o", ms=4, label=f"{name.split(' ')[-1]} catálogo (D={d:.0f} mm){' · VALIDACIÓN' if val else ''}")
            ax.plot(qq, predecir(cg, r["D0_mm"], d, qq, m, n), "--" if val else "-", lw=1)
        e = mod["validacion"]
        ax.set_title(f"{fam} · m={m}, n={n} · validación: RMSE {e['RMSE_m']} m, máx {e['error_max_pct']} %", fontsize=8.5)
        ax.set_xlabel("Q (L/s)")
        ax.set_ylabel("H (m)")
        ax.grid(alpha=0.3)
        ax.legend(fontsize=6.5)
    fig.text(0.01, 0.01, "Fuente: catálogo Lowara e-NSC, pág. 43 (datos reales del fabricante, clase A); líneas: modelo M-BOMBA (backend/app/aquatwin/pump_model.py).", fontsize=7)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    fig.savefig(outdir / "m_bomba_validacion.png", dpi=150)
    plt.close(fig)
    return out


if __name__ == "__main__":
    import json
    o = guardar()
    for f, r in o["familias"].items():
        print(f, "intra", r["intra_curva"])
        for k in ("afinidad_clasica", "afinidad_generalizada"):
            if k in r:
                print("  ", k, "m", r[k]["m"], "n", r[k]["n"], "cal", r[k]["calibracion"], "VAL", {a: b for a, b in r[k]["validacion"].items() if a != "puntos"})
