# Informe de pruebas

**Fecha de realización:** diciembre de 2026 · **Entorno:** macOS 27 arm64, Python 3.11.5, WNTR 1.5.0 (libepanet 2.2.0), amqtt 0.12.2, paho-mqtt 2.2.0, pytest, Playwright Chromium.

## 1. Pruebas automáticas (pytest)

**Resultado: 105 pruebas, 105 pasadas, 0 fallidas (≈ 25 s).** Comando: `.venv/bin/python -m pytest --junitxml=docs/evidencias/pytest.xml`. Log: `docs/evidencias/pytest_log.txt`.

| Fichero | Qué prueba | Nº |
|---|---|---|
| `tests/test_hydraulics.py` | Conversiones, fricción, emisor y orificio, rendimiento; el .inp se abre; caso base; sin «agua mágica»; EPS; continuidad y energía; punto sobre la curva; fuga; variador; regresión | 16 |
| `tests/test_scenarios.py` | Ficha, KPI y explicación de S00-S09; reproducibilidad; un fallo no queda puesto; S03 frente a S02; recirculación | 24 |
| `tests/test_provenance.py` | Procedencia de cada parámetro; curva Lowara frente a la gráfica; normativa | 9 |
| `tests/test_recommendations.py` | Motor de decisión (nunca inviable; parar si no hay solución o falla un sensor); calidad del agua; IA sin fuga de información; AquaBot | 14 |
| `tests/test_api.py` | API: salud, IDs, simulación, entradas inválidas, frontend sin cifras fijas | 13 |
| `tests/test_report.py` | Informes | 3 |
| `tests/test_vivo.py` | V/Q/K; lago en bruto antes de procesar; calidad (rango, obsolescencia, congelado, desconexión); dato reenviado sin pisar el actual; operación normal sin alarmas; **fuga diagnosticada y estimada**; **disparo de P1 → recomendación → el activo la ejecuta**; enclavamientos; calidad del agua → responsable; el gemelo no lee la verdad oculta; roles de la API; catálogo coherente; maqueta glTF ↔ tags; **M-BOMBA validada con el catálogo**; **M-HID validada en configuraciones independientes**; transmisor en cero de escala; recomendación vigente; AquaBot en vivo; EPANET con varios hilos; detección con el transmisor congelado en cero | 22 |
| `tests/test_trazabilidad.py` (**nuevo**) | 20-40 requisitos con ID, prioridad y método; cada uno con capacidad y componente; sin huérfanos; toda prueba referenciada existe | 4 |

## 2. Prueba de extremo a extremo con el sistema desplegado

`scripts/prueba_extremo_a_extremo.py` (bróker + activo + gemelo en marcha). **7/7 casos superados** (`docs/evidencias/e2e_resultados.json`):

| Caso | Resultado medido |
|---|---|
| E2E-01 operación normal | 59 muestras, 0 con alarma |
| E2E-02 disparo de P1 | Alerta en 4 s; recomendación (P2 + A + B reequilibrado) en < 1 s; aplicada por el OPERADOR y ejecutada por el activo; caudales A 28,2 y B 24,6 L/s; rearme sin confirmación en campo → RECHAZADO |
| E2E-03 fuga de 20 cm² en el ramal A | Diagnóstico en ~9-10 s; fuga estimada 22,8 L/s (real 22,8); ruta en la maqueta → RAMAL-A; aislamiento aplicado |
| E2E-04 FT-B congelado | Detectado (motivo y alerta) en ~30 s (15 lecturas iguales × 2 s) |
| E2E-05 corte de comunicaciones | Detección en 0,5-2,1 s según la ejecución (testamento MQTT); recomendaciones suspendidas; recuperación en ~3 s; lecturas reenviadas en el histórico |
| E2E-06 seguridad de la API | Sin token → 401; LECTOR → 403 |
| E2E-07 cloro bajo | Alerta al responsable de calidad en ~80 s (decaimiento acelerado del simulador) |

**Estabilidad** (`scripts/prueba_estabilidad.py`, `docs/evidencias/estabilidad.json`): 10 minutos de operación normal, 296 muestras, **0 con alarma**, 0 mensajes perdidos, edad máxima de un dato 2,0 s.

## 3. Seguridad del bróker

`scripts/prueba_broker_acl.py`: **7/7** (anónimo y contraseña errónea rechazados; TLS; mínimo privilegio en publicación; la cuenta del activo no lee el espacio de tópicos). **Hallazgo:** con la ACL estándar de amqtt 0.12.2, un cliente con la suscripción denegada recibía los mensajes **retenidos**. Lo corregimos con un filtro de entrega y otro de retenidos y repetimos la prueba (`docs/evidencias/prueba_broker_acl.txt`).

