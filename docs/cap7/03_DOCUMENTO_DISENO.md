# 3. Arquitectura y documento de diseño

## 3.1 Objeto

Este documento describe **cómo está construido** AquaTwin Sentinel: capas, componentes, despliegue en nodos, interfaces internas y externas, flujos de ejecución, pila tecnológica y alternativas descartadas. Todo lo descrito existe en el repositorio. La tabla del § 3.11 enlaza cada componente con su código y sus pruebas, para que el diseño se pueda comprobar contra lo implementado.

## 3.2 Principios de diseño aplicados

| Principio | Cómo lo aplicamos | Dónde se comprueba |
|---|---|---|
| **Orientación a servicios** | Cada capacidad del CONOPS es un servicio con su propia interfaz HTTP. Los modelos también se ofrecen como servicio (`/api/modelos/hidraulico/estado`, `/api/modelos/bomba/{ficha}/curva`). | `api/vivo.py`, `api/main.py` |
| **Un único conector por sistema externo** | El activo solo se comunica con el gemelo a través de `ConectorMQTT`. Por esa misma conexión entran los datos y salen los comandos; ningún otro módulo abre sockets al activo. | `live/connector.py`; ACL del bróker |
| **Lago de datos antes del procesamiento** | El conector escribe cada mensaje en bruto (incluidos los inválidos) en `data/lake/raw/*.jsonl` antes de llamar al procesamiento. Así se puede reprocesar o auditar todo lo recibido. | `test_lago_guarda_en_bruto_antes_de_procesar_incluso_rechazados` |
| **Una sola fuente de verdad física** | EPANET 2.2 es el único motor hidráulico. Todo número que se muestra sale de él o de un fichero de parámetros con procedencia (clase A/B/C). | `test_frontend_no_contiene_resultados_fijos`, `test_parametro_sin_fuente_bloquea` |
| **Separación gemelo/activo** | El simulador tiene parámetros ocultos que el gemelo no puede leer: el gemelo debe calibrarse. | `test_gemelo_no_lee_la_verdad_oculta_del_activo` |
| **Seguro por defecto** | Sin acceso anónimo al bróker; mínimo privilegio por tópico; tokens por rol en la API; TLS disponible (obligatorio en producción); los secretos no están en Git. | `scripts/prueba_broker_acl.py`, `test_api_vivo_exige_roles` |
| **Fallar hacia lo seguro** | Sin datos fiables no se recomienda operar. Sin opción admisible, la respuesta es «PARADA / REVISIÓN». El activo conserva sus enclavamientos. | REQ-13, REQ-16, REQ-17 |
| **Un catálogo, muchos consumidores** | `config/catalogo_tags.yaml` alimenta al simulador, al conector, a la calidad del dato, a la maqueta, al dashboard y a la documentación. | `test_catalogo_coherente_con_sensores_virtuales` |

## 3.3 Arquitectura por capas

![Fig. 2](figuras/fig2_arquitectura.png)

*Fig. 2. Arquitectura por capas. Fuente: elaboración propia.*

| Capa | Responsabilidad | Componentes |
|---|---|---|
| Activo | Producir señales y ejecutar órdenes con sus enclavamientos | ACT |
| Integración | Transportar mensajes y peticiones de forma autenticada | BRK, CON, API |
| Datos | Conservar lo recibido (bruto e histórico) y lo decidido (auditoría) | LAG |
| Modelos | Explicar y predecir el comportamiento | HID, BOM, DIA (M1), CAL |
| Servicios | Convertir modelo + datos en información, alertas y recomendaciones | DIA (servicio), DEC, ESC, BOT |
| Presentación | Llevar el servicio al usuario | UI, MAQ |

## 3.4 Descomposición hardware / software (despliegue)

| Nodo | Hardware (prototipo) | Hardware (planta real, propuesto) | Procesos | Puertos |
|---|---|---|---|---|
| N1 Activo | Mismo PC (proceso aparte) o contenedor `activo` | PLC de la sala de bombas + pasarela MQTT (fuera del alcance) | `simulador/servicio.py` (uvicorn) | 8766 (panel local, solo en desarrollo) |
| N2 Bróker | Proceso o contenedor `broker` | Servidor en la red OT, en la DMZ industrial | `broker/broker.py` (amqtt) | 1883 (solo desarrollo, 127.0.0.1), 8883 TLS |
| N3 Gemelo | Proceso o contenedor `gemelo` | Servidor en la red IT del parque | `aquatwin.api.main` (uvicorn) + hilos del conector y del ciclo | 8765 HTTP |
| N4 Cliente | Navegador del operador | Puesto de control / tableta | Dashboard (HTML + JS) | — |

