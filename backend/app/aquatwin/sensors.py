"""Sensores virtuales: telemetría SINTÉTICA generada desde resultados de EPANET + modelo de error explícito.

Nunca presentamos estos datos como medidas de un parque real. Etiquetas por muestra:
  SINTETICO_SIMULADO   valor «verdadero» de EPANET, sin ruido
  SINTETICO_CON_RUIDO  valor + ruido gaussiano de la clase de precisión supuesta (hipótesis C)
  FALLO_INYECTADO      valor alterado por un fallo de sensor (sesgo, congelado, deriva, pérdida)

Ecuación del generador:  y(t) = x(t)·(1 + b_mul) + b_add + d·(t - t0) + e(t),   e ~ N(0, σ² )
con σ = σ_rel·|x| + σ_abs. Pérdida de paquetes: y(t) = NaN con probabilidad p_loss.
Latencia: y(t) = y(t - L). Congelado: y(t) = y(t0) para t ≥ t0.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

# Catálogo de sensores (ubicación = ID del modelo EPANET y de la escena 3D). Precisiones: hipótesis C
# de clase de instrumento habitual; NO son fichas de un fabricante concreto.
SENSORS = {
    "FT-TOT": {"var": "Q_TOT", "unidad": "L/s", "elemento": "T-COL", "tipo": "caudalímetro electromagnético", "sigma_rel": 0.005, "sigma_abs": 0.10},
    "FT-A": {"var": "Q_TBG-A", "unidad": "L/s", "elemento": "T-A2", "tipo": "caudalímetro electromagnético", "sigma_rel": 0.005, "sigma_abs": 0.10},
    "FT-B": {"var": "Q_TBG-B", "unidad": "L/s", "elemento": "T-B2", "tipo": "caudalímetro electromagnético", "sigma_rel": 0.005, "sigma_abs": 0.10},
    "FT-C": {"var": "Q_TBG-C", "unidad": "L/s", "elemento": "T-C2", "tipo": "caudalímetro electromagnético", "sigma_rel": 0.005, "sigma_abs": 0.10},
    "PT-ASP": {"var": "P_ASP_m", "unidad": "m", "elemento": "J-ASP", "tipo": "transmisor de presión", "sigma_rel": 0.0, "sigma_abs": 0.05},
    "PT-HDR": {"var": "P_HDR_m", "unidad": "m", "elemento": "J-HDR", "tipo": "transmisor de presión", "sigma_rel": 0.0, "sigma_abs": 0.08},
    "PT-A": {"var": "P_A1_m", "unidad": "m", "elemento": "J-A1", "tipo": "transmisor de presión", "sigma_rel": 0.0, "sigma_abs": 0.08},
    "PT-B": {"var": "P_B1_m", "unidad": "m", "elemento": "J-B1", "tipo": "transmisor de presión", "sigma_rel": 0.0, "sigma_abs": 0.08},
    "PT-C": {"var": "P_C1_m", "unidad": "m", "elemento": "J-C1", "tipo": "transmisor de presión", "sigma_rel": 0.0, "sigma_abs": 0.08},
    "JT-P1": {"var": "Pel_P1_kW", "unidad": "kW", "elemento": "P1", "tipo": "analizador de red (potencia)", "sigma_rel": 0.01, "sigma_abs": 0.05},
    "JT-P2": {"var": "Pel_P2_kW", "unidad": "kW", "elemento": "P2", "tipo": "analizador de red (potencia)", "sigma_rel": 0.01, "sigma_abs": 0.05},
}
CONFIG_MINIMA = ["FT-TOT", "PT-HDR", "PT-ASP", "JT-P1"]
CONFIG_COMPLETA = list(SENSORS.keys())
ESSENTIAL = ["FT-A", "FT-B", "FT-C", "PT-HDR"]  # sin ellos no comprobamos la ventana de cada tobogán
SAMPLE_PERIOD_S = 60
LATENCY_S = 2  # latencia nominal supuesta del bus local (hipótesis)


@dataclass
class SensorFault:
    sensor: str
    kind: str  # bias | frozen | drift | loss | latency
    t0_h: float
    value: float = 0.0  # sesgo relativo (bias), deriva por hora relativa (drift), prob. (loss), minutos (latency)


def expand(ts: pd.DataFrame, t_from: float, t_to: float, period_s: int = SAMPLE_PERIOD_S) -> pd.DataFrame:
    """Remuestrea la serie EPANET (paso 5 min) a la frecuencia del sensor por retención de orden cero
    (en régimen permanente el caudal no cambia entre pasos hidráulicos)."""
    t = np.arange(t_from, t_to, period_s / 3600.0)
    idx = np.searchsorted(ts.t_h.to_numpy(), t + 1e-9, side="right") - 1
    out = ts.iloc[np.clip(idx, 0, len(ts) - 1)].reset_index(drop=True).copy()
    out["t_h"] = t
    return out


def generate(truth: pd.DataFrame, seed: int, sensors=None, faults: list[SensorFault] | None = None,
             noise_scale: float = 1.0) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Devuelve (lecturas, etiquetas). ``truth`` contiene las variables de EPANET ya remuestreadas."""
    rng = np.random.default_rng(seed)
    sensors = sensors or CONFIG_COMPLETA
    t = truth.t_h.to_numpy()
    meas = pd.DataFrame({"t_h": t})
    labels = pd.DataFrame({"t_h": t})
    for sid in sensors:
        spec = SENSORS[sid]
        x = truth[spec["var"]].to_numpy(dtype=float)
        sigma = noise_scale * (spec["sigma_rel"] * np.abs(x) + spec["sigma_abs"])
        y = x + rng.normal(0.0, 1.0, len(x)) * sigma
        lab = np.array(["SINTETICO_CON_RUIDO"] * len(x), dtype=object)
        for f in faults or []:
            if f.sensor != sid:
                continue
            m = t >= f.t0_h
            if f.kind == "bias":
                y[m] = y[m] + f.value * np.abs(x[m]).mean() if np.abs(x[m]).mean() > 0 else y[m]
            elif f.kind == "frozen":
                k0 = int(np.argmax(m))
                y[m] = y[k0]
            elif f.kind == "drift":
                y[m] = y[m] + f.value * np.abs(x[m]).mean() * (t[m] - f.t0_h)
            elif f.kind == "loss":
                lost = m & (rng.random(len(x)) < f.value)
                y[lost] = np.nan
            elif f.kind == "latency":
                shift = int(round(f.value * 60 / SAMPLE_PERIOD_S))
                y[m] = np.roll(y, shift)[m]
            lab[m] = "FALLO_INYECTADO"
        meas[sid] = y
        labels[sid] = lab
    return meas, labels


