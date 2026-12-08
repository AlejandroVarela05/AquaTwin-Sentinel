# 3. Arquitectura y documento de diseño

## 3.1 Objeto

El concepto de operación explica para qué sirve el gemelo. Este documento, en cambio, describe **cómo está construido** AquaTwin Sentinel. Recorre su organización en capas, sus componentes, los equipos en los que se ejecuta, la forma en que se comunican las piezas entre sí y con el exterior, los flujos de funcionamiento, las tecnologías elegidas y las alternativas que descartamos.

Todo lo descrito existe realmente en el repositorio del proyecto. Para que cualquiera pueda comprobarlo, la tabla del § 3.11 enlaza cada componente con su código y con las pruebas que lo verifican.

## 3.2 Principios de diseño aplicados

Antes de construir, fijamos una serie de principios. Son reglas generales que guían todas las decisiones posteriores y que, además, se pueden comprobar en el código:

| Principio | Qué significa y cómo lo aplicamos | Dónde se comprueba |
|---|---|---|
| **Orientación a servicios** | Cada capacidad del concepto de operación se ofrece como un servicio independiente, accesible mediante una dirección web (interfaz HTTP). También los modelos se ofrecen así (`/api/modelos/hidraulico/estado`, `/api/modelos/bomba/{ficha}/curva`), de modo que otro programa podría reutilizarlos | `api/vivo.py`, `api/main.py` |
| **Un único conector por sistema externo** | La planta solo se comunica con el gemelo a través de una pieza, `ConectorMQTT`. Por esa misma conexión entran los datos y salen las órdenes; ningún otro módulo abre conexiones directas con la planta. Así, si mañana cambiara el protocolo, solo habría que tocar esta pieza | `live/connector.py`; permisos del bróker |
| **Lago de datos antes del procesamiento** | El conector guarda cada mensaje tal como llega (incluidos los que luego se rechazan) en `data/lake/raw/*.jsonl` antes de procesarlo. De este modo, todo lo recibido se puede volver a analizar o auditar | `test_lago_guarda_en_bruto_antes_de_procesar_incluso_rechazados` |
| **Una sola fuente de verdad física** | EPANET 2.2 es el único motor de cálculo hidráulico. Por tanto, todo número que se muestra sale de él o de un fichero de parámetros con su procedencia (clase A, B o C) | `test_frontend_no_contiene_resultados_fijos`, `test_parametro_sin_fuente_bloquea` |
| **Separación gemelo/planta** | La planta simulada tiene unos parámetros ocultos que el gemelo no puede leer. En consecuencia, el gemelo está obligado a calibrarse con los datos que recibe, igual que ocurriría con una planta real | `test_gemelo_no_lee_la_verdad_oculta_del_activo` |
| **Seguro por defecto** | El bróker no admite usuarios anónimos, cada usuario solo accede a lo imprescindible (mínimo privilegio), la API exige una clave según el rol, el cifrado TLS está disponible (y es obligatorio en producción) y las contraseñas nunca se guardan en Git | `scripts/prueba_broker_acl.py`, `test_api_vivo_exige_roles` |
| **Fallar hacia lo seguro** | Si no hay datos fiables, no se recomienda operar; si ninguna opción es admisible, la respuesta es «PARADA / REVISIÓN». Además, la planta conserva sus propios enclavamientos de seguridad | REQ-13, REQ-16, REQ-17 |
| **Un catálogo, muchos consumidores** | Un único fichero, `config/catalogo_tags.yaml`, describe las 27 señales. De él beben el simulador, el conector, la calidad del dato, la maqueta, el panel y la documentación, lo que evita incoherencias | `test_catalogo_coherente_con_sensores_virtuales` |

## 3.3 Arquitectura por capas

Organizar el sistema en **capas** significa agrupar las piezas según su función, de forma que cada capa solo se relacione con las contiguas. La ventaja es que se puede cambiar una capa (por ejemplo, la presentación) sin afectar a las demás.

![Fig. 2](figuras/fig2_arquitectura.png)

*Fig. 2. Arquitectura por capas. Fuente: elaboración propia.*

| Capa | Responsabilidad | Componentes |
|---|---|---|
| Activo | Producir las señales y ejecutar las órdenes respetando sus protecciones | ACT |
| Integración | Transportar los mensajes y las peticiones, comprobando quién los envía | BRK, CON, API |
| Datos | Conservar lo recibido (en bruto y procesado) y lo decidido (auditoría) | LAG |
| Modelos | Explicar y predecir el comportamiento de la instalación | HID, BOM, DIA (M1), CAL |
| Servicios | Convertir modelo + datos en información, alertas y recomendaciones | DIA (servicio), DEC, ESC, BOT |
| Presentación | Llevar el servicio al usuario | UI, MAQ |

