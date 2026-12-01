"""Proceso del ACTIVO SIMULADO: publica por MQTT, recibe comandos y ofrece un panel local (puerto 8766).

    python -m uvicorn --app-dir simulador servicio:app --port 8766   (lo hace scripts/arrancar_todo.sh)

* Publica cada `periodo_publicacion_s` todas las señales del catálogo (QoS 1; estados retenidos).
* Testamento MQTT (LWT): si el activo cae sin despedirse, el bróker publica «offline» en sistema/estado.
* Corte de comunicaciones provocado: el activo guarda las lecturas en un búfer local (store & forward)
  y las reenvía con su marca temporal original al recuperar la conexión.
* El panel local es la «HMI del activo» para PROVOCAR fallos en la demostración; no forma parte del gemelo.
"""
from __future__ import annotations

import json
import logging
import ssl
import sys
import threading
import time
from contextlib import asynccontextmanager
from pathlib import Path

import paho.mqtt.client as mqtt
from fastapi import FastAPI
from fastapi.responses import FileResponse

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent / "backend" / "app"))
sys.path.insert(0, str(AQUI))

from aquatwin.live import vqk  # noqa: E402
from aquatwin.live.config import catalogo, entorno, secreto, topics_sistema  # noqa: E402
from planta import PlantaSimulada  # noqa: E402

log = logging.getLogger("simulador")
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(levelname)s %(message)s")


class ServicioActivo:
    def __init__(self):
        self.planta = PlantaSimulada()
        self.periodo = float(catalogo()["periodo_publicacion_s"])
        self.top = topics_sistema()
        self.env = entorno()
        self.conectado = False
        self.parar = threading.Event()
        self.publicados = 0
        self.client = self._cliente()

    def _cliente(self) -> mqtt.Client:
        c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="planta-sim-01", clean_session=False)
        c.username_pw_set(secreto("MQTT_USER_SIMULADOR", "simulador"), secreto("MQTT_PASS_SIMULADOR"))
        c.will_set(self.top["estado_activo"], json.dumps({"estado": "offline", "motivo": "conexión perdida (LWT)"}), qos=1, retain=True)
        if self.env.mqtt_tls:
            c.tls_set(ca_certs=self.env.mqtt_ca, tls_version=ssl.PROTOCOL_TLS_CLIENT)
        c.reconnect_delay_set(1, 10)
        c.on_connect = self._on_connect
        c.on_disconnect = self._on_disconnect
        c.on_message = self._on_message
        return c

    def _on_connect(self, c, _u, _f, rc, _p=None):
        if rc != 0:
            log.error("conexión rechazada por el bróker: %s", rc)
            return
        self.conectado = True
        c.publish(self.top["estado_activo"], json.dumps({"estado": "online", "t": vqk.ahora_iso()}), qos=1, retain=True)
        c.subscribe(self.top["comando"], qos=1)
        log.info("conectado al bróker %s:%s", self.env.mqtt_host, self.env.mqtt_port)

    def _on_disconnect(self, *_a):
        self.conectado = False
        log.warning("desconectado del bróker")

    def _on_message(self, c, _u, msg):
        try:
            cmd = json.loads(msg.payload)
        except ValueError:
            return
        ack = self.planta.aplicar_comando(cmd)
        log.info("comando %s -> %s (%s)", cmd.get("id"), ack["resultado"], ack.get("motivo"))
        c.publish(self.top["respuesta"], json.dumps(ack, ensure_ascii=False), qos=1)

    def _cortar(self):
        """Corte de red brusco: cerramos el socket sin DISCONNECT -> el bróker publica el testamento."""
        self.client.loop_stop()
        try:
            s = self.client.socket()
            if s:
                s.close()
        except OSError:
            pass
        self.conectado = False

    def _reanudar(self):
        try:
            self.client.reconnect()
        except OSError as e:
            log.warning("reconexión fallida: %s", e)
        self.client.loop_start()

    def bucle(self):
        t_prev = time.monotonic()
        en_corte = False
        while not self.parar.is_set():
            t0 = time.monotonic()
            msgs = self.planta.paso(t0 - t_prev)
            t_prev = t0
            if self.planta.corte and not en_corte:
                self._cortar()
                en_corte = True
            elif not self.planta.corte and en_corte:
                self._reanudar()
                en_corte = False
            if en_corte or not self.conectado:
                self.planta.buffer.extend(msgs)
            else:
                while self.planta.buffer and self.conectado:  # reenvío ordenado de lo guardado
                    tp, pl, rt = self.planta.buffer.popleft()
                    self.client.publish(tp, pl, qos=1, retain=False)
                for tp, pl, rt in msgs:
                    self.client.publish(tp, pl, qos=1, retain=rt)
                    self.publicados += 1
            self.parar.wait(max(0.0, self.periodo - (time.monotonic() - t0)))

    def arrancar(self):
        self.client.connect_async(self.env.mqtt_host, self.env.mqtt_port, keepalive=5)
        self.client.loop_start()
        threading.Thread(target=self.bucle, daemon=True, name="publicador").start()

    def detener(self):
        self.parar.set()
        if self.conectado:
            self.client.publish(self.top["estado_activo"], json.dumps({"estado": "offline", "motivo": "parada ordenada"}), qos=1, retain=True).wait_for_publish(2)
        self.client.disconnect()
        self.client.loop_stop()


SERVICIO: ServicioActivo | None = None


@asynccontextmanager
async def lifespan(_app):
    global SERVICIO
    SERVICIO = ServicioActivo()
    SERVICIO.arrancar()
    yield
    SERVICIO.detener()


app = FastAPI(title="Activo simulado — zona de toboganes (panel local)", lifespan=lifespan)


@app.get("/")
def panel():
    return FileResponse(AQUI / "static" / "panel.html")


@app.get("/api/estado")
def estado():
    s = SERVICIO
    return {"conectado_broker": s.conectado, "mensajes_publicados": s.publicados, **s.planta.resumen(),
            "aviso": "Activo SIMULADO (datos sintéticos). La verdad física solo se muestra aquí, en el panel del activo; el gemelo no la recibe."}


@app.post("/api/fallos")
def fallos(f: dict):
    return SERVICIO.planta.inyectar(f)
