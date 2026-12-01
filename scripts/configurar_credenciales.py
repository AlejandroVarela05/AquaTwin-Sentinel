"""Genera las credenciales del despliegue en config/secretos/ (excluido de Git).

    .venv/bin/python scripts/configurar_credenciales.py [--forzar] [--tls]

* credenciales.env : contraseñas MQTT por usuario y tokens de la API por rol (texto, permisos 600)
* mqtt_passwd      : usuarios del bróker con hash Argon2 (el bróker nunca ve contraseñas en claro)
* ca.crt / servidor.crt / servidor.key (con --tls): CA propia y certificado del bróker (autofirmados,
  válidos solo para pruebas; en producción se usaría la PKI de la organización)
No sobrescribe nada que exista salvo con --forzar.
"""
from __future__ import annotations

import argparse
import os
import secrets
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend" / "app"))
from aquatwin.live.config import SECRETOS  # noqa: E402

USUARIOS_MQTT = ("simulador", "gemelo")
ROLES_API = ("LECTOR", "OPERADOR", "ADMIN")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--forzar", action="store_true")
    ap.add_argument("--tls", action="store_true")
    a = ap.parse_args()
    SECRETOS.mkdir(parents=True, exist_ok=True)
    env = SECRETOS / "credenciales.env"
    if env.exists() and not a.forzar:
        print(f"Ya existen credenciales en {env} (use --forzar para regenerarlas)")
    else:
        lines = ["# Generado por scripts/configurar_credenciales.py. NO subir a Git."]
        for u in USUARIOS_MQTT:
            lines += [f"MQTT_USER_{u.upper()}={u}", f"MQTT_PASS_{u.upper()}={secrets.token_urlsafe(18)}"]
        for r in ROLES_API:
            lines.append(f"API_TOKEN_{r}={secrets.token_urlsafe(24)}")
        env.write_text("\n".join(lines) + "\n", encoding="utf-8")
        os.chmod(env, 0o600)
        print(f"Credenciales generadas en {env}")
    vals = dict(l.split("=", 1) for l in env.read_text(encoding="utf-8").splitlines() if "=" in l and not l.startswith("#"))
    from pwdlib import PasswordHash
    from pwdlib.hashers.argon2 import Argon2Hasher
    h = PasswordHash((Argon2Hasher(),))
    pw = SECRETOS / "mqtt_passwd"
    pw.write_text("".join(f"{u}:{h.hash(vals[f'MQTT_PASS_{u.upper()}'])}\n" for u in USUARIOS_MQTT), encoding="utf-8")
    os.chmod(pw, 0o600)
    print(f"Usuarios del bróker (Argon2) en {pw}")
    if a.tls and (a.forzar or not (SECRETOS / "servidor.crt").exists()):
        s = str(SECRETOS)
        cmds = [
            f"openssl req -x509 -new -nodes -newkey rsa:2048 -keyout {s}/ca.key -out {s}/ca.crt -days 365 -subj /CN=AquaTwin-CA-pruebas",
            f"openssl req -new -nodes -newkey rsa:2048 -keyout {s}/servidor.key -out {s}/servidor.csr -subj /CN=localhost",
        ]
        for c in cmds:
            subprocess.run(c.split(), check=True, capture_output=True)
        ext = SECRETOS / "san.ext"
        ext.write_text("subjectAltName=DNS:localhost,DNS:broker,IP:127.0.0.1\n")
        subprocess.run(["openssl", "x509", "-req", "-in", f"{s}/servidor.csr", "-CA", f"{s}/ca.crt", "-CAkey", f"{s}/ca.key",
                        "-CAcreateserial", "-out", f"{s}/servidor.crt", "-days", "365", "-extfile", str(ext)], check=True, capture_output=True)
        os.chmod(SECRETOS / "servidor.key", 0o600)
        print(f"Certificados TLS de pruebas en {SECRETOS}")


if __name__ == "__main__":
    main()