## 3.4 Descomposición hardware / software (despliegue)

La siguiente tabla indica en qué equipo («nodo») se ejecuta cada parte, tanto en el prototipo como en una futura instalación real. Conviene aclarar algunos términos:
- un **PLC** es el autómata programable que controla la maquinaria de una planta;
- la **red OT** (tecnología de operación) es la red de las máquinas, y la **red IT** (tecnología de la información), la de los ordenadores de oficina;
- la **DMZ industrial** es una zona intermedia y protegida entre ambas.

| Nodo | Hardware (prototipo) | Hardware (planta real, propuesto) | Procesos | Puertos |
|---|---|---|---|---|
| N1 Activo | Mismo ordenador (proceso aparte) o contenedor `activo` | PLC de la sala de bombas + pasarela MQTT (fuera del alcance) | `simulador/servicio.py` (uvicorn) | 8766 (panel local, solo en desarrollo) |
| N2 Bróker | Proceso o contenedor `broker` | Servidor en la red OT, dentro de la DMZ industrial | `broker/broker.py` (amqtt) | 1883 (solo desarrollo, en el propio equipo), 8883 con TLS |
| N3 Gemelo | Proceso o contenedor `gemelo` | Servidor en la red IT del parque | `aquatwin.api.main` (uvicorn) + hilos del conector y del ciclo | 8765 HTTP |
| N4 Cliente | Navegador del operador | Puesto de control o tableta | Panel (HTML + JS) | — |

Lo hemos probado en macOS 27 (procesador Apple Silicon) con Python 3.11.5. Los recursos que necesita son modestos: 1 núcleo de procesador y menos de 400 MB de memoria para los tres procesos. Asimismo, el motor de decisión evalúa 14 opciones en menos de 1 segundo.

## 3.5 Componentes

Cada componente es una pieza de software con una responsabilidad concreta. Usamos códigos de tres letras para referirnos a ellos en los requisitos y en las matrices:

| ID | Componente | Qué hace | Ficheros | Requisitos |
|---|---|---|---|---|
| ACT | Planta simulada | Calcula la planta con EPANET y sus parámetros ocultos; imita instrumentos con ruido y fallos; aplica enclavamientos; guarda los datos durante un corte; publica su «testamento» si se desconecta | `simulador/` | REQ-01, 15, 16, 23, 27 |
| BRK | Bróker MQTT | Reparte los mensajes. Comprueba usuarios y contraseñas (cifradas con Argon2), aplica permisos por tema de suscripción, publicación y **entrega**, filtra los mensajes retenidos y ofrece cifrado TLS | `broker/broker.py` | REQ-01, 24 |
| CON | Conector | Se suscribe a los datos, los guarda en bruto, los pasa al procesamiento, envía las órdenes y se reconecta solo si se cae la conexión | `live/connector.py` | REQ-01, 02, 15, 22, 23 |
| LAG | Lago e histórico | Guarda un fichero diario en bruto, un histórico con la calidad de cada dato (base de datos SQLite) y un registro de auditoría | `live/lake.py` | REQ-22, 23 |
| CAL | Calidad del dato | Comprueba el formato de cada mensaje y si el valor es fiable: rango, antigüedad, lectura congelada, hora y desconexión de la planta | `live/vqk.py`, `live/engine.py` | REQ-02, 03, 10, 17 |
| HID | Modelo hidráulico | Calcula con EPANET 2.2 cualquier configuración de la instalación; se calibra con los datos | `network.py`, `runner.py`, `live/hydro.py`, `scripts/campana_calibracion.py` | REQ-05, 06, 09, 20, 26, 27, 31 |
| BOM | Modelo de bomba | Representa la curva altura-caudal de las bombas con leyes de semejanza, validada con el catálogo | `pump_model.py` | REQ-07 |
| DIA | Diagnóstico | Calcula los residuos, los suaviza (EWMA), compara con las «firmas» de cada fallo y hace estimaciones; incluye además los detectores M0/M1/M2 de los experimentos | `live/engine.py`, `detection.py` | REQ-08..12, 14, 18 |
| DEC | Motor de decisión | Prueba configuraciones, ejecuta EPANET en cada una y aplica las restricciones de seguridad | `decision.py` | REQ-13, 14, 17 |
| API | API | Ofrece los datos y servicios por la web (REST), envía la foto del gemelo en directo (SSE), controla los roles y expone los modelos como servicio | `api/main.py`, `api/vivo.py` | REQ-04, 15, 20, 25 |
| UI | Panel | Pestaña «En vivo», escena 3D, laboratorio, decisiones, normativa y AquaBot | `frontend/` | REQ-04, 28 |
| MAQ | Maqueta | Estructura jerárquica y modelo 3D (glTF) con sus señales; localiza en ella el elemento averiado | `maqueta/`, `live/maqueta.py` | REQ-12, 28 |
| ESC | Escenarios y análisis | Escenarios S00-S09, verificación, sensibilidad y economía | `scenarios*.py`, `analysis.py` | REQ-19, 26 |
| BOT | AquaBot | Responde preguntas citando el escenario y el fichero; funciona sin conexión | `aquabot.py` | REQ-21 |
| DEP | Despliegue | Contenedores (Docker Compose) y guiones de arranque, parada, copia de seguridad y restauración | `Dockerfile`, `docker-compose*.yml`, `scripts/` | REQ-29..32 |