Probado en macOS 27 (Apple Silicon) con Python 3.11.5. Requisitos mínimos observados: 1 núcleo y < 400 MB de RAM para los tres procesos. Una evaluación de 14 opciones del motor de decisión tarda < 1 s.

## 3.5 Componentes

| ID | Componente | Responsabilidad | Ficheros | Requisitos |
|---|---|---|---|---|
| ACT | Activo simulado | Planta EPANET con verdad oculta; instrumentos con ruido y fallos; enclavamientos; almacenamiento local durante cortes; LWT | `simulador/` | REQ-01, 15, 16, 23, 27 |
| BRK | Bróker MQTT | Autenticación Argon2; ACL de suscripción, publicación y **entrega**; filtro de retenidos; TLS | `broker/broker.py` | REQ-01, 24 |
| CON | Conector | Suscripción, lago en bruto, entrega al procesamiento, publicación de comandos, reconexión | `live/connector.py` | REQ-01, 02, 15, 22, 23 |
| LAG | Lago e histórico | JSONL diario en bruto; SQLite con calidad; auditoría | `live/lake.py` | REQ-22, 23 |
| CAL | Calidad del dato | Validación V/Q/K; rango, obsolescencia, congelado, marca temporal, activo desconectado | `live/vqk.py`, `live/engine.py` | REQ-02, 03, 10, 17 |
| HID | Modelo hidráulico | EPANET 2.2 para cualquier configuración; calibración | `network.py`, `runner.py`, `live/hydro.py`, `scripts/campana_calibracion.py` | REQ-05, 06, 09, 20, 26, 27, 31 |
| BOM | Modelo de bomba | Curva H-Q con semejanza, validada con el catálogo | `pump_model.py` | REQ-07 |
| DIA | Diagnóstico | Residuos, EWMA, firmas de modos de fallo, estimaciones; M0/M1/M2 fuera de línea | `live/engine.py`, `detection.py` | REQ-08..12, 14, 18 |
| DEC | Motor de decisión | Enumera configuraciones, ejecuta EPANET y aplica las restricciones duras | `decision.py` | REQ-13, 14, 17 |
| API | API | REST + SSE; roles; modelos como servicio | `api/main.py`, `api/vivo.py` | REQ-04, 15, 20, 25 |
| UI | Dashboard | Pestaña En vivo, 3D, laboratorio, decisiones, normativa, AquaBot | `frontend/` | REQ-04, 28 |
| MAQ | Maqueta | Jerarquía + glTF con tags; localización en el diagnóstico | `maqueta/`, `live/maqueta.py` | REQ-12, 28 |
| ESC | Escenarios y análisis | S00-S09, verificación, sensibilidad, economía | `scenarios*.py`, `analysis.py` | REQ-19, 26 |
| BOT | AquaBot | Preguntas con cita a escenario y fichero; modo sin conexión | `aquabot.py` | REQ-21 |
| DEP | Despliegue | Docker Compose, scripts de arranque, parada, copia y restauración | `Dockerfile`, `docker-compose*.yml`, `scripts/` | REQ-29..32 |

## 3.6 Interfaces internas

| ID | Productor → consumidor | Mecanismo | Contrato |
|---|---|---|---|
| IF-I1 | CON → LAG | Llamada Python `Lago.bruto(topic, payload)` | Bytes tal cual llegan; se añade `t_recv` |
| IF-I2 | CON → CAL/DIA | `GemeloVivo.ingerir(topic, payload, t_recv, retenido)` | Mensaje V/Q/K (doc. 4) |
| IF-I3 | DIA → HID | `Hidraulica.estado(Operacion, Fisica)` | Configuración (bombas, toboganes, ramales aislados, K de las TCV) y física (rugosidad, factor de altura, presión de tobera, fuga). Devuelve 16 variables; caché por clave |
| IF-I4 | DIA → DEC | `recommend(Params, PlantState)` | Bombas disponibles, ramales aislados, sensores fiables. Devuelve la decisión y las opciones evaluadas |
| IF-I5 | DIA → MAQ | `localizar(elemento)` | Ruta en la jerarquía y tags relacionados |
| IF-I6 | HID ← calibración | Fichero `model/calibracion_activo.yaml` | Parámetros + σ del modelo + resumen de validación; recarga en caliente (`POST /api/vivo/calibracion/recargar`, ADMIN) |
| IF-I7 | API → UI | HTTP JSON + SSE `/api/vivo/stream` | Foto del gemelo cada 1 s |
| IF-I8 | Todos → configuración | `config/catalogo_tags.yaml`, `model/parametros.yaml` | Catálogo de tags; parámetros con procedencia |

