#!/usr/bin/env bash
# Despliegue desde cero en un directorio limpio (sin .venv, sin datos, sin secretos), en puertos alternativos
# para no interferir con un sistema en marcha. Simula «otra máquina» en lo que depende del repositorio; NO
# sustituye la prueba en un ordenador distinto (REQ-32).
# Uso: scripts/prueba_despliegue_limpio.sh [directorio_destino]
set -euo pipefail
SRC="$(cd "$(dirname "$0")/.." && pwd)"
DST=${1:-$(mktemp -d)/AquaTwin-limpio}
echo "== $(date -u +%FT%TZ) · origen $SRC -> destino $DST"
mkdir -p "$DST"
rsync -a --exclude .venv --exclude data/lake --exclude config/secretos --exclude run --exclude backups \
      --exclude '__pycache__' --exclude .pytest_cache --exclude results/_historico "$SRC"/ "$DST"/
cd "$DST"
echo "== python: $(python3 --version)"
python3 -m venv .venv
.venv/bin/pip install -q -r requirements.lock
.venv/bin/pip install -q --no-deps -e .
echo "== pruebas"
.venv/bin/python -m pytest -p no:cacheprovider -W ignore 2>&1 | tail -1
echo "== arranque en puertos alternativos (MQTT 1993, TLS 8993, activo 8776, gemelo 8775)"
export MQTT_PORT=1993 MQTT_PORT_TLS=8993 PORT=8775 PORT_ACTIVO=8776
./scripts/arrancar_todo.sh
sleep 8
echo "== salud: $(curl -s localhost:8775/api/health)"
curl -s localhost:8775/api/vivo/estado | .venv/bin/python -c "import json,sys; d=json.load(sys.stdin); print('== activo', d['activo']['estado'], '· tags', len(d['tags']), '· modelo', d['modelo']['estado'], '· diagnóstico', d['diagnostico']['estado'])"
echo "== copia de seguridad y restauración"
./scripts/copia_seguridad.sh backups | tail -1
N1=$(.venv/bin/python -c "import sqlite3; print(sqlite3.connect('backups/../data/lake/historico.sqlite').execute('select count(*) from lecturas').fetchone()[0])")
F=$(ls -t backups/*.tar.gz | head -1)
NO_ARRANCAR=1 ./scripts/restaurar.sh "$F" | tail -2
N2=$(.venv/bin/python -c "import sqlite3; print(sqlite3.connect('data/lake/historico.sqlite').execute('select count(*) from lecturas').fetchone()[0])")
echo "== lecturas en el histórico: antes de restaurar >= $N1 (sistema escribiendo) · restauradas $N2 · copia $F"
./scripts/parar_todo.sh || true
echo "== fin $(date -u +%FT%TZ)"
