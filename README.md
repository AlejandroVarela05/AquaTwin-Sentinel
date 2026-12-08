# AquaTwin Sentinel

Gemelo digital **académico** de la zona de tres toboganes de un parque acuático **ficticio** en Galicia:
- un **activo simulado** publica sus señales por **MQTT** (valor, calidad, marca temporal) a un gemelo que las guarda en un lago de datos;
- el gemelo las compara con **EPANET 2.2 calibrado**, diagnostica fallos y propone la configuración segura, que un operador puede aplicar de vuelta en el activo;
- además: diez escenarios reproducibles, IA comparada, AquaBot, dashboard con el parque en 3D y maqueta glTF.

> Prototipo de la asignatura «Empresa Inteligente y Gemelos Digitales» (AE03/AE04). No es un proyecto visado, ni una autorización sanitaria, ni una certificación. «Cumple criterios del caso» no autoriza abrir ninguna atracción.

## Respuesta corta
**Sí, con condiciones.** Si la bomba principal P1 falla, la reserva P2 solo sostiene dos toboganes (A+B con válvulas reequilibradas, 77,8 % de disponibilidad frente a 38,9 % sin respuesta); una fuga en un ramal afecta a todos y debe aislarse; la detección por residuos físicos supera a las reglas de umbral (F1 0,975 frente a 0,414, datos sintéticos). Lo primero que haríamos: medir caudal por ramal. Detalle en `reports/MEMORIA_FINAL.pdf`.

## Arranque rápido
Ver `QUICKSTART.md`. En resumen:
```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.lock && .venv/bin/pip install -e .
.venv/bin/python scripts/run_validation.py      # regenera modelo, escenarios, IA y análisis (~3 min)
.venv/bin/python -m pytest                      # 106 pruebas
./scripts/arrancar_todo.sh                      # bróker + activo simulado (8766) + gemelo en vivo (8765)
./scripts/parar_todo.sh
```

## Mapa del repositorio
| Carpeta | Contenido |
|---|---|
| `docs/cap7/` | **Documentación técnica del capítulo 7** (CONOPS, requisitos, diseño, interfaces, maqueta, modelos, despliegue, V&V); PDF en `reports/DOCUMENTACION_TECNICA.pdf` |
| `simulador/`, `broker/` | Activo simulado (verdad oculta, instrumentos, enclavamientos, panel) y bróker MQTT seguro |
| `maqueta/` | Jerarquía y modelo glTF enlazados con los tags |
| `model/` | Parámetros con procedencia, generador y `.inp` de EPANET 2.2, calibración vigente |
| `backend/app/aquatwin/` | Motor: red, ejecución EPANET, escenarios, sensores, IA, decisión, AquaBot, API FastAPI |
| `frontend/` | Dashboard (8 pestañas) y parque 3D (Three.js) |
| `results/` | Resultados de S00-S09, análisis y `manifest.json` |
| `ai/` | Experimento de IA, métricas y comparativa razonada |
| `research/`, `legal/`, `engineering/` | Fuentes, fichas, normativa, memoria de cálculo, AMFE y P&ID |
| `reports/` | Memoria, resumen ejecutivo e informe de decisiones (PDF + MD), generados desde los resultados |
| `presentation/` | PPTX editable, guion para dos personas y demo |
| `docs/` | Decisiones, limitaciones, registro de ejecución, informe de pruebas, declaración de IA, reparto de tareas y guías |
| `tests/` | 106 pruebas automáticas (+ E2E en `scripts/prueba_extremo_a_extremo.py`) |

## Clases de datos
A = real documentado (con fuente y página) · B = derivado reproducible · C = hipótesis o sintético. Todo parámetro sin procedencia bloquea la generación del modelo.

## Autores
Alejandro Varela García y Nicolás Bentosinos Bouchot. Declaración de uso de IA en `docs/PROCEDENCIA_IA.md` y reparto de tareas en `docs/REPARTO_TAREAS.md`.

## Despliegue
Probado en local, en una instalación limpia desde cero, con Docker Compose en contenedores Linux ARM64 y en otra máquina mediante la integración continua de GitHub (pruebas, E2E, seguridad del bróker, copia y restauración, e imagen Docker en Ubuntu x86-64; `docs/evidencias/ci_github.txt`). Detalle en `docs/cap7/07_DESPLIEGUE_Y_OPERACION.md`.
