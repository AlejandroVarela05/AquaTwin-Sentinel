#!/usr/bin/env bash
# Copia de seguridad de lo que NO se puede regenerar: lago de datos (bruto + histórico + auditoría),
# calibración vigente del modelo y configuración. Los secretos van en copia aparte y cifrada (no aquí).
# Uso: scripts/copia_seguridad.sh [destino]   -> backups/aquatwin_AAAAmmdd_HHMMSS.tar.gz + .sha256
set -euo pipefail
cd "$(dirname "$0")/.."
DEST=${1:-backups}; mkdir -p "$DEST"
F="$DEST/aquatwin_$(date -u +%Y%m%d_%H%M%S).tar.gz"
# el histórico SQLite se copia de forma consistente con la API de copia de SQLite (aunque el gemelo esté escribiendo)
TMP=$(mktemp -d)
if [ -f data/lake/historico.sqlite ]; then
  ${PY:-.venv/bin/python} -c "import sqlite3,sys; s=sqlite3.connect('data/lake/historico.sqlite'); d=sqlite3.connect(sys.argv[1]); s.backup(d); d.close()" "$TMP/historico.sqlite"
fi
tar -czf "$F" --exclude='data/lake/historico.sqlite*' data/lake model/calibracion_activo.yaml config/catalogo_tags.yaml config/settings.yaml -C "$TMP" $( [ -f "$TMP/historico.sqlite" ] && echo historico.sqlite )
rm -rf "$TMP"
shasum -a 256 "$F" > "$F.sha256"
echo "Copia: $F ($(du -h "$F" | cut -f1))"
