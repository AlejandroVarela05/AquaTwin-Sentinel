# Resumen de entrega

**Autores:** Alejandro Varela García y Nicolás Bentosinos Bouchot · **Fecha de realización:** diciembre de 2026

## Qué se ha construido

- **Gemelo en vivo.**
  - Un activo simulado (EPANET, parámetros ocultos, error de los instrumentos y enclavamientos) publica 27 señales V/Q/K cada 2 s por **MQTT**, a través de un bróker con contraseñas Argon2, permisos por tópico (ACL) y cifrado TLS.
  - Un **conector único** guarda cada mensaje en el **lago de datos** y después lo procesa.
  - La calidad de cada dato se evalúa según su rango, su antigüedad, si está congelado y si el equipo se ha desconectado.
  - El **modelo EPANET calibrado** da el valor esperado de cada señal.
  - El diagnóstico por firmas y las estimaciones (caudal de fuga, pérdida de altura de P1) alimentan las alertas, dirigidas a cada destinatario, y la **recomendación con lazo de retorno supervisado**.
- **Modelos validados.**
  - M-BOMBA, con datos reales del fabricante (rodete independiente): RMSE de 0,12 m y error máximo del 0,93 %.
  - M-HID, calibrado a través de MQTT y validado en 4 configuraciones nuevas: RMSE ≤ 0,08 L/s y ≤ 0,05 m.
- **Maqueta digital.** Jerarquía de la instalación y modelo glTF enlazados con los tags, que se usan en el diagnóstico y en un visor en vivo.
- **Despliegue.**
  - Scripts de arranque, parada, copia y restauración, todos probados.
  - Entornos de desarrollo y producción separados.
  - Docker Compose **probado** en contenedores Linux ARM64: pruebas dentro del contenedor, E2E 7/7 y producción con TLS (`docs/evidencias/docker_linux.txt`).
- **Documentación técnica del capítulo 7** (`docs/cap7/` y su PDF): concepto de operación con OV-1, 32 requisitos con trazabilidad generada, diseño, interfaces y catálogo de tags, maqueta, fichas de los modelos, despliegue, verificación y sostenimiento, y glosario.
- **Análisis del caso:** 10 escenarios (S00-S09), comparación de detectores M0/M1/M2, motor de decisión, AquaBot, panel de control con el parque en 3D, memoria, normativa y economía.
- **Material visual disponible:** capturas de la aplicación en `assets/capturas/` y GIF del escenario S03 en `assets/demo_S03.gif`.

## Pruebas superadas

- **105/105 pruebas automáticas** (pytest).
- **E2E 7/7** con el sistema desplegado.
- **Prueba de seguridad del bróker 7/7**.
- Estabilidad: 10 minutos de operación normal sin ninguna alarma.
- Instalación limpia desde cero: pruebas, arranque, copia y restauración.
- **Otra máquina:** en la ejecución histórica de integración continua registrada en `docs/evidencias/ci_github.txt` pasaron 106 pruebas, la E2E 7/7 y la seguridad del bróker 7/7; también se completaron la copia, la restauración y la imagen Docker. La suite actual tiene 105 pruebas.
- Matriz de verificación: **32 de 32 requisitos cumplen**.

## Comandos

```bash
./scripts/arrancar_todo.sh                         # bróker + activo (8766) + gemelo (8765)
.venv/bin/python -m pytest                         # 105 pruebas
.venv/bin/python scripts/prueba_extremo_a_extremo.py
.venv/bin/python scripts/campana_calibracion.py    # recalibración
./scripts/parar_todo.sh
```

## Alcance y límites

- El activo es un simulador; los únicos datos reales son los del catálogo del fabricante de las bombas.
- Según el criterio del profesor (02/12/2026), basta con que el sistema funcione en nuestro equipo.
- El resto de limitaciones están detalladas en `docs/LIMITACIONES.md`.