## 3.7 Interfaces externas

| ID | Sistema externo | Protocolo | Especificación |
|---|---|---|---|
| IF-E1 | Activo (planta o simulador) | MQTT 3.1.1, QoS 1, TLS opcional/obligatorio | Documento 4 (tópicos, V/Q/K, comandos, seguridad, desconexión) |
| IF-E2 | Usuarios | HTTP (navegador) y API REST con token | Documento 4 § 4.7 y `/docs` (OpenAPI generado por FastAPI) |
| IF-E3 | Servicio LLM (opcional, desactivado por defecto) | HTTPS (SDK de Anthropic) | `aquabot.py`. AquaBot funciona entero sin conexión |

## 3.8 Flujos de ejecución

**F1 · Dato del activo al usuario (cada 2 s).** Ver Fig. 3.

![Fig. 3](figuras/fig3_flujo_datos.png)

*Fig. 3. Flujo de datos. Fuente: elaboración propia.*

**F2 · Lazo de retorno ante una avería.** Ver Fig. 4.

![Fig. 4](figuras/fig4_lazo_retorno.png)

*Fig. 4. Lazo de retorno supervisado. Fuente: elaboración propia.*

**F3 · Arranque.** `arrancar_todo.sh` (o `docker compose up`) levanta los procesos en orden y espera a cada puerto antes del siguiente:
1. Genera credenciales si faltan.
2. Arranca el bróker.
3. Arranca el activo, que publica «online» retenido.
4. Arranca el gemelo, que carga la calibración, conecta, recibe los estados retenidos y empieza el ciclo.

**F4 · Desconexión.** Si el activo cae, el bróker publica su testamento («offline») y el gemelo pone todas las señales en BAD y suspende las recomendaciones. Si solo se pierden mensajes, cada señal pasa a BAD por obsolescencia a los 6 s. Al reconectar, el activo vacía su búfer (las lecturas llegan con su marca temporal original y se marcan como «reenviadas») y el estado actual vuelve a GOOD.

**F5 · Recalibración.**
1. `campana_calibracion.py` manda configuraciones al activo a través de la API (rol OPERADOR).
2. Lee del histórico 30 s de cada una.
3. Ajusta los parámetros y valida con configuraciones independientes.
4. Escribe `calibracion_activo.yaml` y pide la recarga (rol ADMIN).

## 3.9 Pila tecnológica y justificación

| Elemento | Elección | Por qué |
|---|---|---|
| Motor hidráulico | EPANET 2.2 (biblioteca oficial de la EPA, incluida en WNTR 1.5.0) | Estándar abierto de redes a presión, con validación pública. Lo exige el enunciado del caso. El `.inp` se abre en la interfaz gráfica de EPANET |
| Protocolo activo-gemelo | MQTT 3.1.1 | Publicación/suscripción ligera, QoS, mensajes retenidos y testamento (LWT) nativos para detectar desconexiones. Es el que se practica en la asignatura (laboratorio MQTT/Node-RED) |
| Bróker | amqtt 0.12 (Python) | Se instala con `pip` sin privilegios en cualquier sistema. Tiene autenticación con Argon2, ACL y TLS. Su ACL estándar tenía una fuga de mensajes retenidos que corregimos (§ 3.10) |
| Cliente MQTT | paho-mqtt 2.2 | Cliente de referencia de Eclipse, con reconexión automática y cola de salida |
| Lago / histórico | JSON Lines + SQLite (modo WAL) | Sin servidor que mantener, legible y suficiente para el volumen (~13 mensajes/s). Se migra a una base de series temporales cambiando solo `lake.py` |
| API | FastAPI + uvicorn | Tipado con validación (pydantic), OpenAPI automático, SSE y `TestClient` para las pruebas |
| Frontend | HTML + JS sin compilación, Three.js r170, Chart.js 4 | Sin cadena de compilación (no había Node en la máquina): se abre y se modifica directamente |
| Maqueta | glTF 2.0 (trimesh) | Formato estándar abierto (Khronos). Admite `extras` por nodo para enlazar con los tags |
| Despliegue | Docker Compose (+ scripts sin contenedores) | Un fichero levanta todo; los scripts permiten la demo en una máquina sin Docker |
| Pruebas | pytest + prueba E2E + matrices generadas | Cada requisito tiene su verificación ejecutable |