## 3.6 Interfaces internas

Una **interfaz** es el «contrato» que define cómo se comunican dos piezas: qué se envía, en qué formato y qué se devuelve. Las internas conectan componentes del propio gemelo:

| ID | Quién envía → quién recibe | Mecanismo | Qué se intercambia |
|---|---|---|---|
| IF-I1 | CON → LAG | Llamada `Lago.bruto(topic, payload)` | El mensaje tal cual llega, más la hora de recepción |
| IF-I2 | CON → CAL/DIA | `GemeloVivo.ingerir(topic, payload, t_recv, retenido)` | Mensaje con valor, calidad, clave y hora (documento 4) |
| IF-I3 | DIA → HID | `Hidraulica.estado(Operacion, Fisica)` | La configuración (bombas, toboganes, ramales aislados, ajuste de válvulas) y la física (rugosidad, factor de altura, presión de tobera, fuga). Devuelve 16 variables y guarda en memoria los resultados ya calculados (caché) |
| IF-I4 | DIA → DEC | `recommend(Params, PlantState)` | Bombas disponibles, ramales aislados y sensores fiables. Devuelve la decisión y todas las opciones evaluadas |
| IF-I5 | DIA → MAQ | `localizar(elemento)` | La ruta del elemento en la jerarquía y sus señales relacionadas |
| IF-I6 | Calibración → HID | Fichero `model/calibracion_activo.yaml` | Parámetros, incertidumbre del modelo y resumen de la validación; se recarga sin reiniciar (`POST /api/vivo/calibracion/recargar`, rol ADMIN) |
| IF-I7 | API → UI | Peticiones web (JSON) y SSE `/api/vivo/stream` | Una «foto» completa del gemelo cada segundo |
| IF-I8 | Todos → configuración | `config/catalogo_tags.yaml`, `model/parametros.yaml` | Catálogo de señales y parámetros con procedencia |

## 3.7 Interfaces externas

Las externas conectan el gemelo con el exterior:

| ID | Sistema externo | Protocolo | Especificación |
|---|---|---|---|
| IF-E1 | Planta (real o simulada) | MQTT 3.1.1, entrega garantizada al menos una vez (QoS 1), cifrado TLS opcional u obligatorio | Documento 4 (temas, formato de mensajes, órdenes, seguridad, desconexión) |
| IF-E2 | Usuarios | Navegador web y API con clave | Documento 4 § 4.3 y la documentación automática en `/docs` (OpenAPI) |
| IF-E3 | Servicio de modelo de lenguaje (opcional y desactivado por defecto) | HTTPS | `aquabot.py`; AquaBot funciona entero sin conexión |

## 3.8 Flujos de ejecución

Un **flujo de ejecución** describe paso a paso qué ocurre, y en qué orden, ante una situación concreta.

**F1 · Del dato de la planta al usuario (cada 2 s).** La planta publica una medida; el bróker la entrega al conector; el conector la guarda en bruto y la pasa al gemelo; este evalúa su calidad, la compara con EPANET y actualiza la foto que ve el operador.

![Fig. 3](figuras/fig3_flujo_datos.png)

*Fig. 3. Flujo de datos. Fuente: elaboración propia.*

**F2 · Lazo de retorno ante una avería.** Salta la protección de P1; el gemelo avisa y pide al motor de decisión la mejor opción; el operador la confirma; la orden viaja a la planta, que comprueba sus protecciones y la ejecuta.

![Fig. 4](figuras/fig4_lazo_retorno.png)

