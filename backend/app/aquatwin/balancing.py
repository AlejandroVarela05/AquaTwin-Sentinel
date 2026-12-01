"""Equilibrado de ramales: cálculo de los coeficientes K de las válvulas TCV (VE-A/B/C).

Simulamos la puesta en marcha que haría un técnico: con P1 en servicio y los tres toboganes abiertos,
estrangulamos cada ramal hasta que su tobera reciba el caudal de diseño. Cada iteración ejecuta
EPANET; el K necesario sale de la diferencia entre la carga disponible aguas arriba de la válvula y la
carga que necesita el montante para entregar Q_diseño:  K = 2g·(H_disp − H_nec) / v².
Si H_disp < H_nec el ramal no puede llegar al diseño ni con la válvula abierta (lo informamos).
"""
from __future__ import annotations

from pathlib import Path

import yaml

from . import MODEL_DIR
from .hydraulics import G, headloss_pipe, ls_to_m3s, velocity
from .network import ScenarioConfig
from .params import Params
from .runner import run


def balance(p: Params, cfg: ScenarioConfig | None = None, iters: int = 40, tol_ls: float = 0.05, workdir=None) -> dict:
    cfg = cfg or ScenarioConfig(scenario_id="BAL")
    K = {"VE-A": 0.0, "VE-B": 0.0, "VE-C": 0.0}
    history = []
    err, status = 0.0, {}
    for it in range(iters):
        cfg.tcv_settings = dict(K)
        r = run(p, cfg, workdir)
        flows = r.link_flow.iloc[0]
        heads = r.node_head.iloc[0]
        err, status = 0.0, {}
        for s, b in r.net["branches"].items():
            if not cfg.slides_open.get(s, True):
                continue  # ramal cerrado: su válvula no se toca
            qd = b["Qd"]
            d_m = b["D_mm"] / 1000.0
            riser = r.net["links"][b["riser"]]
            # carga necesaria aguas abajo de la válvula para servir qd: cota tobera + p tobera + pérdidas montante
            va = r.net["links"][b["valve"]]
            h_need = (b["z_nozzle"] + r.net["p_noz"] + headloss_pipe(ls_to_m3s(qd), riser["L"], d_m, riser["eps"], riser["K"])
                      + headloss_pipe(ls_to_m3s(qd), va["L"], d_m, va["eps"], va["K"]))
            h_avail = float(heads[f"J-{b['branch']}0"])
            v = velocity(ls_to_m3s(qd), d_m)
            k_new = max(0.0, 2 * G * (h_avail - h_need) / v ** 2)
            tcv = b["tcv"]
            K[tcv] = 0.5 * K[tcv] + 0.5 * k_new  # relajación para estabilidad
            q = float(flows[b["riser"]])
            if h_avail >= h_need - 1e-6:  # solo cuenta el error de ramales que pueden alcanzar el diseño
                err = max(err, abs(q - qd))
            status[s] = {"Q_Ls": round(q, 3), "Qd": qd, "H_disp": round(h_avail, 3), "H_nec": round(h_need, 3),
                         "K": round(K[tcv], 3), "alcanzable": h_avail >= h_need - 1e-6}
        history.append({"iter": it, "max_err_Ls": round(err, 4), "K": dict(K)})
        if err < tol_ls:
            break
    return {"tcv_K": {k: round(v, 3) for k, v in K.items()}, "estado": status, "iteraciones": len(history),
            "error_max_Ls": round(err, 4), "historial": history}


def save_balance(result: dict, path: Path = MODEL_DIR / "equilibrado.yaml") -> None:
    doc = {"descripcion": "Coeficientes K de las válvulas de equilibrado (TCV) tras la puesta en marcha simulada "
                          "con P1 y los tres toboganes abiertos. Clase B (derivado con EPANET).",
           "data_id": "D-EQU-01", "clase": "B", "fuente_id": "CALCULO_EPANET",
           "tcv_K": result["tcv_K"], "estado_final": result["estado"],
           "iteraciones": result["iteraciones"], "error_max_Ls": result["error_max_Ls"]}
    path.write_text(yaml.safe_dump(doc, allow_unicode=True, sort_keys=False))