## 3.10 Alternativas descartadas

| Decisión | Alternativa | Motivo del descarte |
|---|---|---|
| MQTT | OPC UA | Más adecuado para una planta real con PLC (modelo de información rico), pero más pesado de montar y probar. Lo proponemos para la pasarela real: el conector se cambiaría sin tocar el resto |
| MQTT | HTTP *polling* del gemelo al activo | Sin LWT ni QoS; la desconexión solo se detecta por tiempo de espera; más latencia |
| amqtt | Mosquitto / EMQX | No estaban instalados y requieren privilegios o Docker en la máquina de desarrollo. En producción, Mosquitto sería preferible (más maduro). Comprobamos que la ACL de amqtt tenía una fuga de retenidos y la parcheamos (`AclEstricta`, `BrokerSeguro`) |
| Simulador propio con EPANET | Datos grabados reproducidos en bucle | No permitiría el lazo de retorno ni provocar fallos en directo |
| Simulador con los mismos parámetros que el gemelo | — | La validación sería circular. Por eso tiene una **verdad oculta** |
| SQLite | InfluxDB / TimescaleDB | Un servidor más que mantener para ~1 millón de lecturas al día; no aporta nada a esta escala |
| Gemelo autónomo | Actuación automática sin confirmación | Atracciones con personas; sin validación de campo ni análisis de seguridad funcional (CONOPS § 1.7) |
| Aprendizaje automático puro (M2) como detector principal | — | El residuo físico (M1) supera a M2 (F1 0,975 frente a 0,893) y además explica la causa. M2 queda como comparación |
| FMU (FMI) para encapsular modelos | Servicio HTTP | Ningún consumidor necesita co-simulación. Un servicio con API cumple la reutilización y lo puede usar cualquier lenguaje |

## 3.11 Correspondencia diseño ↔ implementación

| Componente | Código | Pruebas principales |
|---|---|---|
| ACT | `simulador/planta.py`, `simulador/servicio.py` | `test_enclavamientos_del_activo`, E2E-02 |
| BRK | `broker/broker.py` | `scripts/prueba_broker_acl.py` (7/7 OK) |
| CON | `backend/app/aquatwin/live/connector.py` | E2E-01..05 |
| LAG | `live/lake.py` | `test_lago_guarda_en_bruto…`, `test_dato_reenviado…` |
| CAL | `live/vqk.py`, `live/engine.py` (`ingerir`, `_calidad_vigente`) | `test_calidad_fuera_de_rango_y_dato_obsoleto` |
| HID | `network.py`, `runner.py`, `live/hydro.py` | `test_caso_base…`, `test_m_hid_calibrado…` |
| BOM | `pump_model.py` | `test_m_bomba_validada…` |
| DIA | `live/engine.py`, `detection.py` | `test_fuga_ramal_A…`, `test_operacion_normal_sin_falsas_alarmas` |
| DEC | `decision.py` | `test_nunca_elige_inviable…` |
| API | `api/main.py`, `api/vivo.py` | `test_api_vivo_exige_roles`, `test_simulate_*` |
| UI | `frontend/index.html`, `src/app.js`, `src/vivo.js`, `src/scene3d.js` | `test_frontend_*`, capturas |
| MAQ | `maqueta/`, `live/maqueta.py`, `frontend/maqueta.html` | `test_maqueta_glb_ids_y_tags_coinciden` |
| DEP | `Dockerfile`, `docker-compose*.yml`, `scripts/*.sh` | `docs/evidencias/*` |

## 3.12 Riesgos técnicos y mitigación

| Riesgo | Mitigación |
|---|---|
| Modelo calibrado solo contra el simulador | Validación con configuraciones independientes. Campaña de calibración reutilizable con datos de campo (documento 6) |
| Bróker en Python con poca madurez | Mosquitto en producción; la prueba de ACL se repite en cada despliegue |
| Reloj desincronizado entre activo y gemelo | Marca temporal en origen; regla de desfase; NTP en producción (documento 4) |
| Ciclo del gemelo lento con muchas configuraciones | Caché de estados EPANET por configuración (~10 ms por cálculo sin caché) |
