"""Bróker MQTT del despliegue (amqtt, Python puro): autenticación por usuario y control de acceso por tópico.

    .venv/bin/python broker/broker.py            (lo hace scripts/arrancar_todo.sh)

Listeners: TCP 1883 (desarrollo, solo 127.0.0.1 salvo MQTT_BIND) y, si existen los certificados de
config/secretos/ (scripts/configurar_credenciales.py --tls), TLS 8883.
ACL (mínimo privilegio):
  simulador -> publica medidas/estados/alarmas/sistema y respuestas; se suscribe solo a comandos/solicitud
  gemelo    -> se suscribe a todo el espacio de la zona; publica solo comandos/solicitud
No hay acceso anónimo.
"""
from __future__ import annotations

import asyncio
import logging
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend" / "app"))
from amqtt.broker import Broker  # noqa: E402
from amqtt.contexts import Action  # noqa: E402
from amqtt.plugins.topic_checking import TopicAccessControlListPlugin  # noqa: E402

from aquatwin.live.config import SECRETOS, catalogo  # noqa: E402


class AclEstricta(TopicAccessControlListPlugin):
    """Además de la ACL de suscripción y publicación, filtra la ENTREGA (RECEIVE) con la ACL de suscripción.
    Motivo: con amqtt 0.12.2 comprobamos que un cliente con la suscripción denegada recibía igualmente los
    mensajes retenidos (docs/evidencias/prueba_broker_acl.txt). Defensa en profundidad."""

    async def topic_filtering(self, *, session=None, topic=None, action=None):
        if action == Action.RECEIVE:
            acl = self._get_config_option("acl", None) or {}
            user = (session.username if session else None) or "anonymous"
            return any(self.topic_ac(topic, t) for t in acl.get(user, []))
        return await super().topic_filtering(session=session, topic=topic, action=action)


class BrokerSeguro(Broker):
    """Los mensajes retenidos solo se entregan si el cliente puede suscribirse a ese tópico concreto."""

    async def _publish_retained_messages_for_subscription(self, subscription, session):
        topic_filter, qos = subscription
        tareas = []
        for topic, retained in list(self._retained_messages.items()):
            if not self._matches(topic, topic_filter):
                continue
            if not await self._topic_filtering(session, topic=topic, action=Action.RECEIVE):
                continue  # retenido de un tópico que este cliente no puede leer
            handler = self._get_handler(session)
            if handler:
                tareas.append(asyncio.ensure_future(handler.mqtt_publish(retained.topic, retained.data, min(qos, retained.qos or qos), retain=True)))
        if tareas:
            await asyncio.wait(tareas)


def configuracion() -> dict:
    r = catalogo()["raiz_topicos"]
    bind = os.environ.get("MQTT_BIND", "127.0.0.1")
    listeners = {"default": {"type": "tcp", "bind": f"{bind}:{os.environ.get('MQTT_PORT_PLANO', os.environ.get('MQTT_PORT', '1883'))}"}}
    if (SECRETOS / "servidor.crt").exists():
        listeners["tls"] = {"type": "tcp", "bind": f"{bind}:{os.environ.get('MQTT_PORT_TLS', '8883')}", "ssl": True,
                            "certfile": str(SECRETOS / "servidor.crt"), "keyfile": str(SECRETOS / "servidor.key")}
    return {
        "listeners": listeners,
        "plugins": {
            "amqtt.plugins.authentication.FileAuthPlugin": {"password_file": str(SECRETOS / "mqtt_passwd")},
            "broker.AclEstricta": {
                "acl": {"simulador": [f"{r}/comandos/solicitud"], "gemelo": [f"{r}/#"]},
                "publish_acl": {"simulador": [f"{r}/medidas/#", f"{r}/estados/#", f"{r}/alarmas/#",
                                              f"{r}/sistema/#", f"{r}/comandos/respuesta"],
                                "gemelo": [f"{r}/comandos/solicitud"]},
            },
        },
    }


async def main():
    if not (SECRETOS / "mqtt_passwd").exists():
        sys.exit("Faltan credenciales: ejecute scripts/configurar_credenciales.py")
    b = BrokerSeguro(configuracion())
    await b.start()
    logging.getLogger("broker").info("bróker MQTT en marcha: %s", list(configuracion()["listeners"].values()))
    await asyncio.Event().wait()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(levelname)s %(message)s")
    logging.getLogger("amqtt").setLevel(logging.WARNING)
    logging.getLogger("transitions").setLevel(logging.WARNING)
    asyncio.run(main())