*Fig. 4. Lazo de retorno supervisado. Fuente: elaboración propia.*

**F3 · Arranque.** `arrancar_todo.sh` (o `docker compose up`) pone en marcha los procesos en orden y espera a que cada uno esté listo antes de seguir:
1. genera las credenciales, si no existen;
2. arranca el bróker;
3. arranca la planta, que anuncia «online» con un mensaje retenido (uno que el bróker guarda para quien se conecte después);
4. arranca el gemelo, que carga la calibración, se conecta, recibe los estados retenidos y empieza su ciclo.

**F4 · Desconexión.** Si la planta cae, el bróker publica su testamento («offline»). Entonces, el gemelo marca todas las señales como erróneas (BAD) y suspende las recomendaciones. Si solo se pierden algunos mensajes, cada señal pasa a BAD por antigüedad a los 6 segundos. Al reconectar, la planta vacía su memoria temporal: las lecturas llegan con su hora original y se marcan como «reenviadas», y el estado vuelve a ser fiable (GOOD).

**F5 · Recalibración.**
1. El guion `campana_calibracion.py` envía configuraciones a la planta a través de la API (rol OPERADOR).
2. Lee del histórico 30 segundos de cada configuración.
3. Ajusta los parámetros y los valida con configuraciones distintas de las usadas para ajustar.
4. Escribe `calibracion_activo.yaml` y pide al gemelo que lo recargue (rol ADMIN).

## 3.9 Pila tecnológica y justificación

La **pila tecnológica** es el conjunto de herramientas con las que está hecho el sistema. Para cada elección explicamos el motivo:

| Elemento | Elección | Por qué |
|---|---|---|
| Motor hidráulico | EPANET 2.2 (biblioteca oficial de la EPA, incluida en WNTR 1.5.0) | Es el estándar abierto para redes de agua a presión, está validado públicamente y lo exige el caso. Además, su fichero `.inp` se puede abrir en la aplicación gráfica de EPANET |
| Protocolo planta-gemelo | MQTT 3.1.1 | Es ligero, funciona por publicación/suscripción (quien produce datos los publica y quien los necesita se suscribe) y ofrece de serie entrega garantizada, mensajes retenidos y testamento para detectar desconexiones. Asimismo, es el protocolo practicado en la asignatura (laboratorio MQTT/Node-RED) |
| Bróker | amqtt 0.12 (Python) | Se instala sin privilegios de administrador y ofrece usuarios con contraseña cifrada (Argon2), permisos y TLS. Su control de permisos estándar dejaba escapar mensajes retenidos, por lo que lo corregimos (§ 3.10) |
| Cliente MQTT | paho-mqtt 2.2 | Es el cliente de referencia de la fundación Eclipse, con reconexión automática y cola de envío |
| Lago e histórico | JSON Lines + SQLite (modo WAL) | No requieren un servidor aparte, son legibles y bastan para el volumen previsto (unos 13 mensajes por segundo). Si creciera, se migraría a una base de datos de series temporales cambiando solo `lake.py` |
| API | FastAPI + uvicorn | Valida automáticamente los datos de entrada, genera su propia documentación (OpenAPI), permite el envío en directo (SSE) y facilita las pruebas |
| Panel | HTML + JavaScript sin compilación, Three.js r170 y Chart.js 4 | No necesita herramientas de compilación (en el equipo no estaba instalado Node), así que se abre y se modifica directamente |
| Maqueta | glTF 2.0 (generado con trimesh) | Es un formato 3D estándar y abierto (del consorcio Khronos) que permite adjuntar a cada objeto datos adicionales, como sus señales |
| Despliegue | Docker Compose, además de guiones sin contenedores | Un único fichero pone en marcha todo el sistema; los guiones permiten hacer la demo en un equipo sin Docker |
| Pruebas | pytest, prueba de extremo a extremo y matrices generadas | Cada requisito tiene una verificación que se puede ejecutar |

## 3.10 Alternativas descartadas

Diseñar también implica descartar. Estas son las alternativas que valoramos y el motivo por el que no las elegimos:

