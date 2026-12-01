"""Prueba de seguridad del bróker (requiere el sistema en marcha): autenticación, TLS y ACL por tópico.

    .venv/bin/python scripts/prueba_broker_acl.py   -> imprime cada comprobación y termina con código 1 si alguna falla
"""
import sys
import time
from pathlib import Path

import paho.mqtt.client as mqtt

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend" / "app"))
from aquatwin.live.config import SECRETOS, secreto  # noqa: E402

R = "aquapark/galicia/zona-toboganes"


def cliente(user, pwd, tls=False):
    c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    if user:
        c.username_pw_set(user, pwd)
    res, got = {}, []
    c.on_connect = lambda c_, u, f, rc, p=None: res.__setitem__("rc", str(rc))
    c.on_message = lambda c_, u, m: got.append((m.topic, m.payload))
    if tls:
        c.tls_set(ca_certs=str(SECRETOS / "ca.crt"))
    try:
        c.connect("localhost", 8883 if tls else 1883, 5)
        c.loop_start()
        time.sleep(1)
    except Exception as e:  # noqa: BLE001
        res["rc"] = f"EXC {e}"
    return c, res, got


def main():
    checks = []
    for name, u, p in (("anónimo", None, None), ("contraseña errónea", "gemelo", "x")):
        c, r, _ = cliente(u, p)
        checks.append((f"{name} rechazado", r.get("rc") == "Not authorized", r.get("rc")))
        c.loop_stop()
    g, r, got_g = cliente("gemelo", secreto("MQTT_PASS_GEMELO"), tls=True)
    checks.append(("gemelo conecta por TLS (8883) con la CA propia", r.get("rc") == "Success", r.get("rc")))
    g.subscribe(R + "/#", 1)
    s, r2, got_s = cliente("simulador", secreto("MQTT_PASS_SIMULADOR"))
    s.subscribe(R + "/#", 1)
    time.sleep(1)
    s.publish(R + "/comandos/solicitud", b"SIM-NO-DEBE", 1)
    g.publish(R + "/medidas/FT-A", b"GEMELO-NO-DEBE", 1)
    time.sleep(3)
    checks.append(("el gemelo recibe las medidas del activo", any("/medidas/" in t for t, _ in got_g), len(got_g)))
    checks.append(("el activo NO puede publicar comandos", not any(pl == b"SIM-NO-DEBE" for _, pl in got_g), ""))
    checks.append(("el gemelo NO puede publicar medidas", not any(pl == b"GEMELO-NO-DEBE" for _, pl in got_g + got_s), ""))
    checks.append(("la cuenta del activo NO lee el espacio de tópicos (ni retenidos)", len(got_s) == 0, len(got_s)))
    for c in (g, s):
        c.loop_stop()
        c.disconnect()
    ok = True
    for txt, res, det in checks:
        ok &= bool(res)
        print(f"[{'OK' if res else 'FALLA'}] {txt} ({det})")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
