# Pendientes (no completados o que requieren a las personas)

Actualizado el 01/12/2026, tras contrastar la entrega con la **rúbrica oficial** (`Rubrica_proyecto_gemelo_digital_UIE.pdf`).

| # | Pendiente | Criterio de la rúbrica | Responsable | Bloquea |
|---|---|---|---|---|
| 1 | **Probar el despliegue en otro ordenador**: clonar, `QUICKSTART.md`, `./scripts/arrancar_todo.sh`, `pytest` y la E2E. Anotar SO, fecha y resultado en `docs/evidencias/despliegue_otra_maquina.txt` y cambiar REQ-32 de `PENDIENTE-OTRA-MAQUINA` a esa evidencia en `docs/cap7/requisitos.yaml` | Condición mínima 4; A7 | [Integrante 2] | **Sí** (si falta, A7 y criterios relacionados no pasan de Suficiente) |
| 2 | **Subir el repositorio Git** (ya inicializado, con commits desde el 01/12/2026) a GitHub o al repositorio del curso. Al subirlo a GitHub, la integración continua (`.github/workflows/ci.yml`) prueba el sistema en **otra máquina Linux** en cada push: guardad el enlace a la ejecución verde como evidencia de REQ-32 | A7, condición 4 | Ambos | Recomendado |
| 3 | ~~Construir y arrancar con Docker~~ **Hecho el 01/12/2026** (Linux ARM64, desarrollo y producción con TLS; `docs/evidencias/docker_linux.txt`) | A7 | — | — |
| 4 | **Conseguir la Guía para la construcción de un gemelo digital** (capítulo 7; anexos 10.1, 10.2 y 10.4) y adaptar las fichas REQ, las fichas de interfaz, la estructura del documento y la escala de madurez 0-5 si difieren de las nuestras | A2, A4, A9, B4 | Ambos | No, pero puede afectar a la nota |
| 5 | **Contrastar el CONOPS con alguien ajeno** (plantilla en `docs/cap7/01_CONOPS.md` § 1.10) | A1 (Sobresaliente) | Ambos | No |
| 6 | Pasar `docs/PROCEDENCIA_IA.md` a la plantilla oficial de declaración responsable y firmarla | Contrato, AE03 | Ambos | **Sí** |
| 7 | Rellenar `docs/REPARTO_TAREAS.md` con lo que cada uno ha hecho y revisado de verdad, y decir en la exposición la aportación de cada uno | B3, contrato | Ambos | **Sí** |
| 8 | Poner nombres reales (hoy `[Integrante 1]`, `[Integrante 2]`) en la documentación, la memoria y la presentación | A9, B5 | Ambos | **Sí** |
| 9 | **Ensayar la exposición de 15 minutos con cronómetro y la demo en vivo** (`presentation/GUION_ORAL.md`, `DEMO_EN_DIRECTO.md`); preparar `docs/GUIA_DEFENSA.md` | B1-B3 | Ambos | **Sí** |
| 10 | Revisar en PowerPoint/Keynote el PPTX (no se ha podido renderizar en el equipo de desarrollo) | B5 | Ambos | No |
| 11 | Confirmar la versión vigente del Decreto 119/2019 (consolidado del DOG) | — | Ambos | No |
| 12 | Si se quiere un LLM real en AquaBot: credencial autorizada y `AQUABOT_LLM=1` | — | Ambos | No |
| 13 | Datos reales de una instalación para calibrar M-HID (ver `docs/CALIBRACION_PENDIENTE.md`) | A6 (validación con datos reales del sistema) | Fuera del alcance | No |
| 14 | Presupuestos reales para la economía | — | Fuera del alcance | No |