| Decisión | Alternativa | Motivo del descarte |
|---|---|---|
| MQTT | OPC UA (estándar industrial con un modelo de información muy rico) | Es más adecuado para una planta real con PLC, pero más pesado de montar y probar. Lo proponemos para la pasarela de una planta real; gracias al conector único, el cambio no afectaría al resto |
| MQTT | Que el gemelo pregunte periódicamente a la planta (*polling* por HTTP) | No ofrece testamento ni entrega garantizada; la desconexión solo se detectaría por tiempo de espera y habría más retraso |
| amqtt | Mosquitto / EMQX | No estaban instalados y requieren privilegios o Docker en el equipo de desarrollo. En producción, Mosquitto sería preferible por su madurez. Comprobamos además que los permisos de amqtt dejaban escapar mensajes retenidos y lo corregimos (`AclEstricta`, `BrokerSeguro`) |
| Simulador propio con EPANET | Reproducir en bucle datos ya grabados | No permitiría el lazo de retorno ni provocar fallos en directo |
| Simulador con los mismos parámetros que el gemelo | — | La validación sería circular, porque el modelo se compararía consigo mismo. Por eso la planta tiene una **verdad oculta** |
| SQLite | InfluxDB / TimescaleDB | Sería un servidor más que mantener para alrededor de un millón de lecturas al día, sin ventaja apreciable a esta escala |
| Gemelo con lazo supervisado | Actuación automática sin confirmación | Son atracciones con personas; no hay validación de campo ni análisis de seguridad funcional (CONOPS § 1.7) |
| Residuo físico (M1) como detector principal | Aprendizaje automático puro (M2) | M1 supera a M2 (F1 0,975 frente a 0,893) y, además, explica la causa del fallo; M2 se mantiene como comparación |
| Servicio web para los modelos | FMU (formato FMI de intercambio de modelos para cosimulación) | Ningún usuario necesita cosimulación; un servicio con API logra la misma reutilización y se puede usar desde cualquier lenguaje |

## 3.11 Correspondencia entre el diseño y la implementación

Para comprobar que el diseño no es solo teórico, la tabla enlaza cada componente con su código y con sus pruebas principales:

| Componente | Código | Pruebas principales |
|---|---|---|
| ACT | `simulador/planta.py`, `simulador/servicio.py` | `test_enclavamientos_del_activo`, E2E-02 |
| BRK | `broker/broker.py` | `scripts/prueba_broker_acl.py` (7/7 correctas) |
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

## 3.12 Modelo de datos

El **modelo de datos** describe qué información se guarda, dónde, con qué estructura y durante cuánto tiempo:

| Almacén | Formato | Estructura | Conservación propuesta | Quién escribe / quién lee |
|---|---|---|---|---|
| Lago en bruto | JSON Lines (un mensaje por línea), un fichero por día (`data/lake/raw/AAAA-MM-DD.jsonl`) | `{t_recv, topic, payload (texto tal cual), estado: aceptado/rechazado, motivo?}` | 2 años (medido: 279 bytes por mensaje, unos 0,33 GB/día sin comprimir y unas 20 veces menos comprimido con gzip) | Conector / reprocesado y auditoría |
| Histórico procesado | Base de datos SQLite (`historico.sqlite`), indexada por señal y hora | `lecturas(tag, t, v, q_origen, q, motivo, t_recv, seq, retrasado)` | 1 año completo; después, medias por minuto | Gemelo / API `/api/vivo/historico` |
| Auditoría | JSON Lines (`auditoria.jsonl`) | `{t, tipo: recomendacion/comando/respuesta_activo, usuario, id, …}` | Toda la vida del sistema | Gemelo / API `/api/vivo/auditoria` |
| Calibración vigente | YAML con control de versiones (`model/calibracion_activo.yaml`) | `parametros{rugosidad_mm, factor_altura_P1, p_tobera_m}, sigma_modelo{tag}, validacion_resumen` | Una versión por campaña (en Git) | Campaña / gemelo |
| Catálogo de señales | YAML con control de versiones | `{id, clase, tipo, descripcion, unidad, rango, sigma_rel, sigma_abs, elemento, equipo, variable_modelo}` | — | Todos |
| Parámetros del modelo | YAML con procedencia | `{valor, unidad, clase A/B/C, data_id, fuente_id, nota}` | — | Generador del modelo |
| Estado en memoria | Estructuras de Python (la «foto») | `actual[tag] = {v, t, q_origen, q, motivo, t_recv, unidad}`, más residuos, diagnóstico, alertas y recomendación | Volátil: se reconstruye en 2 segundos como máximo con los mensajes retenidos | Ciclo / API |

**Cómo se identifica cada lectura.** Una lectura queda identificada por su señal y su hora de origen. Como el protocolo garantiza la entrega «al menos una vez», puede llegar algún duplicado; en el histórico esto no causa problemas, porque el valor es el mismo. Por su parte, el estado actual solo avanza si la lectura nueva es posterior a la anterior.

## 3.13 Máquinas de estados

