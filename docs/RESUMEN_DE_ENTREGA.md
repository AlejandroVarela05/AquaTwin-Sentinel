# Resumen de entrega (actualizado el 01/12/2026)

## Qué se ha construido realmente
- **Gemelo en vivo:**
  - un activo simulado (EPANET + verdad oculta + instrumentos + enclavamientos) publica 27 señales V/Q/K cada 2 s por **MQTT** (bróker con Argon2, ACL y TLS);
  - un **conector único** guarda cada mensaje en el **lago** y lo procesa;
  - la calidad del dato se evalúa con rango, obsolescencia, congelado y desconexión;
  - el **modelo EPANET calibrado** da el valor esperado de cada señal;
  - el diagnóstico por firmas y las estimaciones (fuga, P1) alimentan las alertas por destinatario y la **recomendación con lazo de retorno supervisado**.
- **Modelos validados:**
  - M-BOMBA con datos reales del fabricante (rodete independiente: RMSE 0,12 m, máx. 0,93 %);
  - M-HID calibrado por MQTT y validado en 4 configuraciones nuevas (RMSE ≤ 0,08 L/s y ≤ 0,05 m).
- **Maqueta digital:** jerarquía + glTF con tags, usada en el diagnóstico y en un visor en vivo.
- **Despliegue:**
  - scripts de arranque, parada, copia y restauración (probados);
  - entornos de desarrollo y producción;
  - Docker Compose **probado** en contenedores Linux ARM64: 105 pruebas dentro del contenedor, E2E 7/7, producción con TLS (`docs/evidencias/docker_linux.txt`).
- **Documentación técnica del capítulo 7** (`docs/cap7/`, PDF de 43 pp.):
  - CONOPS con OV-1, 32 requisitos con trazabilidad generada, diseño, interfaces y catálogo de tags;
  - maqueta, fichas de modelo, despliegue, V&V y sostenimiento, glosario.
- Lo anterior: 10 escenarios S00-S09, IA M0/M1/M2, motor de decisión, AquaBot, dashboard 3D, memoria del caso, normativa, economía.
- **Presentación de 5-7 minutos** (19 diapositivas de poco texto en tonos agua + 5 ocultas de anexo) con demo en vivo de 1 min 45 s; guion con la frase exacta de cada diapositiva.

## Pruebas pasadas
- **105/105 pytest** (macOS y dentro del contenedor Linux).
- **E2E 7/7** con el sistema desplegado.
- **Prueba del bróker 7/7**.
- Despliegue limpio: 101 pruebas, arranque, copia y restauración.
- Matriz: 31 de 32 requisitos cumplen y 1 queda sin verificar (otra máquina).

## Comandos
```bash
./scripts/arrancar_todo.sh                         # bróker + activo (8766) + gemelo (8765)
.venv/bin/python -m pytest                         # 105 pruebas
.venv/bin/python scripts/prueba_extremo_a_extremo.py
.venv/bin/python scripts/campana_calibracion.py    # recalibración
./scripts/parar_todo.sh
```

## Bloqueos y riesgos
- **Despliegue en otra máquina física y Docker: sin probar** (condición mínima 4).
- **Sin historial Git.**
- No tenemos la *Guía* (plantillas de los anexos 10.1, 10.2 y 10.4).
- El activo es un simulador; los únicos datos reales son los del catálogo.
- Declaración de IA, reparto, nombres y ensayo de la exposición: pendientes de las personas.

Detalle: `docs/CHECKLIST_FINAL.md` y `docs/PENDIENTES.md`.