def quality_series(t_h: np.ndarray, seed: int, incident_t: float | None = None) -> pd.DataFrame:
    """Telemetría de calidad del agua SINTÉTICA (proceso AR(1)), solo para probar el módulo de alarmas.
    No predice microbiología ni sustituye los controles de rutina del RD 742/2013 (anexo III)."""
    rng = np.random.default_rng(seed)
    n = len(t_h)

    def ar1(mu, sd, phi=0.97):
        z = np.zeros(n)
        for i in range(1, n):
            z[i] = phi * z[i - 1] + rng.normal(0, sd)
        return mu + z

    cl = ar1(1.2, 0.02)
    ph = ar1(7.5, 0.005)
    tur = np.abs(ar1(0.6, 0.02))
    if incident_t is not None:  # fallo inyectado: caída de cloro libre (bomba dosificadora parada)
        m = t_h >= incident_t
        cl[m] = cl[m] * np.exp(-(t_h[m] - incident_t) / 1.0)
    return pd.DataFrame({"t_h": t_h, "AQ-CL_mgL": cl, "AQ-PH": ph, "AQ-TUR_UNF": tur,
                         "clase_dato": "SINTETICO_SIMULADO" if incident_t is None else "FALLO_INYECTADO"})


# Umbrales VERIFICADOS en el texto consolidado del RD 742/2013, anexo I (BOE, consulta 26/11/2026).
QUALITY_RULES = [
    {"param": "AQ-PH", "valor_parametrico": (7.2, 8.0), "cierre": ("<", 6.0, ">", 9.0), "fuente": "RD 742/2013, anexo I (pH)"},
    # «ausencia» de cloro libre: la interpretamos como lectura < 0,1 mg/L (límite de detección SUPUESTO del método)
    {"param": "AQ-CL_mgL", "valor_parametrico": (0.5, 2.0), "cierre": ("<", 0.1, ">", 5.0),
     "fuente": "RD 742/2013, anexo I (cloro libre residual: «en caso de ausencia o superación de 5 mg/L se cerrará el vaso»)"},
    {"param": "AQ-TUR_UNF", "valor_parametrico": (0.0, 5.0), "cierre": (None, None, ">", 20.0), "fuente": "RD 742/2013, anexo I (turbidez)"},
]


def quality_alarms(q: pd.DataFrame) -> list[dict]:
    """Alarmas de calidad: fuera de valor paramétrico -> investigar (art. 12.1); condición de cierre -> el
    vaso debe cerrarse hasta normalizar (art. 12.3.b). El sistema avisa; la decisión es del titular."""
    out = []
    for rule in QUALITY_RULES:
        x = q[rule["param"]].to_numpy()
        lo, hi = rule["valor_parametrico"]
        bad = (x < lo) | (x > hi)
        _, c_lo, _, c_hi = rule["cierre"]
        close = np.zeros_like(bad)
        if c_lo is not None:
            close |= x < c_lo
        if c_hi is not None:
            close |= x > c_hi
        if bad.any():
            out.append({"param": rule["param"], "tipo": "FUERA_VALOR_PARAMETRICO", "primera_hora": float(q.t_h[np.argmax(bad)]),
                        "accion": "Investigar causa y medidas correctoras (RD 742/2013 art. 12.1). Revisión por personal competente.",
                        "fuente": rule["fuente"]})
        if close.any():
            out.append({"param": rule["param"], "tipo": "CONDICION_DE_CIERRE", "primera_hora": float(q.t_h[np.argmax(close)]),
                        "accion": "El vaso debe cerrarse al baño hasta normalizar (RD 742/2013 art. 12.3.b y anexo I).",
                        "fuente": rule["fuente"]})
    return out
