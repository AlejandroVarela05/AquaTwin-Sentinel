#!/usr/bin/env bash
# Arranca el sistema completo SIN contenedores (para la máquina de desarrollo y la demo):
#   bróker MQTT (1883/8883) -> activo simulado (panel 8766) -> gemelo con conector (dashboard 8765)
# Registros en run/*.log y PID en run/*.pid. Parada: scripts/parar_todo.sh
set -euo pipefail
cd "$(dirname "$0")/.."
PY=${PY:-.venv/bin/python}
mkdir -p run
[ -f config/secretos/credenciales.env ] || "$PY" scripts/configurar_credenciales.py ${GENERAR_TLS:---tls}
[ -f results/manifest.json ] || "$PY" scripts/run_validation.py
esta_vivo() { [ -f "run/$1.pid" ] && kill -0 "$(cat "run/$1.pid")" 2>/dev/null; }
espera_puerto() { for _ in $(seq 1 40); do nc -z 127.0.0.1 "$1" 2>/dev/null && return 0; sleep 0.5; done; echo "No responde el puerto $1"; return 1; }
if ! esta_vivo broker; then
  nohup "$PY" broker/broker.py > run/broker.log 2>&1 & echo $! > run/broker.pid
fi
espera_puerto "${MQTT_PORT:-1883}"
if ! esta_vivo simulador; then
  nohup "$PY" -m uvicorn --app-dir simulador servicio:app --host 127.0.0.1 --port "${PORT_ACTIVO:-8766}" > run/simulador.log 2>&1 & echo $! > run/simulador.pid
fi
espera_puerto "${PORT_ACTIVO:-8766}"
if ! esta_vivo gemelo; then
  AQUATWIN_VIVO=1 nohup "$PY" -m uvicorn --app-dir backend/app aquatwin.api.main:app --host 127.0.0.1 --port "${PORT:-8765}" > run/gemelo.log 2>&1 & echo $! > run/gemelo.pid
fi
espera_puerto "${PORT:-8765}"
echo "Sistema en marcha:"
echo "  Gemelo (dashboard): http://127.0.0.1:${PORT:-8765}"
echo "  Panel del activo simulado: http://127.0.0.1:${PORT_ACTIVO:-8766}"
echo "  Bróker MQTT: 127.0.0.1:${MQTT_PORT:-1883} (TLS ${MQTT_PORT_TLS:-8883})"
