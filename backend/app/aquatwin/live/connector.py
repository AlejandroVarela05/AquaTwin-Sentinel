"""Conector ÚNICO del gemelo con el sistema externo «activo» (MQTT).

Un solo conector por sistema externo: recibe todo lo que publica el activo y es también la única vía de
salida de comandos (lazo de retorno). Orden fijo por mensaje: 1) lago en bruto, 2) procesamiento.
Reconexión automática con espera creciente (1-30 s); al reconectar, los estados retenidos restauran la
foto actual y el activo reenvía lo que guardó durante el corte.
"""
from __future__ import annotations

import json
import logging
import ssl
from datetime import datetime, timezone

import paho.mqtt.client as mqtt

from .config import entorno, secreto, topics_sistema

log = logging.getLogger("aquatwin.conector")


class ConectorMQTT:
    def __init__(self, gemelo):
        self.g = gemelo
        self.top = topics_sistema()
        self.env = entorno()
        self.conectado = False
        self.ultimo_error: str | None = None
        self.recibidos = 0
        c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="gemelo-aquatwin", clean_session=False)
        c.username_pw_set(secreto("MQTT_USER_GEMELO", "gemelo"), secreto("MQTT_PASS_GEMELO"))
        if self.env.mqtt_tls:
            c.tls_set(ca_certs=self.env.mqtt_ca, tls_version=ssl.PROTOCOL_TLS_CLIENT)
        c.reconnect_delay_set(1, 30)
        c.on_connect, c.on_disconnect, c.on_message = self._on_connect, self._on_disconnect, self._on_message
        self.c = c

    def arrancar(self):
        self.c.connect_async(self.env.mqtt_host, self.env.mqtt_port, keepalive=10)
        self.c.loop_start()

    def detener(self):
        self.c.disconnect()
        self.c.loop_stop()

    def _on_connect(self, c, _u, _f, rc, _p=None):
        if rc != 0:
            self.ultimo_error = f"conexión rechazada: {rc}"
            log.error(self.ultimo_error)
            return
        self.conectado = True
        self.ultimo_error = None
        raiz = self.top["estado_activo"].rsplit("/sistema", 1)[0]
        c.subscribe([(f"{raiz}/medidas/#", 1), (f"{raiz}/estados/#", 1), (f"{raiz}/alarmas/#", 1),
                     (self.top["estado_activo"], 1), (self.top["respuesta"], 1)])
        log.info("conector suscrito a %s", raiz)

    def _on_disconnect(self, *_a):
        self.conectado = False
        log.warning("conector desconectado del bróker; reintentando")

    def _on_message(self, _c, _u, msg):
        self.recibidos += 1
        t_recv = datetime.now(timezone.utc)
        self.g.lago.bruto(msg.topic, msg.payload)          # 1) lago de datos antes del procesamiento
        try:
            self.g.ingerir(msg.topic, msg.payload, t_recv, retenido=bool(msg.retain))  # 2) procesamiento
        except Exception as e:  # un mensaje malo nunca tumba el conector
            log.exception("error procesando %s: %s", msg.topic, e)

    def publicar_comando(self, cmd: dict) -> bool:
        if not self.conectado:
            return False
        info = self.c.publish(self.top["comando"], json.dumps(cmd, ensure_ascii=False), qos=1)
        return info.rc == mqtt.MQTT_ERR_SUCCESS