Una **máquina de estados** describe por qué situaciones pasa un elemento y qué provoca cada cambio. Son útiles porque dejan claro, sin ambigüedad, cómo se comporta el sistema.

**La recomendación (servicio SRV-3):**

```
           evento (disparo/fuga)                       operador (clave OPERADOR)          respuesta de la planta
[ninguna] ─────────────────────► [propuesta] ─────────────────────────────► [enviada] ──► EJECUTADO ──► [aplicada]
                                     │ planta desconectada / datos erróneos           └──► RECHAZADO ──► [rechazada_por_el_activo]
                                     └──────────────► [suspendida]
                 la configuración actual ya es la recomendada ──► [vigente] (no se vuelve a proponer)
                 el evento desaparece ──► se retira (salvo «aplicada», que queda como registro)
```

**La calidad de una señal** pasa de `GOOD` (fiable) a `UNCERTAIN` (dudosa: la hora es futura o la lectura parece congelada) y, después, a `BAD` (errónea: sin señal, fuera de rango, demasiado antigua o con la planta desconectada). Vuelve a `GOOD` en cuanto llega un dato válido y reciente. Importante: el gemelo puede empeorar la calidad que indica la planta, pero nunca mejorarla.

**La planta, vista desde el gemelo:** `desconocido → online` (mensaje de conexión) `→ offline` (testamento o parada ordenada) `→ online`.

**Una alerta:** `activa → resuelta` cuando desaparece su causa, dejando constancia en el historial en cada cambio.

## 3.14 Algoritmo del ciclo del gemelo (cada 2 s)

El corazón del gemelo es un ciclo que se repite cada 2 segundos. En cada vuelta hace lo siguiente:

1. **Actualiza la calidad de cada señal.** Si un dato tiene más de 6 segundos se considera antiguo (BAD), y si la planta está desconectada, también.
2. **Averigua la configuración actual** a partir de las señales de estado: qué bombas están en marcha (YS), qué válvulas abiertas (ZS-VA, ZS-VS) y cómo están ajustadas (ZT-VE). Si falta alguna o es errónea, la configuración es «desconocida» y no se hace diagnóstico, ya que no se sabría qué comparar.
3. **Calcula el valor esperado** de cada señal con EPANET para esa configuración y con la física calibrada. Si la configuración ya se calculó antes, reutiliza el resultado guardado (caché).
4. **Calcula el residuo**, es decir, cuánto se separa cada medida de lo esperado, en unidades de su incertidumbre: r = (y − ŷ) / √(σ²_instrumento + σ²_modelo). A continuación lo suaviza con una **media móvil exponencial (EWMA)**: z ← λ·r + (1 − λ)·z, con λ = 0,2. Esta media da más peso a los datos recientes, pero filtra los picos aislados.
5. **Detecta** un problema cuando el mayor de esos valores suavizados supera h = 2 durante 4 ciclos seguidos (8 segundos). La elección del umbral tiene una justificación estadística:
   - si solo hubiera ruido aleatorio (ruido blanco), la desviación típica de z sería √(λ/(2 − λ)) = 0,33, así que el umbral equivale a unas 6 desviaciones y la probabilidad de falsa alarma es despreciable;
   - en cambio, una desviación real de 1 σ se detecta en unos 3-4 ciclos.
6. **Diagnostica**, por este orden de prioridad:
   1. las alarmas de la propia planta (por ejemplo, el disparo de una bomba);
   2. la calidad del dato (una señal no fiable);
   3. si hay detección, compara el patrón de residuos con las «firmas» simuladas de cada fallo mediante la **similitud coseno**, una medida de 0 a 1 de cuánto se parecen dos patrones, con un umbral de 0,7. Si un único sensor se desvía (su residuo triplica al del siguiente), lo atribuye al sensor. Si nada encaja, responde «indeterminado».
7. **Estima**, solo si el diagnóstico lo requiere, el tamaño y el caudal de una fuga o la pérdida de altura de P1, probando valores con EPANET.
8. **Activa los servicios:**
   - las alertas para cada destinatario;
   - la recomendación, calculada en un hilo aparte (un proceso paralelo, para no frenar el ciclo) cada vez que cambia la situación.

Hemos medido el tiempo que tarda cada paso en el equipo de desarrollo (Apple M1):

| Paso | Tiempo |
|---|---|
| Recibir 27 mensajes | 0,5 ms (mediana) |
| Ciclo con la configuración ya calculada | 1,2 ms (mediana); 10,4 ms (máximo) |
| Cálculo EPANET nuevo | 9,1 ms |
| Recomendación (14 opciones) | 0,81 s |

