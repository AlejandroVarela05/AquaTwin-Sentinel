"""Simulador del ACTIVO: la zona de toboganes «como si fuera la planta real» (sustituto declarado del activo).

Calcula el estado físico con EPANET 2.2 y su VERDAD OCULTA (verdad_oculta.yaml), añade el error de cada
instrumento (catálogo de tags) y genera mensajes V/Q/K con marca temporal. Ejecuta los comandos que recibe
(lazo de retorno) con sus propios enclavamientos, y admite fallos provocados desde su panel local.
Todo lo que produce es SINTÉTICO: nunca lo presentamos como medidas de un parque real.
"""
from __future__ import annotations

import math
import threading
from collections import deque
from pathlib import Path

import numpy as np
import yaml

from aquatwin.live import vqk
from aquatwin.live.config import catalogo, topic, topics_sistema
from aquatwin.live.hydro import Fisica, Hidraulica, Operacion
from aquatwin.network import SLIDE_IDS, default_tcv_settings
from aquatwin.params import load_params

AQUI = Path(__file__).resolve().parent
SRC = "planta-sim-01"
MODOS_SENSOR = ("congelado", "sesgo", "deriva", "perdida")


class PlantaSimulada:
    def __init__(self, verdad_path: Path = AQUI / "verdad_oculta.yaml", seed: int | None = None):
        self.verdad = yaml.safe_load(verdad_path.read_text(encoding="utf-8"))
        self.hid = Hidraulica(load_params())
        self.rng = np.random.default_rng(seed if seed is not None else self.verdad.get("semilla_ruido", 7))
        self.lock = threading.RLock()
        self.cat = catalogo()
        self.reiniciar()

    # ------------------------------------------------------------------ estado
    def reiniciar(self):
        with self.lock:
            self.mando = {"P1": True, "P2": False}
            self.disparo = {"P1": False, "P2": False}
            self.va_abierta = {s: True for s in SLIDE_IDS}
            self.vs_abierta = {"A": True, "B": True, "C": True}
            self.tcv = default_tcv_settings()
            self.desgaste_P1 = 1.0
            self.fuga_cm2 = 0.0
            self.fallos_sensor: dict[str, dict] = {}
            self.dosificadora_parada = False
            q = self.verdad["calidad_agua"]
            self.agua = {"AT-CL": q["cloro_mgL"], "AT-PH": q["pH"], "AT-TUR": q["turbidez_UNF"]}
            self.corte = False
            self.seq = 0
            self.ultimo: dict[str, float] = {}
            self.buffer: deque = deque(maxlen=20000)  # almacenamiento local durante un corte (store & forward)
            self.eventos: deque = deque(maxlen=200)

    def bombas_en_marcha(self) -> tuple:
        return tuple(b for b in ("P1", "P2") if self.mando[b] and not self.disparo[b])

    def operacion(self) -> Operacion:
        aisl = tuple(b for b, ok in self.vs_abierta.items() if not ok)
        tob = tuple(s for s in SLIDE_IDS if self.va_abierta[s])
        return Operacion(bombas=self.bombas_en_marcha(), toboganes=tob, ramales_aislados=aisl, tcv_K=dict(self.tcv))

    def fisica(self) -> Fisica:
        v = self.verdad
        hf = v["factor_altura_P1"] * self.desgaste_P1
        # la fuga está en el ramal A: si se aísla el ramal, deja de perder agua
        fuga = self.fuga_cm2 if self.vs_abierta["A"] else 0.0
        return Fisica(rugosidad_mm=v["rugosidad_mm"], factor_altura_P1=hf, factor_rend_P1=1 - 0.6 * (1 - hf),
                      p_tobera_m=v["p_tobera_m"], factor_prefiltro=v["factor_prefiltro"], fuga_cm2=fuga)

    def verdad_actual(self) -> dict:
        with self.lock:
            return self.hid.estado(self.operacion(), self.fisica())

    # ------------------------------------------------------------------ medidas
    def _medir(self, tag: dict, x: float, dt_s: float) -> tuple[float | None, str]:
        sigma = tag.get("sigma_rel", 0.0) * abs(x) + tag.get("sigma_abs", 0.0)
        y = x + float(self.rng.normal(0.0, 1.0)) * sigma
        f = self.fallos_sensor.get(tag["id"])
        if f:
            f["edad_s"] = f.get("edad_s", 0.0) + dt_s
            if f["modo"] == "perdida":
                return None, "BAD"  # el propio transmisor indica «sin señal»
            if f["modo"] == "congelado":
                f.setdefault("valor_fijo", self.ultimo.get(tag["id"], y))
                return f["valor_fijo"], "GOOD"  # el transmisor no sabe que está congelado
            if f["modo"] == "sesgo":
                y += f.get("valor", 0.1) * max(abs(x), 1.0)
            if f["modo"] == "deriva":  # valor = deriva relativa por minuto
                y += f.get("valor", 0.01) * max(abs(x), 1.0) * f["edad_s"] / 60.0
        lo, hi = tag["rango"]
        y = min(max(y, lo), hi + 0.05 * (hi - lo))  # el transmisor no baja de su mínimo de escala; satura un 5 % por encima
        return round(y, 4), "GOOD"

    def _calidad_agua(self, dt_s: float):
        q = self.verdad["calidad_agua"]
        a = self.agua
        if self.dosificadora_parada:  # decaimiento del cloro (constante de tiempo ACELERADA: 90 s)
            a["AT-CL"] *= math.exp(-dt_s / 90.0)
        else:
            a["AT-CL"] += (q["cloro_mgL"] - a["AT-CL"]) * (1 - math.exp(-dt_s / 60.0))
        a["AT-PH"] += (q["pH"] - a["AT-PH"]) * 0.05 + float(self.rng.normal(0, 0.003))
        a["AT-TUR"] = max(0.05, a["AT-TUR"] + (q["turbidez_UNF"] - a["AT-TUR"]) * 0.05 + float(self.rng.normal(0, 0.01)))

    def paso(self, dt_s: float, t_iso: str | None = None) -> list[tuple[str, bytes, bool]]:
        """Un periodo de muestreo: devuelve [(tópico, carga, retener)]."""
        with self.lock:
            t_iso = t_iso or vqk.ahora_iso()
            x = self.verdad_actual()
            self._calidad_agua(dt_s)
            on = self.bombas_en_marcha()
            out = []
            for tag in self.cat["tags"]:
                k = tag["id"]
                if tag["clase"] == "medidas":
                    xv = self.agua[k] if k.startswith("AT-") else x[tag["variable_modelo"]]
                    v, q = self._medir(tag, xv, dt_s)
                elif k.startswith("YS-"):
                    v, q = int(k[3:] in on), "GOOD"
                elif k.startswith("XA-"):
                    v, q = int(self.disparo[k[3:]]), "GOOD"
                elif k.startswith("ZS-VA-"):
                    v, q = int(self.va_abierta["TBG-" + k[-1]]), "GOOD"
                elif k.startswith("ZS-VS-"):
                    v, q = int(self.vs_abierta[k[-1]]), "GOOD"
                elif k.startswith("ZT-VE-"):
                    v, q = round(self.tcv["VE-" + k[-1]], 3), "GOOD"
                else:
                    continue
                if v is not None:
                    self.ultimo[k] = v
                self.seq += 1
                out.append((topic(k), vqk.construir(k, v, q, tag["unidad"], self.seq, SRC, t_iso), tag["clase"] != "medidas"))
            return out

    # ------------------------------------------------------------------ lazo de retorno (comandos)
    def aplicar_comando(self, cmd: dict) -> dict:
        """Ejecuta un comando del gemelo con los enclavamientos propios del activo."""
        with self.lock:
            acc = cmd.get("accion")
            base = {"id": cmd.get("id"), "accion": acc, "t": vqk.ahora_iso(), "src": SRC}
            if acc == "rearmar":
                b = cmd.get("bomba")
                if b not in self.disparo:
                    return {**base, "resultado": "RECHAZADO", "motivo": f"bomba desconocida {b}"}
                if self.disparo[b] and cmd.get("confirmado_en_campo") is not True:
                    return {**base, "resultado": "RECHAZADO", "motivo": "El rearme de una protección exige confirmación del técnico en campo"}
                self.disparo[b] = False
                return {**base, "resultado": "EJECUTADO", "motivo": f"{b} rearmada"}
            if acc != "aplicar_configuracion":
                return {**base, "resultado": "RECHAZADO", "motivo": f"acción no admitida: {acc}"}
            bombas = set(cmd.get("bombas", []))
            tob = set(cmd.get("toboganes", []))
            aisl = set(cmd.get("aislar_ramales", []))
            if not bombas <= {"P1", "P2"} or not tob <= set(SLIDE_IDS) or not aisl <= {"A", "B", "C"}:
                return {**base, "resultado": "RECHAZADO", "motivo": "identificadores desconocidos"}
            disparadas = [b for b in bombas if self.disparo[b]]
            if disparadas:  # enclavamiento: una bomba disparada no arranca por mando remoto
                return {**base, "resultado": "RECHAZADO", "motivo": f"enclavamiento: {', '.join(disparadas)} con protección disparada"}
            for s in tob:
                if s[-1] in aisl:
                    return {**base, "resultado": "RECHAZADO", "motivo": f"incoherente: {s} abierto con su ramal aislado"}
            tcv = cmd.get("tcv_K") or {}
            if any((k not in self.tcv) or not (0 <= float(v) <= 2000) for k, v in tcv.items()):
                return {**base, "resultado": "RECHAZADO", "motivo": "ajuste de válvula de equilibrado fuera de rango"}
            self.mando = {b: b in bombas for b in ("P1", "P2")}
            self.va_abierta = {s: s in tob for s in SLIDE_IDS}
            self.vs_abierta = {b: b not in aisl for b in ("A", "B", "C")}
            self.tcv.update({k: float(v) for k, v in tcv.items()})
            self.eventos.append({"t": base["t"], "evento": "comando ejecutado", "detalle": cmd})
            return {**base, "resultado": "EJECUTADO", "motivo": "configuración aplicada",
                    "estado": {"bombas": sorted(bombas), "toboganes": sorted(tob), "aislados": sorted(aisl)}}

    # ------------------------------------------------------------------ fallos provocados (panel del activo)
    def inyectar(self, f: dict) -> dict:
        with self.lock:
            tipo = f.get("tipo")
            if tipo == "disparo_bomba":
                self.disparo[f.get("bomba", "P1")] = True
            elif tipo == "fuga_ramal_A":
                self.fuga_cm2 = float(f.get("area_cm2", 20.0))
            elif tipo == "desgaste_P1":
                self.desgaste_P1 = float(f.get("factor", 0.92))
            elif tipo == "sensor":
                if f.get("tag") not in self.cat["por_id"] or f.get("modo") not in MODOS_SENSOR:
                    return {"ok": False, "motivo": "tag o modo de fallo desconocido"}
                self.fallos_sensor[f["tag"]] = {"modo": f["modo"], "valor": float(f.get("valor", 0.1))}
            elif tipo == "dosificadora_parada":
                self.dosificadora_parada = bool(f.get("activo", True))
            elif tipo == "corte_comunicaciones":
                self.corte = bool(f.get("activo", True))
            elif tipo == "reparar_todo":
                corte = self.corte
                self.reiniciar()
                self.corte = corte
            else:
                return {"ok": False, "motivo": f"tipo de fallo desconocido: {tipo}"}
            self.eventos.append({"t": vqk.ahora_iso(), "evento": "fallo provocado", "detalle": f})
            return {"ok": True, "fallo": f}

    def resumen(self) -> dict:
        with self.lock:
            return {"bombas_mando": self.mando, "disparo": self.disparo, "toboganes_abiertos": self.va_abierta,
                    "ramales_abiertos": self.vs_abierta, "tcv_K": self.tcv, "fuga_cm2": self.fuga_cm2,
                    "desgaste_P1": self.desgaste_P1, "fallos_sensor": self.fallos_sensor,
                    "dosificadora_parada": self.dosificadora_parada, "corte_comunicaciones": self.corte,
                    "mensajes_en_buffer": len(self.buffer), "verdad_fisica": {k: round(v, 2) for k, v in self.verdad_actual().items()},
                    "eventos": list(self.eventos)[-15:]}


def topics() -> dict:
    return topics_sistema()
