#!/usr/bin/env bash
# Parada ordenada: primero el gemelo, después el activo (publica «offline» al salir) y por último el bróker.
cd "$(dirname "$0")/.."
for s in gemelo simulador broker; do
  if [ -f "run/$s.pid" ]; then
    pid=$(cat "run/$s.pid")
    if kill -0 "$pid" 2>/dev/null; then
      kill -TERM "$pid"; for _ in $(seq 1 20); do kill -0 "$pid" 2>/dev/null || break; sleep 0.3; done
      kill -0 "$pid" 2>/dev/null && kill -KILL "$pid"
      echo "parado $s ($pid)"
    fi
    rm -f "run/$s.pid"
  fi
done
