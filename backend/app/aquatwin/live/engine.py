"""Gemelo EN VIVO: calidad del dato, modelo de comportamiento, diagnóstico y servicios.

Cadena por ciclo (cada periodo de publicación):
  tags recibidos (V/Q/K) -> calidad evaluada (rango, marca temporal, obsolescencia, congelado, activo offline)
  -> configuración operativa leída de los estados (bombas, válvulas, equilibrado)
  -> MODELO HIDRÁULICO del gemelo (EPANET 2.2, parámetros calibrados) para esa configuración
  -> residuos normalizados + EWMA -> detección -> diagnóstico por firma (modos de fallo del AMFE)
  -> estimaciones que los datos crudos no dan (fuga equivalente, altura relativa de P1, margen a la ventana)
  -> servicios: alertas por destinatario y recomendación (motor de decisión con restricciones duras)
  -> lazo de retorno: el OPERADOR confirma y el conector envía el comando al activo (con auditoría).
"""
from __future__ import annotations

import logging
import threading
import time
import uuid
from collections import deque
from datetime import datetime, timezone

import numpy as np
import yaml

from .. import MODEL_DIR
from ..decision import STOP, PlantState, recommend
from ..network import SLIDE_IDS, default_tcv_settings
from ..params import load_params
from ..sensors import QUALITY_RULES
from . import vqk
from .config import catalogo
from .hydro import Fisica, Hidraulica, Operacion
from .lake import Lago
from .maqueta import localizar

log = logging.getLogger("aquatwin.gemelo")

CAL_FILE = MODEL_DIR / "calibracion_activo.yaml"
HID_TAGS = ["FT-TOT", "FT-A", "FT-B", "FT-C", "PT-HDR", "PT-A", "PT-B", "PT-C", "JT-P1", "JT-P2"]
ESENCIALES = ["FT-A", "FT-B", "FT-C", "PT-HDR"]
SIGMA_MODELO_SIN_CALIBRAR = {"FT-TOT": 3.0, "FT-A": 1.5, "FT-B": 1.5, "FT-C": 1.5, "PT-HDR": 0.6, "PT-A": 0.6,
                             "PT-B": 0.6, "PT-C": 0.6, "JT-P1": 1.0, "JT-P2": 1.0}
DESTINATARIOS = {"operador": "Operador de sala de bombas", "mantenimiento": "Jefe de mantenimiento",
                 "calidad": "Responsable de calidad del agua"}


def _es(x: float, d: int = 1) -> str:
    """Número con coma decimal (texto para el usuario)."""
    return f"{x:.{d}f}".replace(".", ",")


def _rol(r: str) -> str:
    return DESTINATARIOS[r]