## 4. Despliegue limpio, copia y restauración

`scripts/prueba_despliegue_limpio.sh`:
- copia sin entorno, sin datos y sin secretos;
- entorno virtual nuevo e instalación desde `requirements.lock`;
- **101 pruebas pasaron en la instalación limpia del 30/11**; la suite actual contiene 105;
- arranque en puertos alternativos: activo online, 27 tags, modelo calibrado, diagnóstico normal;
- copia de seguridad con SHA-256 y restauración: 150 lecturas restauradas.

Evidencias: `despliegue_limpio.txt` y `copia_restauracion.txt`. Se hizo en el mismo equipo, lo que es suficiente según el criterio del profesor del 02/12/2026 (REQ-32).

## 5. Interfaz

- `scripts/capture_screens.py`: 11 capturas de las 8 pestañas de análisis y 0 errores de JavaScript.
- `scripts/capturar_vivo.py`: 5 capturas del gemelo en vivo, de la maqueta y del panel del activo; 0 errores de JavaScript (`assets/capturas/registro_capturas_vivo.json`).

## 6. Matriz de verificación

Generada desde estos resultados: **32 de 32 requisitos cumplen**. Ver `docs/cap7/08b_MATRIZ_VERIFICACION.md`.

## 8. Contenedores Linux (Docker) — 01/12/2026

Docker Desktop, contenedores **Linux ARM64** (python:3.11-slim), en la misma máquina física (`docs/evidencias/docker_linux.txt`):
- la imagen se construye;
- **106 pruebas pasaron dentro del contenedor** con un usuario sin privilegios en la ejecución registrada del 08/12; la suite actual contiene 105;
- `docker compose up -d`: bróker sano, activo en línea, gemelo conectado;
- contra los contenedores, **seguridad del bróker 7/7 y E2E 7/7** (`e2e_resultados_docker.json`);
- en producción (`docker-compose.prod.yml`): MQTT con TLS entre contenedores, lectura de la API con token (401 sin él), sin 1883 ni panel del activo expuestos.

Llevarlo a Linux destapó cinco fallos reales, todos corregidos y descritos en `docs/REGISTRO_EJECUCION.md` (pasos 30-34). El más grave: **una carrera entre hilos en EPANET** podía abortar el gemelo en plena demo. Sin el cerrojo, 1 de 3 ejecuciones completas abortaba; con él, 3 de 3 sin fallos.

## 9. Revisión de código del 01/12/2026

| Fallo | Efecto | Corrección | Prueba (comprobado que falla sin la corrección) |
|---|---|---|---|
| Transmisor en su mínimo de escala marcado como «posible congelado» | Falsas alertas a mantenimiento con un tobogán cerrado o una bomba parada | Se excluye el mínimo de escala | `test_transmisor_en_cero_de_escala_no_se_marca_congelado` |
| Recomendación aplicada que se volvía a proponer | El operador vería otra vez «Aplicar» con la configuración ya aplicada | Estado «vigente» | `test_recomendacion_aplicada_no_se_vuelve_a_proponer` |
| Llamadas simultáneas a EPANET | Abortos del proceso (Linux) | Cerrojo en `runner.run` | Ejecuciones completas en Linux (ver § 8) |
| `run_validation.py` con un import local | El lote completo no terminaba | Eliminado | Regeneración completa: exit 0 en 166 s, resultados idénticos salvo fechas |

**Reproducibilidad:** tras regenerar todo desde cero, `git diff` muestra que solo cambian fechas e identificador de commit; ninguna cifra cambia.

## 7. Limitaciones de las pruebas

- No hay datos reales de la instalación: el activo es un simulador y los únicos datos reales son los del catálogo del fabricante.
- Otra máquina: el run histórico de integración continua de GitHub (Ubuntu x86-64) pasó 106 pruebas, la E2E 7/7 y la seguridad del bróker 7/7; también completó la copia, restauración y Docker (https://github.com/AlejandroVarela05/AquaTwin-Sentinel/actions/runs/48093589279; `docs/evidencias/ci_github.txt`). La suite actual contiene 105 pruebas.
- No se ha probado en Windows.
- No hay pruebas de carga.
- Los tiempos de la E2E dependen del periodo de 2 s y de las constantes aceleradas del simulador.
