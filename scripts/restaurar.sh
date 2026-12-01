#!/usr/bin/env bash
# Restauración desde una copia: comprueba la suma SHA-256, para el sistema, restaura y vuelve a arrancar.
# Uso: scripts/restaurar.sh backups/aquatwin_AAAAmmdd_HHMMSS.tar.gz
set -euo pipefail
cd "$(dirname "$0")/.."
F=${1:?Indique el fichero de copia}
shasum -a 256 -c "$F.sha256"
./scripts/parar_todo.sh || true
TMP=$(mktemp -d); tar -xzf "$F" -C "$TMP"
rm -rf data/lake && mkdir -p data && cp -R "$TMP/data/lake" data/lake
[ -f "$TMP/historico.sqlite" ] && cp "$TMP/historico.sqlite" data/lake/historico.sqlite
cp "$TMP/model/calibracion_activo.yaml" model/calibracion_activo.yaml
cp "$TMP/config/catalogo_tags.yaml" config/catalogo_tags.yaml
rm -rf "$TMP"
echo "Restaurado desde $F"
[ "${NO_ARRANCAR:-0}" = "1" ] || ./scripts/arrancar_todo.sh
