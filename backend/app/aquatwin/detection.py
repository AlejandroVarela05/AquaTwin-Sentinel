"""Detección de anomalías y diagnóstico: M0 (umbrales), M1 (residuos físicos con EPANET), M2 (ML).

Dataset: episodios de una jornada (10:30-19:30, una muestra por minuto) generados con EPANET + sensores
virtuales. Cada episodio tiene una semilla propia y la división entrenamiento/prueba es POR EPISODIO
(nunca por filas de una misma secuencia), para evitar fuga de información.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest, RandomForestClassifier

from .network import SLIDE_IDS
from .sensors import CONFIG_COMPLETA, CONFIG_MINIMA, SENSORS, SensorFault, generate
from .twin_state import params, steady_state

CLASSES = ["normal", "degradacion_bomba", "fuga_ramal_A", "prefiltro_colmatado", "sesgo_sensor", "sensor_congelado"]
T_OPEN, T_CLOSE = 10.5, 19.5
SENSOR_STATE_VARS = {sid: spec["var"] for sid, spec in SENSORS.items()}


# ------------------------------------------------------------------------------- episodios
@dataclass
class Episode:
    eid: str
    seed: int
    cls: str
    slides: tuple
    onset_h: float
    severity: float
    sensor: str | None = None
    noise_scale: float = 1.0


def sample_episode(eid: str, seed: int, hard: bool = False, noise_scale: float = 1.0) -> Episode:
    rng = np.random.default_rng(seed)
    cls = rng.choice(CLASSES, p=[0.30, 0.16, 0.16, 0.12, 0.14, 0.12])
    # 20 % de jornadas con un tobogán cerrado. Solo A+C o B+C: con P1 y A+B, TBG-A supera su Q_max (ver S07)
    two = [("TBG-A", "TBG-C"), ("TBG-B", "TBG-C")]
    slides = tuple(SLIDE_IDS) if rng.random() < 0.8 else two[int(rng.integers(0, 2))]
    onset = float(rng.uniform(11.0, 17.0))
    sensor = None
    if cls == "degradacion_bomba":
        sev = float(rng.uniform(0.80, 0.86) if hard else rng.uniform(0.86, 0.97))  # factor de altura final
    elif cls == "fuga_ramal_A":
        sev = float(rng.uniform(1.0, 2.5) if hard else rng.uniform(3.0, 25.0))  # cm2
        if "TBG-A" not in slides:
            slides = ("TBG-A", "TBG-C")
    elif cls == "prefiltro_colmatado":
        sev = float(rng.uniform(40, 80) if hard else rng.uniform(8, 40))  # factor sobre K limpio
    elif cls == "sesgo_sensor":
        sensor = str(rng.choice(["FT-TOT", "FT-A", "FT-B", "FT-C", "PT-HDR"]))
        sev = float(rng.choice([-1, 1]) * (rng.uniform(0.02, 0.04) if hard else rng.uniform(0.04, 0.15)))
    elif cls == "sensor_congelado":
        sensor = str(rng.choice(["FT-A", "FT-B", "FT-C", "PT-HDR"]))
        sev = 1.0
    else:
        sev, onset = 0.0, 99.0
    return Episode(eid, seed, str(cls), slides, onset, sev, sensor, noise_scale)


def episode_truth(ep: Episode) -> pd.DataFrame:
    """Serie «verdadera» (EPANET) por minuto. La degradación crece linealmente desde el inicio hasta el
    final de la jornada; los demás fallos de proceso son escalones."""
    t = np.arange(T_OPEN, T_CLOSE, 1 / 60)
    base = steady_state(("P1",), ep.slides)
    rows = []
    if ep.cls == "degradacion_bomba":
        levels = np.linspace(1.0, ep.severity, 6)
        states = [steady_state(("P1",), ep.slides, hf=h, ef=1 - (1 - h) * 0.6) for h in levels]
        frac = np.clip((t - ep.onset_h) / max(T_CLOSE - ep.onset_h, 1e-6), 0, 1) * (len(levels) - 1)
        for f in frac:
            i = int(min(np.floor(f), len(levels) - 2))
            w = f - i
            rows.append({k: (1 - w) * states[i][k] + w * states[i + 1][k] for k in base})
    else:
        post = base
        if ep.cls == "fuga_ramal_A":
            post = steady_state(("P1",), ep.slides, leak=ep.severity)
        elif ep.cls == "prefiltro_colmatado":
            post = steady_state(("P1",), ep.slides, pf=ep.severity)
        for tt in t:
            rows.append(post if tt >= ep.onset_h else base)
    df = pd.DataFrame(rows)
    df.insert(0, "t_h", t)
    df["label"] = np.where((t >= ep.onset_h) & (ep.cls != "normal"), ep.cls, "normal")
    return df


def episode_measurements(ep: Episode, sensors=CONFIG_COMPLETA) -> tuple[pd.DataFrame, pd.DataFrame]:
    truth = episode_truth(ep)
    faults = []
    if ep.cls == "sesgo_sensor":
        faults.append(SensorFault(ep.sensor, "bias", ep.onset_h, ep.severity))
    elif ep.cls == "sensor_congelado":
        faults.append(SensorFault(ep.sensor, "frozen", ep.onset_h))
    meas, _ = generate(truth, ep.seed, [s for s in sensors], faults, ep.noise_scale)
    # si el sensor con fallo no está en la configuración, el fallo es invisible (y lo contamos así)
    return meas, truth


# ------------------------------------------------------------------------------- M0: umbrales
class M0Thresholds:
    """Reglas de SCADA: ventana de caudal de cada tobogán abierto + desviación de caudal total (>10 %)
    y de presión de colector (>1,5 m) respecto a la puesta en marcha de esa configuración. Persistencia
    de 3 muestras. Tolerancias: hipótesis del equipo (clase C)."""
    name = "M0_umbrales"

    def __init__(self, tol_q=0.10, tol_p=1.5, persist=3):
        self.tol_q, self.tol_p, self.persist = tol_q, tol_p, persist

    def fit(self, *_):
        return self

    def alarms(self, meas: pd.DataFrame, slides, sensors) -> np.ndarray:
        p = params()
        nom = steady_state(("P1",), slides)
        cond = np.zeros(len(meas), bool)
        for s in slides:
            sid = "FT-" + s[-1]
            if sid in sensors:
                y = meas[sid].to_numpy()
                cond |= (y < p.v(f"toboganes.{s}.Q_min")) | (y > p.v(f"toboganes.{s}.Q_max"))
        if "FT-TOT" in sensors:
            cond |= np.abs(meas["FT-TOT"].to_numpy() / nom["Q_TOT"] - 1) > self.tol_q
        if "PT-HDR" in sensors:
            cond |= np.abs(meas["PT-HDR"].to_numpy() - nom["P_HDR_m"]) > self.tol_p
        cond = np.nan_to_num(cond, nan=0).astype(bool)
        return persist(cond, self.persist)


def single_sensor(v: np.ndarray) -> bool:
    a = np.sort(np.abs(v))[::-1]
    return bool(a[0] > 2.0 and a[0] > 3.0 * a[1])


def persist(cond: np.ndarray, n: int) -> np.ndarray:
    out = np.zeros_like(cond)
    run_ = 0
    for i, c in enumerate(cond):
        run_ = run_ + 1 if c else 0
        out[i] = run_ >= n
    return out


# ------------------------------------------------------------------------------- M1: residuos físicos
class M1Residuals:
    """Residuo normalizado r_i = (y_i - ŷ_i)/σ_i con ŷ de EPANET para el estado conocido (bombas y
    válvulas). EWMA (λ = 0,1) por sensor; alarma si max|EWMA| supera h, calibrado con episodios
    normales de ENTRENAMIENTO. Además, prueba de sensor congelado (varianza del residuo ~ 0)."""
    name = "M1_residuos_fisicos"

    def __init__(self, lam=0.1, far_quantile=0.999):
        self.lam, self.q = lam, far_quantile
        self.sigma: dict = {}
        self.h = None
        self.signatures: dict = {}
        self.predictor = None  # función slides -> dict de valores esperados (modelo calibrado, si existe)

    def residuals(self, meas, slides, sensors) -> pd.DataFrame:
        nom = self.predictor(slides) if self.predictor else steady_state(("P1",), slides)
        res = pd.DataFrame({"t_h": meas.t_h})
        for sid in sensors:
            pred = nom[SENSOR_STATE_VARS[sid]]
            res[sid] = (meas[sid] - pred) / self.sigma.get(sid, 1.0)
        return res

    def ewma(self, r: np.ndarray) -> np.ndarray:
        z = np.zeros_like(r)
        acc = 0.0
        for i, v in enumerate(r):
            v = 0.0 if np.isnan(v) else v
            acc = self.lam * v + (1 - self.lam) * acc
            z[i] = acc
        return z

    def stat(self, meas, slides, sensors) -> np.ndarray:
        res = self.residuals(meas, slides, sensors)
        st = np.zeros(len(meas))
        for sid in sensors:
            st = np.maximum(st, np.abs(self.ewma(res[sid].to_numpy())))
        return st

    def fit(self, normal_eps: list, sensors):
        allr = {sid: [] for sid in sensors}
        for ep, meas in normal_eps:
            nom = steady_state(("P1",), ep.slides)
            for sid in sensors:
                allr[sid].append((meas[sid] - nom[SENSOR_STATE_VARS[sid]]).to_numpy())
        self.sigma = {sid: float(np.nanstd(np.concatenate(v))) or 1.0 for sid, v in allr.items()}
        stats = [self.stat(meas, ep.slides, sensors).max() for ep, meas in normal_eps]
        self.h = float(np.quantile(stats, self.q)) * 1.05
        # firmas de fallo de proceso simuladas con EPANET (vector de residuo normalizado esperado)
        nom = steady_state(("P1",), SLIDE_IDS)
        for cls, st in (("degradacion_bomba", steady_state(("P1",), SLIDE_IDS, hf=0.92, ef=0.952)),
                        ("fuga_ramal_A", steady_state(("P1",), SLIDE_IDS, leak=10.0)),
                        ("prefiltro_colmatado", steady_state(("P1",), SLIDE_IDS, pf=25.0))):
            v = np.array([(st[SENSOR_STATE_VARS[s]] - nom[SENSOR_STATE_VARS[s]]) / self.sigma[s] for s in sensors])
            self.signatures[cls] = v / (np.linalg.norm(v) + 1e-12)
        return self

    def alarms(self, meas, slides, sensors) -> np.ndarray:
        a = self.stat(meas, slides, sensors) > self.h
        return a | self.frozen(meas, sensors)

    @staticmethod
    def frozen_sensor_mask(y: np.ndarray, win: int = 15) -> np.ndarray:
        """True cuando la lectura lleva ``win`` muestras exactamente iguales: con ruido de medida real
        eso no ocurre, así que delata un sensor congelado (comparamos diferencias, no la desviación
        móvil de pandas, que deja residuos numéricos ~1e-8)."""
        same = np.r_[False, np.diff(y) == 0]
        return persist(same, win - 1)

    def frozen(self, meas, sensors, win=15) -> np.ndarray:
        out = np.zeros(len(meas), bool)
        for sid in sensors:
            out |= self.frozen_sensor_mask(meas[sid].to_numpy(), win)
        return out

    def diagnose(self, meas, slides, sensors, i_alarm: int, win: int = 10) -> tuple[str, str | None]:
        if self.frozen(meas.iloc[: i_alarm + 1], sensors)[-1]:
            sid = next(s for s in sensors if self.frozen_sensor_mask(meas[s].to_numpy()[: i_alarm + 1])[-1])
            return "sensor_congelado", sid
        res = self.residuals(meas.iloc[i_alarm: i_alarm + win], slides, sensors)
        v = np.array([np.nanmean(res[s]) for s in sensors])
        v = np.nan_to_num(v)
        norm = np.linalg.norm(v) + 1e-12
        u = v / norm
        sims = {c: float(u @ sig) for c, sig in self.signatures.items()}
        # un solo sensor se desvía y los demás siguen al modelo -> fallo de ese sensor, no del proceso.
        # Criterio: residuo medio del primero > 3 veces el del segundo (en sigmas) y > 2 sigma.
        best = max(sims, key=sims.get)
        if single_sensor(v) and sims[best] < 0.9:
            return "sesgo_sensor", sensors[int(np.argmax(np.abs(v)))]
        if sims[best] < 0.7:  # ninguna firma se parece: preferimos decir «no sabemos todavía»
            return "indeterminado", None
        return best, None


def diagnose_change(m1: "M1Residuals", before: pd.DataFrame, after: pd.DataFrame, slides, sensors) -> tuple[str, str | None, float]:
    """Diagnóstico DIFERENCIAL: clasifica el cambio de residuo entre dos ventanas. Sirve para fallos
    encadenados: el residuo acumulado mezcla causas, pero su incremento apunta a la causa nueva."""
    rb, ra = m1.residuals(before, slides, sensors), m1.residuals(after, slides, sensors)
    dv = np.nan_to_num(np.array([np.nanmean(ra[s]) - np.nanmean(rb[s]) for s in sensors]))
    norm = np.linalg.norm(dv) + 1e-12
    u = dv / norm
    sims = {c: float(u @ sig) for c, sig in m1.signatures.items()}
    best = max(sims, key=sims.get)
    if single_sensor(dv) and sims[best] < 0.9:
        return "sesgo_sensor", sensors[int(np.argmax(np.abs(dv)))], round(norm, 2)
    return best, None, round(norm, 2)


# ------------------------------------------------------------------------------- M2: aprendizaje automático
def window_features(meas: pd.DataFrame, sensors, win=10) -> pd.DataFrame:
    f = pd.DataFrame(index=meas.index)
    for sid in sensors:
        s = meas[sid].ffill()
        f[f"{sid}_m"] = s.rolling(win, min_periods=1).mean()
        f[f"{sid}_sd"] = s.rolling(win, min_periods=2).std().fillna(0)
    flows = [s for s in ("FT-A", "FT-B", "FT-C") if s in sensors]
    if "FT-TOT" in sensors and flows:
        f["balance_masa"] = f["FT-TOT_m"] - sum(f[f"{s}_m"] for s in flows)
    return f.fillna(0)


class M2Forest:
    """Bosque aleatorio supervisado (diagnóstico multiclase) sobre ventanas de 10 min.
    Lo elegimos frente a redes neuronales porque es interpretable (importancias) y suficiente para
    ~100 episodios. Aprende de las lecturas BRUTAS: no recibe la predicción de EPANET."""
    name = "M2_random_forest"

    def __init__(self, seed=0):
        self.clf = RandomForestClassifier(n_estimators=150, max_depth=12, random_state=seed, n_jobs=-1,
                                          class_weight="balanced")
        self.iso = IsolationForest(n_estimators=150, random_state=seed, contamination=0.005)

    def fit(self, train: list, sensors):
        X, y, Xn = [], [], []
        for ep, meas, truth in train:
            f = window_features(meas, sensors)
            X.append(f)
            y.append(truth["label"].to_numpy())
            if ep.cls == "normal":
                Xn.append(f)
        self.cols = list(X[0].columns)
        self.clf.fit(pd.concat(X)[self.cols].to_numpy(), np.concatenate(y))
        self.iso.fit(pd.concat(Xn)[self.cols].to_numpy())
        return self

    def predict(self, meas, sensors) -> np.ndarray:
        return self.clf.predict(window_features(meas, sensors)[self.cols].to_numpy())

    def alarms(self, meas, slides, sensors) -> np.ndarray:
        # Fijado a priori (sin mirar la prueba): alarma si P(no normal) > 0,8 durante 5 min seguidos.
        X = window_features(meas, sensors)[self.cols].to_numpy()
        pn = self.clf.predict_proba(X)[:, list(self.clf.classes_).index("normal")]
        return persist(pn < 0.2, 5)

    def iso_alarms(self, meas, sensors) -> np.ndarray:
        return persist(self.iso.predict(window_features(meas, sensors)[self.cols].to_numpy()) == -1, 3)

    def importances(self) -> dict:
        imp = self.clf.feature_importances_
        order = np.argsort(imp)[::-1][:10]
        return {self.cols[i]: round(float(imp[i]), 4) for i in order}