Por tanto, el ciclo dispone de un margen de más de cien veces respecto a los 2 segundos disponibles.

**Por qué elegimos estos parámetros:**
- **λ = 0,2 con 4 ciclos:** equilibra la rapidez (unos 8-10 segundos de retraso) con la robustez frente a picos aislados.
- **Incertidumbre del modelo igual al error medido en su validación:** así, el gemelo «se cree» su modelo exactamente en la medida en que se ha comprobado.
- **15 lecturas para «congelado» (30 segundos):** un instrumento real siempre tiene un poco de ruido, de modo que 15 lecturas idénticas son prácticamente imposibles. La excepción es una lectura en el mínimo de la escala (por ejemplo, un tobogán cerrado que marca 0), que por eso se excluye.

Estos parámetros se revisan cada semestre (documento 8).

## 3.15 Tolerancia a fallos y gestión de errores

Un sistema que vigila otro no puede caerse por cualquier imprevisto. Por eso hemos previsto cómo responde ante cada tipo de fallo:

| Fallo | Cómo se detecta | Qué hace el sistema | Prueba |
|---|---|---|---|
| Mensaje mal formado o señal desconocida | Validación del formato | Lo guarda como «rechazado» en el lago y no lo procesa; el conector sigue funcionando | `test_vqk_*`, `test_lago_*` |
| Error al procesar un mensaje | Captura de errores en el conector | Lo registra y descarta solo ese mensaje | Diseño |
| Error en el ciclo o en la recomendación | Captura de errores en el bucle o en el hilo | Lo registra y el siguiente ciclo continúa | Diseño |
| Caída de la planta | Testamento / antigüedad de los datos | Marca todo como erróneo, suspende las recomendaciones y emite una alerta CRÍTICA | E2E-05 |
| Caída del bróker | Desconexión del cliente MQTT | Se reconecta esperando cada vez más (de 1 a 30 segundos) y recupera la sesión | Diseño (paho) |
| Caída del gemelo | El proceso deja de existir | Al reiniciar, recupera el estado en 2 segundos como máximo; el histórico se conserva en disco | E2E (reinicios) |
| Orden sin respuesta | Estado «enviada» sin confirmación | Lo muestra, pero no reintenta automáticamente (decisión de seguridad) | Diseño |
| Orden insegura | Enclavamientos de la planta | La planta la rechaza e indica el motivo | `test_enclavamientos_del_activo` |
| Calibración que no cumple los criterios | Campaña de calibración | No se aplica; se mantiene la anterior | Procedimiento (documento 8) |
| Relojes desincronizados | Desfase de más de 2 segundos | Marca el dato como dudoso (UNCERTAIN) | `test_calidad_*` |

## 3.16 Diseño de seguridad (modelo de amenazas simplificado)

Un **modelo de amenazas** identifica qué hay que proteger, de qué y cómo. Conviene aclarar tres términos:
- **TLS** es el cifrado que impide leer o alterar los mensajes por el camino;
- una **PKI** es la infraestructura de certificados digitales de una organización;
- el **mTLS** es TLS en el que ambas partes se identifican con certificado.

| Qué se protege | Amenaza | Medida implementada | Refuerzo para producción |
|---|---|---|---|
| Canal de órdenes | Que un tercero envíe una orden | Solo la cuenta del gemelo puede publicar en `comandos/solicitud`; la API exige el rol OPERADOR; la planta aplica sus enclavamientos | Separar las redes OT e IT; firmar las órdenes |
| Datos de proceso | Que se lean o alteren por el camino | Cifrado TLS en el puerto 8883 (obligatorio en producción) | Certificados de la PKI de la empresa; mTLS |
| Credenciales | Robo o filtración | Contraseñas cifradas con Argon2; secretos fuera de Git y solo legibles por su dueño; claves por rol | Gestor de secretos; cambio de claves cada seis meses |
| Confidencialidad entre cuentas | Que una cuenta lea lo que no le corresponde | Permisos de suscripción, entrega y mensajes retenidos (fallo de amqtt corregido) | Repetir `prueba_broker_acl.py` tras cada cambio |
| Disponibilidad | Saturar el bróker | Mínimo privilegio; volumen bajo (13,5 mensajes/s) | Límites de tasa; un bróker más robusto (Mosquitto/EMQX) |
| Trazabilidad | Que alguien niegue haber hecho algo | Auditoría con usuario, hora y respuesta de la planta | Registro centralizado e inalterable |

