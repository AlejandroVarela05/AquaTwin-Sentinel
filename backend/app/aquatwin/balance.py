"""Balance volumétrico del vaso de llegada R0 (fuera de EPANET), con paso de 1 minuto.

    dV/dt = Q_retorno(t) - Q_bombeado(t) + Q_reposición(t) - Q_evaporación - Q_arrastre(t) - Q_fuga(t)
    Q_retorno(t) = Q_toberas(t - τ) + Q_bypass(t)   (el agua de los toboganes vuelve con retardo τ)

El caudal recirculado NO es consumo: solo evaporación, arrastre, purgas de lavado y fugas son pérdidas
netas, y la reposición de red las compensa. Todos los términos de pérdida son hipótesis (clase C) salvo
los caudales, que salen de EPANET.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .params import Params


def simulate(p: Params, ts: pd.DataFrame, t0: float = 0.0, t1: float = 24.0, makeup_ok: bool = True,
             backwash_at: float = 20.0) -> pd.DataFrame:
    dt_h = 1 / 60
    t = np.arange(t0, t1, dt_h)
    idx = np.clip(np.searchsorted(ts.t_h.to_numpy(), t + 1e-9, side="right") - 1, 0, len(ts) - 1)
    q_noz = (ts["Q_TBG-A"] + ts["Q_TBG-B"] + ts["Q_TBG-C"]).to_numpy()[idx]  # L/s
    q_pump = (ts["Q_P1"] + ts["Q_P2"]).to_numpy()[idx]
    q_leak = ts["Q_fuga"].to_numpy()[idx]
    q_bypass = np.clip(q_pump - q_noz - q_leak, 0, None)
    tau = int(round(p.v("balance_agua.retardo_retorno") / 60))
    q_ret = np.r_[np.zeros(tau), q_noz[:-tau] if tau else q_noz] + q_bypass
    area = p.v("vaso_R0.superficie_lamina")
    evap = p.v("balance_agua.evaporacion") / 1000 * area / 86400 * 1000  # L/s
    a_open, a_close = 10.5, 19.5
    riders = np.where((t >= a_open) & (t < a_close), 3 * p.v("balance_agua.usuarios_hora_por_tobogan"), 0)
    q_drag = riders * p.v("balance_agua.arrastre_por_usuario") / 3600  # L/s
    q_bw = np.where((t >= backwash_at) & (t < backwash_at + 0.25), p.v("balance_agua.volumen_contralavado_dia") * 1000 / 900, 0)
    on, off = p.v("balance_agua.nivel_reposicion_on"), p.v("balance_agua.nivel_reposicion_off")
    q_mu_max = p.v("balance_agua.caudal_reposicion") if makeup_ok else 0.0
    h = np.zeros(len(t))
    mu = np.zeros(len(t))
    level, filling = 0.0, False
    for i in range(len(t)):
        if level <= on:
            filling = True
        if level >= off:
            filling = False
        mu[i] = q_mu_max if filling else 0.0
        # la fuga ya no vuelve (no está en q_ret): no la restamos otra vez
        dq = q_ret[i] - q_pump[i] + mu[i] - evap - q_drag[i] - q_bw[i]  # L/s
        level += dq / 1000 * 60 / area
        h[i] = level
    return pd.DataFrame({"t_h": t, "nivel_rel_m": h, "Q_bombeado_Ls": q_pump, "Q_retorno_Ls": q_ret, "Q_reposicion_Ls": mu,
                         "Q_evaporacion_Ls": evap, "Q_arrastre_Ls": q_drag, "Q_lavado_Ls": q_bw, "Q_fuga_Ls": q_leak,
                         "clase_dato": "B/C: caudales EPANET + términos de pérdida hipotéticos"})


def summary(bal: pd.DataFrame) -> dict:
    dt_s = 60
    vol = lambda c: float(bal[c].sum() * dt_s / 1000)  # m3
    rec = vol("Q_bombeado_Ls")
    losses = vol("Q_arrastre_Ls") + float(bal["Q_evaporacion_Ls"].iloc[0] * 86400 / 1000 * (len(bal) / 1440)) + vol("Q_lavado_Ls") + vol("Q_fuga_Ls")
    return {"volumen_recirculado_m3": round(rec, 1), "perdidas_netas_m3": round(losses, 2),
            "evaporacion_m3": round(float(bal["Q_evaporacion_Ls"].iloc[0] * 86400 / 1000 * (len(bal) / 1440)), 2),
            "arrastre_m3": round(vol("Q_arrastre_Ls"), 2), "lavado_m3": round(vol("Q_lavado_Ls"), 2), "fuga_m3": round(vol("Q_fuga_Ls"), 2),
            "reposicion_m3": round(vol("Q_reposicion_Ls"), 2), "nivel_min_cm": round(100 * float(bal.nivel_rel_m.min()), 2),
            "nivel_max_cm": round(100 * float(bal.nivel_rel_m.max()), 2), "nivel_final_cm": round(100 * float(bal.nivel_rel_m.iloc[-1]), 2),
            "cierre_balance_m3": round(rec - vol("Q_retorno_Ls"), 2)}