class GemeloVivo:
    def __init__(self, lago: Lago | None = None, lam: float = 0.2, h: float = 2.0, persist: int = 4):
        self.cat = catalogo()
        self.periodo = float(self.cat["periodo_publicacion_s"])
        self.lago = lago or Lago()
        self.lock = threading.RLock()
        self.p = load_params()
        self.cal = self._cargar_calibracion()
        self.hid = Hidraulica(self.p_modelo)
        self.lam, self.h, self.persist = lam, h, persist
        self.actual: dict[str, dict] = {}
        self.iguales: dict[str, int] = {}
        self.ultimo_seq: dict[str, int] = {}
        self.perdidos = 0
        self.activo = {"estado": "desconocido", "t": None, "motivo": None}
        self.ewma = {t: 0.0 for t in HID_TAGS}
        self.racha = 0
        self.residuos: dict = {}
        self.esperado: dict = {}
        self.diagnostico: dict = {"estado": "sin_datos"}
        self.estimaciones: dict = {}
        self.alertas: deque = deque(maxlen=100)
        self._alertas_activas: dict[str, dict] = {}
        self.recomendacion: dict | None = None
        self._clave_reco: str | None = None
        self._reco_en_curso = False
        self.comandos: dict[str, dict] = {}
        self.serie: deque = deque(maxlen=900)  # ~30 min para el panel
        self.conector = None
        self._parar = threading.Event()
        self._firmas_cache: dict = {}

    # ----------------------------------------------------------------- modelo del gemelo (calibrado o nominal)
    def _cargar_calibracion(self) -> dict:
        p = self.p.copy()
        if CAL_FILE.exists():
            c = yaml.safe_load(CAL_FILE.read_text(encoding="utf-8"))
            p.set("boquillas.presion_residual_diseno", c["parametros"]["p_tobera_m"])
            self.fisica = Fisica(rugosidad_mm=c["parametros"]["rugosidad_mm"], factor_altura_P1=c["parametros"]["factor_altura_P1"],
                                 factor_rend_P1=1 - 0.6 * (1 - c["parametros"]["factor_altura_P1"]), p_tobera_m=c["parametros"]["p_tobera_m"])
            self.sigma_modelo = {k: max(v, 0.05) for k, v in c["sigma_modelo"].items()}
            estado = "calibrado"
        else:
            c = {}
            self.fisica = Fisica()
            self.sigma_modelo = dict(SIGMA_MODELO_SIN_CALIBRAR)
            estado = "nominal_sin_calibrar"
        self.p_modelo = p
        return {"estado": estado, **c}

    def recargar_calibracion(self):
        with self.lock:
            self.cal = self._cargar_calibracion()
            self.hid = Hidraulica(self.p_modelo)
            self._firmas_cache.clear()
            self.ewma = {t: 0.0 for t in HID_TAGS}

    # ----------------------------------------------------------------- ingesta y calidad del dato
    def ingerir(self, topic: str, payload: bytes, t_recv: datetime, retenido: bool = False):
        if topic.endswith("/sistema/estado"):
            import json
            d = json.loads(payload)
            with self.lock:
                self.activo = {"estado": d.get("estado"), "t": t_recv.isoformat(), "motivo": d.get("motivo")}
            self._alerta("activo_offline", d.get("estado") == "offline", "operador", "CRÍTICA",
                         f"Activo DESCONECTADO ({d.get('motivo', 'sin motivo')}). Los datos dejan de ser fiables; el gemelo suspende sus recomendaciones.")
            return
        if topic.endswith("/comandos/respuesta"):
            import json
            self._respuesta(json.loads(payload))
            return
        try:
            m = vqk.validar(payload)
        except vqk.MensajeInvalido as e:
            self.lago.bruto(topic, payload, "rechazado", str(e))
            return
        tag = self.cat["por_id"].get(m["k"])
        if tag is None:
            self.lago.bruto(topic, payload, "rechazado", "tag fuera de catálogo")
            return
        t_src = vqk.parse_t(m["t"])
        skew = (t_recv - t_src).total_seconds()
        q, motivo = m["q"], ("sin_señal" if m["v"] is None else None)
        retrasado = skew > 3 * self.periodo
        if m["v"] is not None:
            lo, hi = tag["rango"]
            if not (lo <= float(m["v"]) <= hi):
                q, motivo = "BAD", "fuera_de_rango"
            elif skew < -self.cat["desfase_reloj_max_s"]:
                q, motivo = vqk.peor(q, "UNCERTAIN"), "marca_temporal_en_el_futuro"
            elif retrasado:
                motivo = "reenviado_tras_corte"
        with self.lock:
            src = m.get("src", "?")
            last = self.ultimo_seq.get(src)
            if last is not None and m["seq"] > last + 1 and not retrasado and not retenido:
                self.perdidos += m["seq"] - last - 1
            if not retenido:  # los retenidos llegan fuera de orden al suscribirse; los reenviados tras un corte SÍ cuentan
                self.ultimo_seq[src] = max(m["seq"], last or 0)  # (llegaron tarde, pero no se perdieron)
            prev = self.actual.get(m["k"])
            # un transmisor en su mínimo de escala (tobogán cerrado, bomba parada) repite 0 legítimamente: no es «congelado»
            en_minimo = m["v"] is not None and float(m["v"]) <= tag["rango"][0]
            if tag["clase"] == "medidas" and m["v"] is not None and prev and prev["v"] == m["v"] and not retrasado and not en_minimo:
                self.iguales[m["k"]] = self.iguales.get(m["k"], 0) + 1
            elif not retrasado:
                self.iguales[m["k"]] = 0
            if self.iguales.get(m["k"], 0) >= self.cat["muestras_congelado"] - 1 and q == "GOOD":
                q, motivo = "UNCERTAIN", "posible_congelado"
            self.lago.historico(m["k"], m["t"], m["v"], m["q"], q, motivo, t_recv.isoformat(), m["seq"], retrasado)
            if prev is None or t_src >= vqk.parse_t(prev["t"]):  # un dato atrasado no pisa al más reciente
                self.actual[m["k"]] = {"v": m["v"], "t": m["t"], "q_origen": m["q"], "q": q, "motivo": motivo,
                                       "t_recv": t_recv.isoformat(), "unidad": tag["unidad"]}

    def _calidad_vigente(self, now: datetime) -> dict:
        """Calidad en el instante actual: añade obsolescencia y desconexión del activo."""
        lim = self.cat["factor_obsolescencia"] * self.periodo
        out = {}
        for k, a in self.actual.items():
            a = dict(a)
            edad = (now - datetime.fromisoformat(a["t_recv"])).total_seconds()
            a["edad_s"] = round(edad, 1)
            if self.activo["estado"] == "offline":
                a["q"], a["motivo"] = "BAD", "activo_desconectado"
            elif edad > lim:
                a["q"], a["motivo"] = "BAD", "dato_obsoleto"
            out[k] = a
        return out

    # ----------------------------------------------------------------- modelo, detección y diagnóstico
    def _operacion(self, cur: dict) -> Operacion | None:
        def b(k):
            a = cur.get(k)
            return None if (a is None or a["q"] == "BAD") else bool(a["v"])
        flags = {k: b(k) for k in ("YS-P1", "YS-P2", "ZS-VA-A", "ZS-VA-B", "ZS-VA-C", "ZS-VS-A", "ZS-VS-B", "ZS-VS-C")}
        if any(v is None for v in flags.values()):
            return None
        tcv = default_tcv_settings()
        for x in "ABC":
            a = cur.get(f"ZT-VE-{x}")
            if a and a["q"] != "BAD" and a["v"] is not None:
                tcv[f"VE-{x}"] = float(a["v"])
        return Operacion(bombas=tuple(p for p in ("P1", "P2") if flags[f"YS-{p}"]),
                         toboganes=tuple(s for s in SLIDE_IDS if flags[f"ZS-VA-{s[-1]}"]),
                         ramales_aislados=tuple(x for x in "ABC" if not flags[f"ZS-VS-{x}"]), tcv_K=tcv)

    def _sigma(self, tag: str, x: float) -> float:
        t = self.cat["por_id"][tag]
        s_sensor = t.get("sigma_rel", 0) * abs(x) + t.get("sigma_abs", 0)
        return float(np.hypot(s_sensor, self.sigma_modelo.get(tag, 0.5)))

    def _firmas(self, op: Operacion) -> dict:
        key = op.clave()
        if key in self._firmas_cache:
            return self._firmas_cache[key]
        base = self.hid.estado(op, self.fisica)
        out = {}
        if "P1" in op.bombas:
            f = Fisica(**{**self.fisica.__dict__, "factor_altura_P1": self.fisica.factor_altura_P1 * 0.92,
                          "factor_rend_P1": 1 - 0.6 * (1 - self.fisica.factor_altura_P1 * 0.92)})
            out["degradacion_bomba_P1"] = self.hid.estado(op, f)
        if "A" not in op.ramales_aislados and op.bombas:
            out["fuga_ramal_A"] = self.hid.estado(op, Fisica(**{**self.fisica.__dict__, "fuga_cm2": 10.0}))
        if op.bombas:
            out["prefiltro_colmatado"] = self.hid.estado(op, Fisica(**{**self.fisica.__dict__, "factor_prefiltro": 25.0}))
        sig = {}
        for c, st in out.items():
            v = np.array([(st[self.cat["por_id"][t]["variable_modelo"]] - base[self.cat["por_id"][t]["variable_modelo"]]) / self._sigma(t, base[self.cat["por_id"][t]["variable_modelo"]]) for t in HID_TAGS])
            if np.linalg.norm(v) > 1e-9:
                sig[c] = v / np.linalg.norm(v)
        self._firmas_cache[key] = sig
        return sig

    def _estimar_fuga(self, op: Operacion, cur: dict) -> dict:
        """Área de fuga equivalente que mejor explica las medidas (búsqueda 1D con EPANET)."""
        best = None
        for a in (0, 2, 5, 10, 15, 20, 25, 30, 40):
            st = self.hid.estado(op, Fisica(**{**self.fisica.__dict__, "fuga_cm2": float(a)}))
            e = sum(((cur[t]["v"] - st[self.cat["por_id"][t]["variable_modelo"]]) / self._sigma(t, st[self.cat["por_id"][t]["variable_modelo"]])) ** 2
                    for t in HID_TAGS if t in cur and cur[t]["q"] == "GOOD" and cur[t]["v"] is not None)
            if best is None or e < best[0]:
                best = (e, a, st["Q_fuga"])
        st = self.hid.estado(op, Fisica(**{**self.fisica.__dict__, "fuga_cm2": float(best[1])}))
        return {"area_equivalente_cm2": best[1], "caudal_fuga_estimado_Ls": round(best[2], 1),
                "punto_P1_con_fuga": {"Q_Ls": round(st["Q_P1"], 1), "H_m": round(st["H_P1_m"], 2)},
                "metodo": "búsqueda 1D del área de fuga en el ramal A con EPANET (resolución de la rejilla 2-10 cm²)"}

    def _estimar_altura_P1(self, op: Operacion, cur: dict) -> dict | None:
        if "P1" not in op.bombas:
            return None
        best = None
        for f in np.arange(0.84, 1.041, 0.01):
            hf = float(self.fisica.factor_altura_P1 * f)
            st = self.hid.estado(op, Fisica(**{**self.fisica.__dict__, "factor_altura_P1": hf, "factor_rend_P1": 1 - 0.6 * (1 - hf)}))
            e = sum(((cur[t]["v"] - st[self.cat["por_id"][t]["variable_modelo"]]) / self._sigma(t, st[self.cat["por_id"][t]["variable_modelo"]])) ** 2
                    for t in ("FT-TOT", "PT-HDR", "JT-P1") if t in cur and cur[t]["q"] == "GOOD")
            if best is None or e < best[0]:
                best = (e, f)
        return {"altura_relativa_P1": round(best[1], 2), "nota": "1,00 = curva calibrada en la puesta en marcha"}

    def ciclo(self):
        now = datetime.now(timezone.utc)
        with self.lock:
            cur = self._calidad_vigente(now)
            if self.activo["estado"] == "offline" or not cur:
                self.diagnostico = {"estado": "sin_datos_fiables", "texto": "Activo desconectado o sin datos: no hay diagnóstico."}
                self._recomendacion_suspendida("Sin datos fiables del activo")
                return
            op = self._operacion(cur)
            if op is None:
                self.diagnostico = {"estado": "configuracion_desconocida", "texto": "Faltan estados de bombas o válvulas: el modelo no sabe qué configuración simular."}
                return
            esperado = self.hid.estado(op, self.fisica)
            res, usados = {}, []
            for t in HID_TAGS:
                a = cur.get(t)
                xv = esperado[self.cat["por_id"][t]["variable_modelo"]]
                if a is None or a["q"] != "GOOD" or a["v"] is None:
                    self.ewma[t] = 0.0
                    continue
                r = (float(a["v"]) - xv) / self._sigma(t, xv)
                self.ewma[t] = self.lam * r + (1 - self.lam) * self.ewma[t]
                res[t] = round(r, 2)
                usados.append(t)
            self.esperado = {t: round(esperado[self.cat["por_id"][t]["variable_modelo"]], 3) for t in HID_TAGS}
            self.residuos = {t: {"r": res.get(t), "ewma": round(self.ewma[t], 2)} for t in HID_TAGS}
            stat = max((abs(self.ewma[t]) for t in usados), default=0.0)
            self.racha = self.racha + 1 if stat > self.h else 0
            alarma = self.racha >= self.persist
            disparos = [p for p in ("P1", "P2") if cur.get(f"XA-{p}", {}).get("v") == 1]
            malos = {t: cur[t]["motivo"] for t in HID_TAGS + ["AT-CL", "AT-PH", "AT-TUR"] if t in cur and cur[t]["q"] != "GOOD"}
            # ---- diagnóstico (prioridad: alarmas del activo > calidad del dato > residuos del modelo)
            diag = {"estado": "normal", "estadistico": round(stat, 2), "umbral": self.h, "configuracion": op.__dict__,
                    "texto": "Las medidas coinciden con lo que el modelo espera para esta configuración."}
            if disparos:
                diag.update(estado="disparo_bomba", elemento=disparos[0],
                            texto=f"Protección de {disparos[0]} disparada (alarma del propio activo).")
            elif malos:
                t0 = next(iter(malos))
                diag.update(estado="dato_no_fiable", elemento=t0, texto=f"Señal {t0} no fiable ({malos[t0]}): el gemelo la excluye del diagnóstico.")
            elif alarma:
                v = np.array([self.ewma[t] if t in usados else 0.0 for t in HID_TAGS])
                u = v / (np.linalg.norm(v) + 1e-12)
                sims = {c: float(u @ s) for c, s in self._firmas(op).items()}
                best = max(sims, key=sims.get) if sims else None
                ordenado = np.sort(np.abs(v))[::-1]
                un_sensor = ordenado[0] > 3 * ordenado[1] and ordenado[0] > self.h
                if un_sensor and (best is None or sims[best] < 0.9):
                    t0 = HID_TAGS[int(np.argmax(np.abs(v)))]
                    diag.update(estado="sesgo_sensor", elemento=t0, similitudes=sims,
                                texto=f"Solo {t0} se separa del modelo y las demás medidas lo siguen: probable fallo del instrumento {t0}.")
                elif best is None or sims[best] < 0.7:
                    diag.update(estado="indeterminado", similitudes=sims, texto="Las medidas se separan del modelo pero no se parecen a ningún modo de fallo conocido.")
                else:
                    diag.update(estado=best, elemento={"degradacion_bomba_P1": "P1", "fuga_ramal_A": "RAMAL-A", "prefiltro_colmatado": "PF-01"}[best],
                                similitudes=sims, texto={"degradacion_bomba_P1": "Firma compatible con pérdida de altura de P1 (desgaste).",
                                                         "fuga_ramal_A": "Firma compatible con una fuga en el ramal A.",
                                                         "prefiltro_colmatado": "Firma compatible con prefiltro colmatado."}[best])
            loc = localizar(diag.get("elemento"))  # la maqueta ubica el elemento señalado en la jerarquía
            if loc:
                diag["maqueta"] = loc
            # ---- estimaciones que los datos crudos no dan
            est = {"punto_P1": {"Q_Ls": round(esperado["Q_P1"], 1), "H_m": round(esperado["H_P1_m"], 2)} if "P1" in op.bombas else None,
                   "margen_ventana_Ls": self._margen_ventana(cur)}
            if diag["estado"] == "fuga_ramal_A":
                est["fuga"] = self._estimar_fuga(op, cur)
                if est["punto_P1"]:  # el punto de trabajo real es el del modelo CON la fuga estimada
                    est["punto_P1"] = {**est["fuga"]["punto_P1_con_fuga"], "con_fuga_estimada": True}
            if diag["estado"] == "degradacion_bomba_P1":
                est["P1"] = self._estimar_altura_P1(op, cur)
            self.diagnostico, self.estimaciones = diag, est
            self.serie.append({"t": now.isoformat(timespec="seconds"), "stat": round(stat, 2),
                               **{t: cur[t]["v"] for t in ("FT-A", "FT-B", "FT-C", "FT-TOT", "PT-HDR", "JT-P1", "AT-CL") if t in cur},
                               **{f"esp_{t}": self.esperado[t] for t in ("FT-A", "FT-B", "FT-C")}})
        self._servicios(cur, op, diag, disparos)

    def _margen_ventana(self, cur: dict) -> dict:
        out = {}
        for s in SLIDE_IDS:
            a = cur.get(f"FT-{s[-1]}")
            if not a or a["v"] is None:
                continue
            lo, hi = self.p.v(f"toboganes.{s}.Q_min"), self.p.v(f"toboganes.{s}.Q_max")
            out[s] = {"Q_Ls": round(float(a["v"]), 2), "min": lo, "max": hi, "margen": round(min(a["v"] - lo, hi - a["v"]), 2),
                      "fiable": a["q"] == "GOOD"}
        return out

    # ----------------------------------------------------------------- servicios: alertas y recomendación
    def _alerta(self, clave: str, activa: bool, destinatario: str, severidad: str, texto: str):
        with self.lock:
            if activa and clave not in self._alertas_activas:
                a = {"id": clave, "t": vqk.ahora_iso(), "destinatario": _rol(destinatario), "severidad": severidad, "texto": texto, "activa": True}
                self._alertas_activas[clave] = a
                self.alertas.appendleft(a)
            elif not activa and clave in self._alertas_activas:
                a = self._alertas_activas.pop(clave)
                a["activa"] = False
                self.alertas.appendleft({**a, "t": vqk.ahora_iso(), "texto": "RESUELTA · " + a["texto"], "activa": False})

    def _servicios(self, cur: dict, op: Operacion, diag: dict, disparos: list):
        for p in ("P1", "P2"):
            self._alerta(f"disparo_{p}", p in disparos, "operador", "CRÍTICA",
                         f"Disparo de la protección de {p}. Consulte la recomendación del gemelo.")
        self._alerta("fuga", diag["estado"] == "fuga_ramal_A", "operador", "ALTA",
                     "Probable fuga en el ramal A (diagnóstico por residuos del modelo).")
        self._alerta("degradacion_P1", diag["estado"] == "degradacion_bomba_P1", "mantenimiento", "MEDIA",
                     "P1 da menos altura de la esperada: planificar revisión (rodete/desgaste).")
        self._alerta("prefiltro", diag["estado"] == "prefiltro_colmatado", "mantenimiento", "MEDIA", "Probable prefiltro colmatado: limpieza.")
        for t in HID_TAGS:
            self._alerta(f"sensor_{t}", (diag.get("elemento") == t and diag["estado"] in ("sesgo_sensor", "dato_no_fiable")) or
                         (t in cur and cur[t]["q"] != "GOOD"), "mantenimiento", "MEDIA",
                         f"Instrumento {t} no fiable ({cur.get(t, {}).get('motivo') or 'se separa del modelo'}): revisar/calibrar.")
        for s, m in self._margen_ventana(cur).items():
            fuera = m["fiable"] and op.bombas and s in op.toboganes and m["margen"] < 0
            self._alerta(f"ventana_{s}", bool(fuera), "operador", "ALTA",
                         f"{s} fuera de su ventana de caudal del fabricante ({m['Q_Ls']} L/s; {m['min']}-{m['max']} L/s): no debe operar así.")
        for rule in QUALITY_RULES:
            tag = {"AQ-PH": "AT-PH", "AQ-CL_mgL": "AT-CL", "AQ-TUR_UNF": "AT-TUR"}[rule["param"]]
            a = cur.get(tag)
            if not a or a["v"] is None or a["q"] != "GOOD":
                continue
            lo, hi = rule["valor_parametrico"]
            _, c_lo, _, c_hi = rule["cierre"]
            x = float(a["v"])
            cierre = (c_lo is not None and x < c_lo) or (c_hi is not None and x > c_hi)
            self._alerta(f"calidad_{tag}", not (lo <= x <= hi) and not cierre, "calidad", "ALTA",
                         f"{tag} = {x:.2f} fuera del valor paramétrico ({lo}-{hi}). Investigar y corregir ({rule['fuente']}).")
            self._alerta(f"cierre_{tag}", cierre, "calidad", "CRÍTICA",
                         f"{tag} = {x:.2f}: condición de cierre del vaso al baño según {rule['fuente']}. La decisión es del titular.")
        # recomendación del motor de decisión cuando cambia la situación
        evento = None
        if disparos:
            evento = f"disparo:{','.join(disparos)}"
        elif diag["estado"] == "fuga_ramal_A":
            evento = "fuga_A"
        clave = f"{evento}|{op.clave()}" if evento else None
        if evento is None:
            with self.lock:
                if self.recomendacion and self.recomendacion.get("estado") != "aplicada":
                    self.recomendacion = None
                self._clave_reco = None
            return
        if clave != self._clave_reco and not self._reco_en_curso:
            self._clave_reco = clave
            self._reco_en_curso = True
            threading.Thread(target=self._calcular_recomendacion, args=(evento, op, disparos, cur), daemon=True).start()

    def _recomendacion_suspendida(self, motivo: str):
        if self.recomendacion and self.recomendacion.get("estado") == "propuesta":
            self.recomendacion = {**self.recomendacion, "estado": "suspendida", "motivo_suspension": motivo}

    def _calcular_recomendacion(self, evento: str, op: Operacion, disparos: list, cur: dict):
        try:
            disponibles = tuple(p for p in ("P1", "P2") if p not in disparos)
            aisl = tuple(sorted(set(op.ramales_aislados) | ({"A"} if evento == "fuga_A" else set())))
            sensores_ok = all(cur.get(t, {}).get("q") == "GOOD" for t in ESENCIALES if f"TBG-{t[-1]}" in op.toboganes or t == "PT-HDR")
            st = PlantState(pumps_available=disponibles, isolated_branches=aisl, roughness_mm=self.fisica.rugosidad_mm,
                            pump_head_factor={"P1": self.fisica.factor_altura_P1, "P2": 1.0}, sensors_ok=sensores_ok)
            t0 = time.time()
            rec = recommend(self.p_modelo, st) if disponibles else {"decision": STOP, "motivo": "No queda ninguna bomba disponible", "n_opciones_evaluadas": 0}
            out = {"id": uuid.uuid4().hex[:8], "t": vqk.ahora_iso(), "evento": evento, "estado": "propuesta",
                   "destinatario": _rol("operador"), "decision": rec["decision"], "n_opciones": rec.get("n_opciones_evaluadas"),
                   "segundos_calculo": round(time.time() - t0, 1), "aviso": rec.get("aviso"), "motivo": rec.get("motivo")}
            if rec["decision"] != STOP:
                o = rec["opcion"]
                out["opcion"] = {k: o[k] for k in ("bombas", "toboganes_abiertos", "reequilibrado", "caudales_Ls", "P_elec_kW", "margen_min_Ls")}
                out["comando"] = {"accion": "aplicar_configuracion", "bombas": o["bombas"], "toboganes": o["toboganes_abiertos"],
                                  "aislar_ramales": list(aisl), "tcv_K": o["tcv_K"]}
                ya_aplicada = (sorted(o["bombas"]) == sorted(op.bombas) and sorted(o["toboganes_abiertos"]) == sorted(op.toboganes)
                               and sorted(aisl) == sorted(op.ramales_aislados))
                if ya_aplicada:  # la configuración actual ya es la recomendada: no volvemos a proponerla
                    out["estado"] = "vigente"
                out["resumen"] = (f"Arrancar {' + '.join(o['bombas'])}, abrir {', '.join(o['toboganes_abiertos'])}"
                                  f"{' y aislar el ramal ' + ', '.join(aisl) if aisl else ''}"
                                  f"{' con válvulas reequilibradas' if o['reequilibrado'] else ''} ({_es(o['P_elec_kW'])} kW). "
                                  f"Todos los toboganes abiertos quedan dentro de su ventana (margen mínimo {_es(min(o['margen_min_Ls'].values()))} L/s).")
            else:
                out["resumen"] = f"{STOP}: {rec.get('motivo')}"
            with self.lock:
                if out["estado"] == "vigente" and self.recomendacion and self.recomendacion.get("estado") == "aplicada":
                    self.recomendacion = {**self.recomendacion, "nota": "La configuración actual es la recomendada para la situación vigente."}
                    return
                self.recomendacion = out
                self.lago.auditoria({"t": out["t"], "tipo": "recomendacion", **{k: out.get(k) for k in ("id", "evento", "decision", "resumen")}})
        except Exception as e:  # el servicio de recomendación nunca tumba el gemelo
            log.exception("fallo calculando la recomendación: %s", e)
        finally:
            self._reco_en_curso = False

    # ----------------------------------------------------------------- lazo de retorno
    def enviar_comando(self, cmd: dict, usuario: str) -> dict:
        if self.conector is None or not self.conector.conectado:
            return {"ok": False, "motivo": "El conector no está conectado con el bróker"}
        if self.activo["estado"] != "online":
            return {"ok": False, "motivo": "El activo no está en línea: no se envían comandos a ciegas"}
        cmd = {**cmd, "id": uuid.uuid4().hex[:10], "usuario": usuario, "t": vqk.ahora_iso(), "origen": "gemelo-aquatwin"}
        ok = self.conector.publicar_comando(cmd)
        with self.lock:
            self.comandos[cmd["id"]] = {"comando": cmd, "estado": "enviado" if ok else "error_envio", "respuesta": None}
            self.lago.auditoria({"t": cmd["t"], "tipo": "comando", "usuario": usuario, "comando": cmd, "publicado": ok})
        return {"ok": ok, "id": cmd["id"]}

    def aplicar_recomendacion(self, rid: str, usuario: str) -> dict:
        r = self.recomendacion
        if not r or r["id"] != rid:
            return {"ok": False, "motivo": "La recomendación ya no está vigente"}
        if r["estado"] != "propuesta" or "comando" not in r:
            return {"ok": False, "motivo": f"Recomendación en estado {r['estado']}: no hay comando que aplicar"}
        res = self.enviar_comando(r["comando"], usuario)
        if res["ok"]:
            r["estado"], r["comando_id"] = "enviada", res["id"]
        return res

    def _respuesta(self, ack: dict):
        with self.lock:
            c = self.comandos.get(ack.get("id"))
            if c:
                c["estado"], c["respuesta"] = ack.get("resultado"), ack
            if self.recomendacion and self.recomendacion.get("comando_id") == ack.get("id"):
                self.recomendacion["estado"] = "aplicada" if ack.get("resultado") == "EJECUTADO" else "rechazada_por_el_activo"
                self.recomendacion["respuesta_activo"] = ack.get("motivo")
            self.lago.auditoria({"t": vqk.ahora_iso(), "tipo": "respuesta_activo", **ack})

    # ----------------------------------------------------------------- bucle y foto para la API
    def bucle(self):
        while not self._parar.is_set():
            t0 = time.monotonic()
            try:
                self.ciclo()
            except Exception as e:
                log.exception("error en el ciclo del gemelo: %s", e)
            self._parar.wait(max(0.2, self.periodo - (time.monotonic() - t0)))

    def arrancar(self, conector=None):
        self.conector = conector
        if conector:
            conector.arrancar()
        threading.Thread(target=self.bucle, daemon=True, name="gemelo").start()

    def detener(self):
        self._parar.set()
        if self.conector:
            self.conector.detener()

    def foto(self) -> dict:
        now = datetime.now(timezone.utc)
        with self.lock:
            cur = self._calidad_vigente(now)
            return {"t": now.isoformat(timespec="seconds"), "activo": self.activo,
                    "conector": {"conectado": bool(self.conector and self.conector.conectado),
                                 "mensajes_recibidos": self.conector.recibidos if self.conector else 0,
                                 "mensajes_perdidos_por_secuencia": self.perdidos},
                    "modelo": {"estado": self.cal["estado"], "parametros": self.cal.get("parametros"),
                               "validacion": self.cal.get("validacion_resumen")},
                    "tags": cur, "esperado": self.esperado, "residuos": self.residuos, "diagnostico": self.diagnostico,
                    "estimaciones": self.estimaciones, "alertas_activas": list(self._alertas_activas.values()),
                    "alertas": list(self.alertas)[:30], "recomendacion": self.recomendacion,
                    "comandos": list(self.comandos.values())[-10:], "serie": list(self.serie)[-300:]}