Como referencia de buenas prácticas hemos tenido en cuenta la familia de normas IEC 62443 de ciberseguridad industrial, vista en la asignatura. No obstante, **no** afirmamos cumplirla, ya que eso requeriría una evaluación formal.

## 3.17 Configuración y entornos

El comportamiento del sistema se ajusta mediante **variables de entorno**, sin tocar el código. De esta forma, el mismo programa funciona en desarrollo o en producción:

| Variable | Valor por defecto | Efecto |
|---|---|---|
| `AQUATWIN_ENTORNO` | `desarrollo` | Con `produccion`, el cifrado TLS es obligatorio y leer la API exige clave |
| `AQUATWIN_VIVO` | `0` | Con `1`, arranca el conector y el ciclo del gemelo junto con la API |
| `MQTT_HOST`, `MQTT_PORT`, `MQTT_TLS`, `MQTT_CA` | `127.0.0.1`, 1883/8883, 0/1 | Conexión al bróker |
| `MQTT_BIND`, `MQTT_PORT_TLS` | `127.0.0.1`, 8883 | Dónde escucha el bróker |
| `PORT`, `PORT_ACTIVO` | 8765, 8766 | Puertos web del gemelo y de la planta |
| `AQUATWIN_SECRETOS`, `AQUATWIN_LAGO` | `config/secretos`, `data/lake` | Carpetas de secretos y de datos |
| `AQUABOT_LLM` | `0` | Con `1`, reformulación opcional de AquaBot con un modelo de lenguaje (con las cifras verificadas) |

## 3.18 Despliegue en una planta real y relación con los estándares

Para que el diseño sea trasladable a una instalación real, lo relacionamos con los modelos de referencia de la asignatura. El primero es el **modelo Purdue / ISA-95**, que ordena los sistemas industriales en niveles, desde el proceso físico (nivel 0) hasta la gestión de la empresa (nivel 4):

| Nivel Purdue / ISA-95 | En una planta real | En el prototipo |
|---|---|---|
| 0 Proceso | Bombas, válvulas, toboganes y vaso | Física calculada con EPANET y la verdad oculta |
| 1 Instrumentación y control | Transmisores de 4-20 mA, contactores y relés de protección | Instrumentos simulados (con ruido y fallos) |
| 2 Supervisión | PLC de la sala de bombas + pasarela OPC UA → MQTT | `simulador/servicio.py` (publica y ejecuta con enclavamientos) |
| 3 Operaciones | Bróker en la DMZ industrial + gemelo | `broker/` + gemelo (`api`, `live`) |
| 4 Empresa | Dirección, mantenimiento (GMAO) e informes | Panel, informes y economía |

**Relación con la norma ISO 23247-1**, el marco de referencia para gemelos digitales en fabricación citado en la guía docente de la asignatura. Por analogía, sus entidades se corresponden con las nuestras así:
- los *elementos observables* son la zona de toboganes;
- la *entidad de comunicación con dispositivos* (recogida de datos y control) son la planta, el bróker y el conector;
- la *entidad núcleo del gemelo* (sincronización, modelado y analítica) son el lago y los modelos M-HID, M-DIAG y M-DEC;
- la *entidad de usuario* son el panel, AquaBot y la API con roles.

**RAMI 4.0 y la AAS.** RAMI 4.0 es el modelo de referencia de la Industria 4.0, y la AAS (*Asset Administration Shell*) es su «ficha digital» estandarizada de cada equipo. Nuestra maqueta (`estructura.yaml`) ya contiene la información típica de los apartados de una AAS:
- la placa de características: fabricante, modelo y número de serie;
- los datos técnicos: curva y rango;
- los datos de operación: las señales.

Exportarla al formato AAS sería el paso natural para compartir datos con otros sistemas industriales. Lo planteamos como evolución futura, ya que **no está implementado**.

## 3.19 Riesgos técnicos y mitigación

Por último, recogemos los principales riesgos técnicos del diseño y cómo los mitigamos:

| Riesgo | Mitigación |
|---|---|
| El modelo solo se ha calibrado frente al simulador | Se valida con configuraciones independientes, y la campaña de calibración puede reutilizarse tal cual con datos de una planta real (documento 6) |
| Un bróker escrito en Python es menos maduro | En producción, Mosquitto; además, la prueba de permisos se repite en cada despliegue |
| Relojes desincronizados entre la planta y el gemelo | Cada medida lleva la hora de origen, existe una regla de desfase y en producción se sincronizarían por NTP (documento 4) |
| Ciclo lento si hubiera muchas configuraciones | Los resultados de EPANET se guardan por configuración (unos 10 ms por cálculo nuevo) |
