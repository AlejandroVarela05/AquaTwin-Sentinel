"""Experimento reproducible de detección y diagnóstico (M0 umbrales, M1 residuos físicos, M2 bosque aleatorio).

Uso:  python ai/experiments/run_ai_experiments.py [--rep 3] [--ntrain 150] [--ntest 100]
Semillas: entrenamiento 1000+i, prueba 5000+i, prueba «difícil» 9000+i (severidades no vistas), por réplica r
desplazadas en 100000·r. La división es por episodio: ninguna fila de un episodio de prueba se usa al entrenar.
Salidas: ai/experiments/resultados_ia.json, ai/datasets/*.csv.gz, ai/models/*.json, results/figures/ia_*.png
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend" / "app"))
from aquatwin import figures as fg  # noqa: E402
from aquatwin.detection import (CLASSES, M0Thresholds, M1Residuals, M2Forest, episode_measurements,  # noqa: E402
                                sample_episode)
from aquatwin.provenance import dump_json, run_metadata  # noqa: E402
from aquatwin.sensors import CONFIG_COMPLETA, CONFIG_MINIMA  # noqa: E402

OUT = ROOT / "ai" / "experiments"
DS = ROOT / "ai" / "datasets"
MOD = ROOT / "ai" / "models"
FIG = ROOT / "results" / "figures"


def build(prefix, base_seed, n, sensors, hard=False, noise=1.0):
    eps = []
    for i in range(n):
        ep = sample_episode(f"{prefix}{i:03d}", base_seed + i, hard=hard, noise_scale=noise)
        meas, truth = episode_measurements(ep, sensors)
        eps.append((ep, meas, truth))
    return eps


def evaluate(model, eps, sensors, diag=None):
    tp = fp = fn = tn = 0
    delays, detected, n_fault, fa_edges, normal_h = [], 0, 0, 0, 0.0
    diag_true, diag_pred = [], []
    for ep, meas, truth in eps:
        a = model.alarms(meas, ep.slides, sensors)
        pos = (truth["label"] != "normal").to_numpy()
        tp += int((a & pos).sum()); fp += int((a & ~pos).sum()); fn += int((~a & pos).sum()); tn += int((~a & ~pos).sum())
        normal_mask = ~pos
        normal_h += normal_mask.sum() / 60.0
        edges = np.flatnonzero(np.diff(np.r_[0, (a & normal_mask).astype(int)]) == 1)
        fa_edges += len(edges)
        if ep.cls != "normal":
            n_fault += 1
            idx = np.flatnonzero(a & pos)
            visible = not (ep.sensor and ep.sensor not in sensors)
            if len(idx):
                detected += 1
                delays.append((meas.t_h.iloc[idx[0]] - ep.onset_h) * 60)
                if diag is not None:
                    diag_true.append(ep.cls); diag_pred.append(diag(meas, ep, int(idx[0])))
            elif diag is not None:
                diag_true.append(ep.cls); diag_pred.append("no_detectado")
    prec = tp / (tp + fp) if tp + fp else 0.0
    rec = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0.0
    out = {"precision": round(prec, 4), "recall": round(rec, 4), "F1": round(f1, 4),
           "falsas_alarmas_por_100h": round(100 * fa_edges / normal_h, 3) if normal_h else None,
           "tasa_no_detectados": round(1 - detected / n_fault, 4) if n_fault else None,
           "retardo_mediano_min": round(float(np.median(delays)), 1) if delays else None,
           "retardo_p90_min": round(float(np.percentile(delays, 90)), 1) if delays else None,
           "n_episodios": len(eps), "n_fallos": n_fault,
           "matriz_confusion_muestras": {"TP": tp, "FP": fp, "FN": fn, "TN": tn}}
    if diag is not None and diag_true:
        labs = [c for c in CLASSES if c != "normal"] + ["no_detectado"]
        cm = pd.crosstab(pd.Series(diag_true, name="real"), pd.Series(diag_pred, name="diagnóstico")).reindex(
            index=labs[:-1], columns=labs, fill_value=0)
        out["diagnostico_acierto"] = round(float(np.mean(np.array(diag_true) == np.array(diag_pred))), 4)
        out["matriz_confusion_diagnostico"] = cm.to_dict()
    return out


def per_class_recall(model, eps, sensors):
    res = {}
    for c in CLASSES[1:]:
        sub = [e for e in eps if e[0].cls == c]
        if not sub:
            continue
        det = sum(bool((model.alarms(m, ep.slides, sensors) & (t["label"] != "normal").to_numpy()).any()) for ep, m, t in sub)
        res[c] = round(det / len(sub), 3)
    return res


def run_rep(rep, ntrain, ntest, sensors, noise=1.0):
    off = 100000 * rep
    train = build("TR", 1000 + off, ntrain, sensors, noise=noise)
    test = build("TE", 5000 + off, ntest, sensors, noise=noise)
    hard = build("TH", 9000 + off, ntest // 2, sensors, hard=True, noise=noise)
    m0 = M0Thresholds()
    m1 = M1Residuals().fit([(ep, m) for ep, m, t in train if ep.cls == "normal"], sensors)
    m2 = M2Forest(seed=rep).fit(train, sensors)

    def d1(meas, ep, i):
        return m1.diagnose(meas, ep.slides, sensors, i)[0]

    def d2(meas, ep, i):
        pr = m2.predict(meas, sensors)[i:i + 10]
        vals, cnt = np.unique(pr[pr != "normal"], return_counts=True)
        return str(vals[np.argmax(cnt)]) if len(vals) else "normal"

    class Iso:
        def alarms(self, meas, slides, s):
            return m2.iso_alarms(meas, s)

    res = {}
    for name, mdl, dg in (("M0_umbrales", m0, None), ("M1_residuos_fisicos", m1, d1), ("M2_random_forest", m2, d2),
                          ("M2b_isolation_forest", Iso(), None)):
        res[name] = {"prueba": evaluate(mdl, test, sensors, dg), "prueba_dificil": evaluate(mdl, hard, sensors, dg),
                     "recall_por_clase": per_class_recall(mdl, test, sensors)}
    res["_m1_umbral_h"] = m1.h
    res["_m1_sigma"] = m1.sigma
    res["_m2_importancias"] = m2.importances()
    return res, train, test, m1


def summarize(reps):
    keys = ["precision", "recall", "F1", "falsas_alarmas_por_100h", "tasa_no_detectados", "retardo_mediano_min", "diagnostico_acierto"]
    out = {}
    for model in reps[0]:
        if model.startswith("_"):
            continue
        out[model] = {}
        for split in ("prueba", "prueba_dificil"):
            out[model][split] = {}
            for k in keys:
                v = [r[model][split].get(k) for r in reps if r[model][split].get(k) is not None]
                if v:
                    out[model][split][k] = {"media": round(float(np.mean(v)), 4), "desv": round(float(np.std(v)), 4), "n_rep": len(v)}
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rep", type=int, default=3)
    ap.add_argument("--ntrain", type=int, default=150)
    ap.add_argument("--ntest", type=int, default=100)
    a = ap.parse_args()
    t0 = time.time()
    for d in (OUT, DS, MOD, FIG):
        d.mkdir(parents=True, exist_ok=True)
    results = {"meta": run_metadata("IA", None, {"ntrain": a.ntrain, "ntest": a.ntest, "replicas": a.rep,
                                                  "clases": CLASSES, "division": "por episodio (semillas disjuntas)"})}
    for cfg_name, sensors in (("completa", CONFIG_COMPLETA), ("minima", CONFIG_MINIMA)):
        reps = []
        for rep in range(a.rep):
            r, train, test, m1 = run_rep(rep, a.ntrain, a.ntest, sensors)
            reps.append(r)
            if rep == 0 and cfg_name == "completa":
                idx = pd.DataFrame([{**vars(ep), "split": "train"} for ep, _, _ in train] +
                                   [{**vars(ep), "split": "test"} for ep, _, _ in test])
                idx.to_csv(DS / "indice_episodios.csv", index=False)
                pd.concat([m.assign(eid=ep.eid, label=t["label"]) for ep, m, t in train]).to_csv(
                    DS / "train_rep0_completa.csv.gz", index=False, float_format="%.4f")
                pd.concat([m.assign(eid=ep.eid, label=t["label"]) for ep, m, t in test]).to_csv(
                    DS / "test_rep0_completa.csv.gz", index=False, float_format="%.4f")
                dump_json({"umbral_h": m1.h, "sigma": m1.sigma, "lambda_ewma": m1.lam,
                           "firmas": {k: v.tolist() for k, v in m1.signatures.items()}, "sensores": sensors},
                          MOD / "m1_residuos.json")
        results[f"config_{cfg_name}"] = {"resumen": summarize(reps), "replica0": reps[0]}
    # sensibilidad al ruido (configuración completa, réplica 0)
    results["sensibilidad_ruido"] = {}
    for ns in (2.0, 3.0):
        r, *_ = run_rep(0, a.ntrain, a.ntest, CONFIG_COMPLETA, noise=ns)
        results["sensibilidad_ruido"][f"x{ns:g}"] = {m: r[m]["prueba"] for m in r if not m.startswith("_")}
    results["duracion_s"] = round(time.time() - t0, 1)
    dump_json(results, OUT / "resultados_ia.json")
    # figura comparativa
    s = results["config_completa"]["resumen"]
    models = [m for m in s]
    fig_vals = {"F1": [s[m]["prueba"]["F1"]["media"] for m in models],
                "Recall": [s[m]["prueba"]["recall"]["media"] for m in models]}
    fg.bar([m.replace("_", " ") for m in models], fig_vals["F1"], "F1 (muestras, prueba)",
           "Detección: F1 medio en prueba (3 réplicas, sensores completos)", FIG / "ia_f1_modelos.png",
           src="Fuente: ai/experiments/resultados_ia.json. Datos SINTÉTICOS (EPANET + ruido), división por episodio.")
    print(json.dumps({k: {m: v["prueba"] for m, v in results[k]["resumen"].items()} for k in ("config_completa", "config_minima")}, indent=1)[:4000])
    print("duración", results["duracion_s"], "s")


if __name__ == "__main__":
    main()
