#!/usr/bin/env bash
# Doble clic en Finder: prepara la demo en vivo de AquaTwin Sentinel.
# Reinicia el sistema limpio, espera a que el gemelo esté listo, abre la planta y el gemelo en el
# navegador y copia la clave del operador al portapapeles (para pegarla cuando «Aplicar» la pida).
cd "$(dirname "$0")" || exit 1
echo "== Preparando la demo de AquaTwin Sentinel…"
./scripts/parar_todo.sh >/dev/null 2>&1
./scripts/arrancar_todo.sh || { echo "No se pudo arrancar. Revisa run/*.log"; read -r -p "Pulsa Intro para cerrar"; exit 1; }
echo "== Esperando a que el gemelo esté listo…"
listo=no
for _ in $(seq 1 60); do
  if curl -s http://127.0.0.1:8765/api/vivo/estado | .venv/bin/python -c "
import json,sys; d=json.load(sys.stdin)
sys.exit(0 if d['activo']['estado']=='online' and d['diagnostico'].get('estado')=='normal' and not d['alertas_activas'] else 1)" 2>/dev/null; then listo=si; break; fi
  sleep 2
done
grep '^API_TOKEN_OPERADOR=' config/secretos/credenciales.env | cut -d= -f2- | tr -d '\n' | pbcopy
open "http://127.0.0.1:8766/"; sleep 1; open "http://127.0.0.1:8765/"
echo
if [ "$listo" = si ]; then echo "== LISTO: planta en línea, modelo calibrado, sin alertas."; else echo "== AVISO: el gemelo aún no está en estado normal; espera 20 s y recarga la página."; fi
echo "   · Izquierda: planta  http://127.0.0.1:8766"
echo "   · Derecha:  gemelo   http://127.0.0.1:8765  (pestaña «0 · En vivo»)"
echo "   · La clave del operador ya está copiada: pégala (Cmd+V) cuando «Aplicar» la pida."
echo "   · Al terminar la exposición: ./scripts/parar_todo.sh (o deja el sistema en marcha)."
