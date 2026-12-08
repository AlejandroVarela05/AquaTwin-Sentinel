# Documentación técnica de AquaTwin Sentinel (capítulo 7)

**Gemelo digital de la zona de tres toboganes de un parque acuático ficticio en Galicia.** Prototipo académico de la asignatura de Gemelos Digitales (UIE). Equipo: Alejandro Varela García y Nicolás Bentosinos Bouchot. Versión 1.1. Fecha de realización: diciembre de 2026.

> Este documento no es un proyecto visado ni una autorización. El activo es un **simulador** y, por tanto, todos sus datos son sintéticos. Los únicos datos reales que usamos para validar son los del catálogo del fabricante de las bombas.

## Estructura

La documentación se divide en nueve documentos, cada uno dedicado a un aspecto del gemelo. Siguen un orden lógico: primero se explica para qué sirve el sistema, después qué debe cumplir, cómo está diseñado y, por último, cómo se comprueba y se mantiene.

*Tabla 1. Estructura. Fuente: elaboración propia a partir del repositorio.*

| Nº | Documento | Fichero |
|---|---|---|
| 1 | Propósito y concepto de operación (CONOPS, vista general OV-1, capacidades y madurez) | `01_CONOPS.md` |
| 2 | Especificación de requisitos (32) y trazabilidad | `02_REQUISITOS.md`, `02b_FICHAS_REQ_Y_TRAZABILIDAD.md` (generado), `requisitos.yaml` (fuente) |
| 3 | Arquitectura y documento de diseño | `03_DOCUMENTO_DISENO.md` |
| 4 | Especificación de interfaces y calidad del dato | `04_ESPECIFICACION_INTERFACES.md`, `04b_CATALOGO_TAGS.md` (generado) |
| 5 | Maqueta digital | `05_MAQUETA_DIGITAL.md` + `maqueta/` |
| 6 | Modelos: fichas, calibración y validación | `06_FICHAS_MODELOS.md` |
| 7 | Código, infraestructura y despliegue | `07_DESPLIEGUE_Y_OPERACION.md` |
| 8 | Verificación, validación y sostenimiento | `08_VERIFICACION_Y_SOSTENIMIENTO.md`, `08b_MATRIZ_VERIFICACION.md` (generado) |
| 9 | Glosario | `09_GLOSARIO.md` |

La versión en PDF reúne todo en un único documento, con figuras y tablas numeradas: `reports/DOCUMENTACION_TECNICA.pdf`. Por otro lado, el análisis del caso (escenarios S00-S09, economía y normativa) se encuentra en `reports/MEMORIA_FINAL.pdf`.

Los documentos marcados como «generados» los produce automáticamente un programa a partir de los datos y de los resultados reales de las pruebas. De esta manera, nunca pueden contradecir lo que el sistema hace realmente.

## Correspondencia con la rúbrica

Para facilitar la evaluación, esta tabla indica dónde está la evidencia principal de cada criterio de la rúbrica:

*Tabla 2. Correspondencia con la rúbrica. Fuente: elaboración propia a partir del repositorio.*

| Criterio | Evidencia principal |
|---|---|
| Condición 1: flujo de datos real y automático, con calidad y marca temporal | Activo simulado → MQTT → conector (doc. 4); prueba E2E-01 |
| Condición 2: al menos un modelo validado contra datos reales, con su métrica declarada | M-BOMBA frente al catálogo del fabricante: RMSE 0,12 m y error máximo del 0,93 % (doc. 6, § 6.1) |
| Condición 3: un servicio entrega valor a un usuario identificado | SRV-3 al operador (E2E-02) y SRV-4 al responsable de calidad del agua (E2E-07) |
| Condición 4: despliegue reproducible | Scripts de instalación y arranque, contenedores Docker Compose, instalación limpia e integración continua de GitHub, que lo instala y lo prueba en otra máquina en cada push (doc. 7, § 7.5) |
| Condición 5: decisiones documentadas y trazadas | `docs/DECISIONES.md` y la trazabilidad generada (doc. 2) |
| A1-A9 | Documentos 1-9 |
| B1-B5 | `presentation/` (diapositivas, guion oral de unos 6 minutos y guion de la demostración en vivo) |


# 1. Propósito y concepto de operación (CONOPS)

> El **concepto de operación** (en inglés, *Concept of Operations*, CONOPS) explica para qué sirve el gemelo digital, quién lo usa y en qué situaciones, antes de entrar en cómo está construido. Por eso es el primer documento: todo lo demás (requisitos, diseño, modelos) se deriva de él.

## 1.1 Problema que resolvemos

El **activo**, es decir, el sistema físico que el gemelo representa, es la **zona de tres toboganes de un parque acuático ficticio en Galicia**. Está formado por:

- dos bombas centrífugas: P1, la principal, y P2, de reserva y más pequeña;
- tres ramales de tubería enterrados, con válvulas de seccionamiento (para cerrar un ramal) y de equilibrado (para repartir el caudal);
- tres toboganes, cada uno seguro únicamente dentro del rango de caudal que indica su fabricante, al que llamamos **ventana de caudal**;
- el vaso de recepción, la piscina donde terminan los toboganes.

La pregunta de explotación que queremos responder es la siguiente: **¿qué hacemos, en pocos minutos y sin improvisar, cuando P1 falla, aparece una fuga o un sensor da lecturas falsas? ¿Y cómo lo sabemos antes de que un tobogán funcione fuera de su ventana?**

Hoy en día, la respuesta habitual depende de la experiencia del operador. Arrancar la bomba de reserva y dejarlo todo abierto parece una reacción razonable; sin embargo, según el modelo físico, esa decisión deja los tres toboganes por debajo de su caudal mínimo. En concreto, la disponibilidad del servicio sería del 38,9 %, frente al 77,8 % con la configuración correcta (escenario S03). Ningún sensor indica esto directamente, ya que solo el modelo físico es capaz de anticiparlo. Precisamente ese es el valor que aporta el gemelo.

## 1.2 Objetivos (priorizados)

Los objetivos están ordenados por prioridad: el primero siempre pesa más que el segundo, y así sucesivamente.

*Tabla 3. 1.2 Objetivos (priorizados). Fuente: elaboración propia a partir del repositorio.*

| Prioridad | Objetivo | Indicador | Valor alcanzado (fuente) |
|---|---|---|---|
| O1 (seguridad) | Que ningún tobogán funcione fuera de su ventana sin que alguien lo sepa | Tiempo hasta la alerta | < 5 s tras un disparo de P1 (prueba E2E-02) |
| O2 (servicio) | Recuperar el máximo de toboganes seguros tras una avería | Disponibilidad del día de la avería | 77,8 % frente a 38,9 % de la política ingenua (S03) |
| O3 (mantenimiento) | Detectar el desgaste y las fugas antes de que provoquen un fallo | Antelación; puntuación F1 | Desgaste de P1 detectado el día 2 (el fallo llega el día 38, S01); F1 = 0,975 (método M1) |
| O4 (calidad del dato) | No decidir nunca con datos malos | Datos dudosos o erróneos marcados y excluidos | 100 % de los casos probados (REQ-03, REQ-10, REQ-17) |
| O5 (energía y coste) | Entre las opciones seguras, elegir la de menor potencia | kW de la opción elegida | 14,1 kW (S03) |

La **F1** es una puntuación de 0 a 1 que resume a la vez cuántos fallos se detectan y cuántas falsas alarmas se producen; cuanto más cerca de 1, mejor.

El orden de los objetivos es **lexicográfico**: primero se cumple el de mayor prioridad y solo después se optimiza el siguiente. Dicho de otro modo, nunca cambiamos seguridad por ahorro de energía (decisión D-08 en `docs/DECISIONES.md`).

## 1.3 Actores y servicios

Un gemelo digital solo tiene sentido si aporta algo concreto a alguien. Por eso identificamos a cada usuario, qué necesita y qué servicio del gemelo se lo da:

*Tabla 4. 1.3 Actores y servicios. Fuente: elaboración propia a partir del repositorio.*

| Usuario | Necesidad | Servicio que la cubre | Valor concreto para ese usuario |
|---|---|---|---|
| **Operador de sala de bombas** (por turnos) | Saber en qué estado está la zona y qué hacer ante una avería | SRV-1 Supervisión en vivo; SRV-3 Recomendación con lazo de retorno | Recibe en menos de 1 s la configuración segura con P2, calculada con EPANET, en lugar de probar a ciegas; la aplica con un clic y una confirmación |
| **Jefe de mantenimiento** | Detectar desgaste, fugas e instrumentos averiados, y planificar las reparaciones | SRV-2 Diagnóstico; histórico; maqueta | Sabe *qué* falla y *dónde* (su ubicación en la maqueta) y recibe estimaciones que ningún sensor mide, como el caudal de una fuga o la pérdida de altura de P1 |
| **Responsable de calidad del agua** | Cumplir los controles del RD 742/2013 en el vaso | SRV-4 Alertas de calidad | Recibe la alerta con el umbral y el artículo exactos; la decisión de cerrar el vaso sigue siendo suya |
| **Dirección técnica** | Decidir inversiones (segunda bomba, variador, diámetros) | SRV-5 Laboratorio de escenarios y economía | Compara alternativas con cifras; por ejemplo, una segunda bomba igual a P1 sube la disponibilidad del 77,8 % al 97,2 %, mientras que el variador no se amortiza en 10 años |
| **Administrador del gemelo** | Mantener el gemelo en funcionamiento y fiable | Despliegue, copias de seguridad, recalibración | Dispone de procedimientos y de una matriz de verificación (documentos 7 y 8) |

## 1.4 Escenarios operativos

Los siguientes escenarios describen, paso a paso, cómo se usa el gemelo en la práctica:

1. **Operación normal.** La planta publica 27 señales cada 2 segundos. El gemelo compara cada medida con lo que EPANET espera para la configuración real (qué bombas están en marcha y qué válvulas abiertas) y, como coinciden, no genera alarmas.
2. **Disparo de P1.** La protección eléctrica de P1 salta y la planta publica la alarma `XA-P1`. A continuación, el gemelo avisa al operador y evalúa 14 opciones con EPANET; finalmente propone «P2 con los toboganes A y B y las válvulas reequilibradas». El operador la aplica, la planta comprueba sus protecciones y la ejecuta, y el gemelo verifica que A y B vuelven a su ventana.
3. **Fuga en el ramal A.** Las medidas se separan de lo que predice el modelo siguiendo un patrón característico (la «firma») de una fuga. Así, el gemelo la diagnostica, estima su caudal (unos 23 L/s), la localiza en la maqueta (`RAMAL-A`) y propone aislar el ramal.
4. **Instrumento averiado.** Una lectura congelada o fuera de rango se marca como dudosa (UNCERTAIN) o errónea (BAD). Por consiguiente, se excluye del diagnóstico y se avisa a mantenimiento. Además, si se trata de un sensor esencial, el gemelo no recomienda operar.
5. **Pérdida de comunicaciones.** El bróker, el servidor que reparte los mensajes, publica el «testamento» de la planta, un mensaje automático de desconexión que se explica en el documento 4. Entonces, el gemelo marca todos los datos como erróneos («activo desconectado») y suspende las recomendaciones. Al volver la conexión, la planta reenvía lo que guardó durante el corte.
6. **Cloro bajo en el vaso.** Se envía una alerta al responsable de calidad con el umbral del RD 742/2013, anexo I.

## 1.5 Vista operativa (OV-1)

La **OV-1** (*operational view*) es un diagrama de alto nivel que muestra de un vistazo quién interviene y cómo circula la información:

![Fig. 1. OV-1](../docs/cap7/figuras/fig1_ov1.png)

*Fig. 1. Concepto de operación: a la izquierda, la planta (simulada); en el centro, el bróker MQTT; a la derecha, el gemelo y sus usuarios. Las flechas continuas indican el flujo automático de datos y las discontinuas, el lazo de retorno confirmado por el operador. Fuente: elaboración propia; identificadores de `config/catalogo_tags.yaml`.*

## 1.6 Tabla de capacidades

Una **capacidad** es algo que el sistema sabe hacer y que responde a una necesidad. Cada una se concreta después en requisitos verificables (documento 2):

*Tabla 5. 1.6 Tabla de capacidades. Fuente: elaboración propia a partir del repositorio.*

| ID | Capacidad | Servicio | Usuario | Prioridad | Requisitos |
|---|---|---|---|---|---|
| CAP-01 | Supervisión en vivo de la zona de toboganes | SRV-1 | Operador | Imprescindible | REQ-01..06, 28 |
| CAP-02 | Detección y diagnóstico ligados a los modos de fallo del AMFE | SRV-2 | Jefe de mantenimiento | Imprescindible | REQ-08..12 |
| CAP-03 | Recomendación operativa y lazo de retorno supervisado | SRV-3 | Operador | Imprescindible | REQ-13..17 |
| CAP-04 | Vigilancia de la calidad del agua del vaso | SRV-4 | Responsable de calidad | Imprescindible | REQ-18 |
| CAP-05 | Análisis «qué pasaría si» y apoyo a la inversión | SRV-5 | Dirección técnica | Deseable | REQ-07, 19..21 |
| CAP-06 | Gestión, seguridad y trazabilidad del dato | transversal | Administrador | Imprescindible | REQ-22..27 |
| CAP-07 | Despliegue, operación y sostenimiento | transversal | Administrador | Imprescindible | REQ-29..32 |

El **AMFE** (análisis modal de fallos y efectos) es el estudio que enumera cada forma en que algo puede fallar, su causa y su efecto. La trazabilidad completa, que enlaza cada capacidad con sus requisitos, componentes y pruebas, está en el apartado 2b.

## 1.7 Decisión explícita sobre el lazo de retorno: gemelo con supervisión humana

En la literatura se distingue entre dos conceptos (Kritzinger et al., 2018):

- una **sombra digital**, en la que los datos viajan de forma automática solo de la planta al modelo;
- un **gemelo digital**, en el que la información viaja automáticamente en ambos sentidos, de modo que el modelo también puede actuar sobre la planta.

**Nuestra decisión.** El flujo planta → gemelo es automático. Por su parte, el flujo gemelo → planta utiliza el mismo canal automático (MQTT), pero **solo se activa cuando una persona con rol de OPERADOR confirma la recomendación**. Además, la planta aplica sus propios **enclavamientos**, que son reglas de seguridad que bloquean las órdenes peligrosas; por ejemplo, no arranca una bomba cuya protección ha saltado ni la rearma sin que un técnico lo confirme en campo.

**¿Por qué no lo hacemos autónomo?** Porque son atracciones con personas dentro. Ninguna recomendación del prototipo puede sustituir la verificación en el sitio ni la decisión de personal competente. Asimismo, un lazo autónomo exigiría una validación con datos reales y un análisis de seguridad funcional que este proyecto no incluye.

En términos estrictos, nuestro sistema es por tanto un **gemelo con lazo cerrado supervisado sobre un activo simulado**. Frente a una instalación real sería, hoy, un modelo digital, puesto que no existe conexión con ninguna planta real.

## 1.8 Nivel de madurez

La asignatura describe la madurez de un gemelo como una escalera: descriptivo → predictivo → prescriptivo → autónomo. Para situar el proyecto en una escala de 0 a 5, utilizamos la siguiente definición de trabajo, en la que cada nivel se apoya en evidencias concretas:

*Tabla 6. 1.8 Nivel de madurez. Fuente: elaboración propia a partir del repositorio.*

| Nivel | Qué significa | ¿Lo alcanzamos? | Evidencia |
|---|---|---|---|
| 0 | Modelo sin datos de la planta | — | — |
| 1 | Descriptivo: recibe datos automáticos de la planta, con calidad y hora, y los muestra (sombra) | Sí | REQ-01..04, E2E-01 |
| 2 | Diagnóstico: el modelo explica las medidas y localiza fallos | Sí | REQ-08..12, E2E-03/04 |
| 3 | Predictivo: responde a «qué pasaría si» con el modelo calibrado y validado | Sí | REQ-06, REQ-19/20 |
| 4 | Prescriptivo: recomienda qué hacer, con lazo de retorno supervisado | **Sí, sobre la planta simulada** | REQ-13..17, E2E-02/03 |
| 5 | Autónomo: actúa por su cuenta | No (decisión de diseño, § 1.7) | — |

**Nivel objetivo y alcanzado: 4, sobre una planta simulada.** No obstante, esto no equivale a un nivel 4 en una planta real, ya que el modelo no se ha validado con datos de campo (documento 6).

## 1.9 Alcance y exclusiones

Acotar bien el alcance es tan importante como definir lo que el sistema hace.

- **Dentro del alcance:** la hidráulica de la zona de toboganes (EPANET 2.2), la instrumentación de 27 señales, la calidad del agua del vaso como señal y alerta, la decisión operativa ante averías y la inversión en bombas.
- **Fuera del alcance, y por qué:**
  - el resto del parque, que aparece en 3D solo como contexto no simulado, para mantener la zona acotada y defendible;
  - los fenómenos transitorios, como el golpe de ariete (un pico brusco de presión al cerrar una válvula de golpe), y el flujo en lámina dentro del canal del tobogán, ya que EPANET no los modela;
  - el tratamiento químico del agua, del que solo vigilamos las lecturas;
  - la seguridad de las personas dentro de la atracción;
  - el control automático, por la decisión del § 1.7.
- **Limitaciones principales:**
  - la planta es un simulador y, por tanto, sus datos son sintéticos;
  - los toboganes son de tipo genérico, no productos realmente instalados;
  - de las normas UNE/EN solo hemos consultado sus fichas públicas, no su texto;
  - la calibración del modelo hidráulico se ha hecho frente al simulador.

## 1.10 Contraste del concepto con usuarios externos

Un concepto de operación debe contrastarse con personas ajenas al proyecto que conozcan el uso real de la instalación, como personal de mantenimiento de un parque acuático. En este trabajo académico el concepto se ha construido a partir de los documentos de la asignatura, de las fichas de los fabricantes y de la normativa. El siguiente paso, antes de una implantación real, sería una entrevista breve con esas personas para comprobar tres cuestiones:

- si los usuarios identificados son los correctos;
- si falta algún escenario relevante;
- si confiarían en la recomendación del gemelo y con qué condiciones.

## Referencias del documento

Kritzinger, W., Karner, M., Traar, G., Henjes, J., & Sihn, W. (2018). Digital Twin in manufacturing: A categorical literature review and classification. *IFAC-PapersOnLine, 51*(11), 1016–1022.

Real Decreto 742/2013, de 27 de septiembre, por el que se establecen los criterios técnico-sanitarios de las piscinas. *BOE*, 244, 11 de octubre de 2013 (texto consolidado consultado el 26/11/2026).


# 2. Especificación de requisitos y trazabilidad

Un **requisito** es una condición concreta que el sistema debe cumplir y que, además, se puede comprobar. Mientras el concepto de operación (documento 1) explica *para qué* sirve el gemelo, los requisitos traducen esas intenciones a frases verificables. Por ejemplo, «el sistema avisa rápido» no es un requisito válido. En cambio, «la alerta aparece en menos de 5 segundos tras el disparo de la bomba» sí lo es, ya que se puede medir y comprobar.

Para evitar contradicciones, todos los requisitos están escritos en **un único fichero fuente**, `docs/cap7/requisitos.yaml`, que contiene 32 requisitos. A partir de él, un programa (`scripts/generar_matrices.py`) genera automáticamente tres cosas:

- las fichas de cada requisito;
- la matriz de trazabilidad (apartado 2b);
- la matriz de verificación con los resultados reales de las pruebas (apartado 8b).

Además, una prueba automática (`tests/test_trazabilidad.py`) impide dos errores típicos: que un requisito haga referencia a una prueba que no existe y que quede alguna capacidad o algún componente sin requisitos. De esta forma, la documentación no puede contradecir a lo que realmente se ha probado.

## 2.1 Reglas de redacción

Todos los requisitos siguen las mismas reglas:

- **Identificación y prioridad.** Cada requisito tiene un identificador (`REQ-nn`) y una prioridad: **I** (imprescindible), si el sistema no tendría sentido sin él, o **D** (deseable), si aporta valor pero no es esencial.
- **Criterio medible.** Cada requisito incluye un criterio de aceptación con una cifra o un resultado observable.
- **Método de verificación**, que puede ser de cuatro tipos:
  - **P**, prueba automática, un programa que comprueba el resultado;
  - **E**, prueba de extremo a extremo con el sistema completo en marcha, desde la planta hasta el usuario;
  - **A**, análisis, por ejemplo una validación estadística;
  - **N**, inspección, revisando una evidencia registrada.
- **Origen y destino.** Cada requisito nace de una capacidad del concepto de operación (CAP-01 a CAP-07) y se asigna a uno o varios **componentes** del diseño, es decir, las piezas de software que lo hacen posible (ACT, BRK, CON, LAG, CAL, HID, BOM, DIA, DEC, API, UI, MAQ, ESC, BOT y DEP, descritas en el documento 3).
- **Nada de adjetivos vacíos.** Prohibimos expresiones no verificables como «rápido» o «robusto», de modo que cada adjetivo va acompañado de su número.

## 2.2 Resumen

*Tabla 7. 2.2 Resumen. Fuente: elaboración propia a partir del repositorio.*

| Capacidad | Imprescindibles | Deseables |
|---|---|---|
| CAP-01 Supervisión en vivo | REQ-01, 02, 03, 04, 05, 06 | REQ-28 |
| CAP-02 Diagnóstico | REQ-08, 09, 10, 11 | REQ-12 |
| CAP-03 Recomendación y lazo de retorno | REQ-13, 14, 15, 16, 17 | — |
| CAP-04 Calidad del agua | REQ-18 | — |
| CAP-05 Qué pasaría si / inversión | REQ-07, 19, 20 | REQ-21 |
| CAP-06 Dato, seguridad y trazabilidad | REQ-22, 23, 24, 25, 26, 27 | — |
| CAP-07 Despliegue y sostenimiento | REQ-29, 30 | REQ-31, 32 |

En total hay **32 requisitos: 27 imprescindibles y 5 deseables**. Las fichas completas de cada uno (enunciado, usuario beneficiario, componente, criterio y pruebas) se recogen en el apartado 2b, junto con la trazabilidad en ambos sentidos.

## 2.3 Requisitos que conviene leer con matices

Todos los requisitos se cumplen, aunque dos de ellos conviene interpretarlos con cuidado:

- **REQ-32 (despliegue en otra máquina).** El profesor de la asignatura nos indicó (02/12/2026) que, para este proyecto, bastaba con que el sistema funcionara en nuestro equipo. Aun así, lo hemos probado en una instalación limpia desde cero, en contenedores Linux y, sobre todo, en otra máquina: la integración continua de GitHub lo instala y lo prueba completo en un servidor Ubuntu x86-64 cada vez que se sube un cambio (documento 7, § 7.5).
- **REQ-06 (validación del modelo hidráulico).** Se cumple frente a la **planta simulada**, no frente a una instalación real, ya que no disponemos de una (documento 6, ficha M-HID).


# Fichas de requisitos y trazabilidad (generado)

Este apartado lo genera automáticamente `scripts/generar_matrices.py` a partir de `docs/cap7/requisitos.yaml`, el fichero único donde están escritos los requisitos. Primero se muestra la **trazabilidad**, es decir, de qué capacidad nace cada requisito, qué componentes lo hacen posible y qué pruebas lo comprueban. La trazabilidad se presenta en los dos sentidos: de la capacidad a la prueba y, a la inversa, del componente a los requisitos que atiende. Después se incluye la ficha completa de cada requisito.

## Matriz de trazabilidad: capacidad → requisito → componente → prueba

*Tabla 8. Matriz de trazabilidad: capacidad → requisito → componente → prueba. Fuente: elaboración propia a partir del repositorio.*

| Capacidad | Requisito | Prioridad | Componentes | Pruebas |
|---|---|---|---|---|
| CAP-01 | REQ-01 | Imprescindible | ACT, BRK, CON | E2E-01<br>test_vqk_rechaza_mensajes_mal_formados<br>docs/evidencias/estabilidad.json |
| CAP-01 | REQ-02 | Imprescindible | CON, CAL | test_vqk_rechaza_mensajes_mal_formados<br>test_lago_guarda_en_bruto_antes_de_procesar_incluso_rechazados |
| CAP-01 | REQ-03 | Imprescindible | CAL | test_calidad_fuera_de_rango_y_dato_obsoleto<br>test_sensor_congelado_se_detecta_por_calidad<br>test_activo_desconectado_marca_todo_bad_y_suspende_diagnostico |
| CAP-01 | REQ-04 | Imprescindible | UI, API | E2E-01<br>test_frontend_y_figuras_servidos |
| CAP-01 | REQ-05 | Imprescindible | HID | test_caso_base_entrega_caudal_de_diseno<br>test_continuidad_y_ecuacion_de_energia<br>test_inp_base_se_abre_y_ejecuta_sin_errores |
| CAP-01 | REQ-06 | Imprescindible | HID | test_m_hid_calibrado_cumple_criterios_en_validacion_independiente |
| CAP-05 | REQ-07 | Imprescindible | BOM | test_m_bomba_validada_con_datos_reales_de_catalogo<br>test_curva_lowara_extraida_coincide_con_lecturas_de_la_grafica |
| CAP-02 | REQ-08 | Imprescindible | DIA | test_operacion_normal_sin_falsas_alarmas<br>E2E-01<br>docs/evidencias/estabilidad.json |
| CAP-02 | REQ-09 | Imprescindible | DIA, HID | test_fuga_ramal_A_se_diagnostica_y_se_estima<br>E2E-03 |
| CAP-02 | REQ-10 | Imprescindible | DIA, CAL | test_sensor_congelado_se_detecta_por_calidad<br>test_sensor_congelado_se_detecta<br>E2E-04 |
| CAP-02 | REQ-11 | Imprescindible | DIA | test_ia_metricas_calculadas_y_m1_supera_a_m0<br>test_ia_division_por_episodio_sin_fuga_de_informacion |
| CAP-02 | REQ-12 | Deseable | DIA, MAQ | test_fuga_ramal_A_se_diagnostica_y_se_estima |
| CAP-03 | REQ-13 | Imprescindible | DEC | test_nunca_elige_inviable_aunque_gaste_menos<br>test_sin_solucion_admisible_recomienda_parar |
| CAP-03 | REQ-14 | Imprescindible | DEC, DIA | test_disparo_P1_genera_recomendacion_y_el_lazo_la_ejecuta<br>test_con_p2_gana_una_opcion_admisible_y_tres_toboganes_es_inviable<br>E2E-02 |
| CAP-03 | REQ-15 | Imprescindible | API, CON, ACT | E2E-02<br>E2E-03<br>test_disparo_P1_genera_recomendacion_y_el_lazo_la_ejecuta |
| CAP-03 | REQ-16 | Imprescindible | ACT | test_enclavamientos_del_activo<br>E2E-02 |
| CAP-03 | REQ-17 | Imprescindible | DEC, CAL | test_sensor_esencial_averiado_recomienda_parar<br>test_activo_desconectado_marca_todo_bad_y_suspende_diagnostico<br>E2E-05 |
| CAP-04 | REQ-18 | Imprescindible | DIA | test_calidad_agua_alerta_al_responsable<br>test_alarmas_de_calidad_con_umbrales_del_rd742<br>E2E-07 |
| CAP-05 | REQ-19 | Imprescindible | ESC | test_cada_escenario_tiene_ficha_kpis_y_explicacion<br>test_reproducibilidad_misma_configuracion_mismo_resultado<br>test_escenarios_eps_guardan_inp_rpt_y_serie |
| CAP-05 | REQ-20 | Imprescindible | API, HID | test_simulate_instante_coincide_con_caso_base<br>test_simulate_parar_p1_cambia_resultado<br>test_entradas_invalidas_dan_error_controlado |
| CAP-05 | REQ-21 | Deseable | BOT | test_aquabot_veracidad<br>test_aquabot_escenario_inexistente_dice_no_sabemos<br>test_aquabot_cita_escenario_y_fichero |
| CAP-06 | REQ-22 | Imprescindible | LAG, CON | test_lago_guarda_en_bruto_antes_de_procesar_incluso_rechazados<br>test_dato_reenviado_tras_corte_va_al_historico_sin_pisar_el_actual |
| CAP-06 | REQ-23 | Imprescindible | ACT, CON, LAG | E2E-05<br>test_dato_reenviado_tras_corte_va_al_historico_sin_pisar_el_actual |
| CAP-06 | REQ-24 | Imprescindible | BRK | docs/evidencias/prueba_broker_acl.txt |
| CAP-06 | REQ-25 | Imprescindible | API | test_api_vivo_exige_roles<br>E2E-06 |
| CAP-06 | REQ-26 | Imprescindible | HID, ESC | test_todos_los_parametros_tienen_procedencia_y_fuente_registrada<br>test_parametro_sin_fuente_bloquea<br>test_hipotesis_no_puede_ser_clase_A |
| CAP-06 | REQ-27 | Imprescindible | ACT, HID | test_gemelo_no_lee_la_verdad_oculta_del_activo |
| CAP-01 | REQ-28 | Deseable | MAQ, UI | test_maqueta_glb_ids_y_tags_coinciden<br>test_ids_de_red_coinciden_con_el_inp |
| CAP-07 | REQ-29 | Imprescindible | DEP | E2E-01<br>docs/evidencias/despliegue_limpio.txt<br>docs/evidencias/docker_linux.txt |
| CAP-07 | REQ-30 | Imprescindible | DEP | docs/evidencias/copia_restauracion.txt |
| CAP-07 | REQ-31 | Deseable | DEP, HID | test_m_hid_calibrado_cumple_criterios_en_validacion_independiente |
| CAP-07 | REQ-32 | Deseable | DEP | docs/evidencias/ci_github.txt<br>docs/evidencias/despliegue_limpio.txt<br>docs/evidencias/docker_linux.txt<br>docs/evidencias/criterio_profesor_despliegue.txt |

## Trazabilidad inversa: componente → requisitos

*Tabla 9. Trazabilidad inversa: componente → requisitos. Fuente: elaboración propia a partir del repositorio.*

| Componente | Descripción | Requisitos |
|---|---|---|
| ACT | Activo simulado (simulador/): planta EPANET con verdad oculta, instrumentos, enclavamientos y panel local | REQ-01, REQ-15, REQ-16, REQ-23, REQ-27 |
| BRK | Bróker MQTT (broker/): autenticación, ACL por tópico, TLS | REQ-01, REQ-24 |
| CON | Conector MQTT único del gemelo (live/connector.py) | REQ-01, REQ-02, REQ-15, REQ-22, REQ-23 |
| LAG | Lago de datos e histórico (live/lake.py) | REQ-22, REQ-23 |
| CAL | Evaluación de la calidad del dato (live/engine.py, ingesta) | REQ-02, REQ-03, REQ-10, REQ-17 |
| HID | Modelo hidráulico M-HID (EPANET 2.2) y su calibración | REQ-05, REQ-06, REQ-09, REQ-20, REQ-26, REQ-27, REQ-31 |
| BOM | Modelo de bomba M-BOMBA (pump_model.py) | REQ-07 |
| DIA | Detección y diagnóstico en vivo (live/engine.py) y modelos M0/M1/M2 (detection.py) | REQ-08, REQ-09, REQ-10, REQ-11, REQ-12, REQ-14, REQ-18 |
| DEC | Motor de decisión con restricciones duras (decision.py) | REQ-13, REQ-14, REQ-17 |
| API | API FastAPI, roles y suscripción SSE (api/) | REQ-04, REQ-15, REQ-20, REQ-25 |
| UI | Dashboard y escena 3D (frontend/) | REQ-04, REQ-28 |
| MAQ | Maqueta digital (maqueta/) | REQ-12, REQ-28 |
| ESC | Escenarios S00-S09 y análisis (scenarios*.py, analysis.py) | REQ-19, REQ-26 |
| BOT | Asistente AquaBot (aquabot.py) | REQ-21 |
| DEP | Despliegue y procedimientos (Dockerfile, docker-compose*, scripts/) | REQ-29, REQ-30, REQ-31, REQ-32 |

## Capacidad → requisitos

*Tabla 10. Capacidad → requisitos. Fuente: elaboración propia a partir del repositorio.*

| Capacidad | Servicio | Usuario | Requisitos |
|---|---|---|---|
| CAP-01 Supervisión en vivo de la zona de toboganes | SRV-1 Supervisión | Operador de sala de bombas | REQ-01, REQ-02, REQ-03, REQ-04, REQ-05, REQ-06, REQ-28 |
| CAP-02 Detección y diagnóstico de anomalías ligadas a modos de fallo | SRV-2 Diagnóstico | Jefe de mantenimiento | REQ-08, REQ-09, REQ-10, REQ-11, REQ-12 |
| CAP-03 Recomendación operativa ante averías y lazo de retorno supervisado | SRV-3 Recomendación | Operador de sala de bombas | REQ-13, REQ-14, REQ-15, REQ-16, REQ-17 |
| CAP-04 Vigilancia de la calidad del agua del vaso | SRV-4 Alertas de calidad | Responsable de calidad del agua | REQ-18 |
| CAP-05 Análisis «qué pasaría si» y apoyo a la inversión | SRV-5 Laboratorio de escenarios | Dirección técnica del parque | REQ-07, REQ-19, REQ-20, REQ-21 |
| CAP-06 Gestión, seguridad y trazabilidad del dato | transversal | Administrador del gemelo | REQ-22, REQ-23, REQ-24, REQ-25, REQ-26, REQ-27 |
| CAP-07 Despliegue, operación y sostenimiento | transversal | Administrador del gemelo | REQ-29, REQ-30, REQ-31, REQ-32 |

## Fichas REQ

### REQ-01

*Tabla 11. REQ-01. Fuente: elaboración propia a partir del repositorio.*

| Campo | Valor |
|---|---|
| Enunciado | El activo publica todas las señales del catálogo con un periodo de 2 s y el gemelo las recibe de forma automática por MQTT. |
| Capacidad de origen | CAP-01 — Supervisión en vivo de la zona de toboganes |
| Usuario beneficiario | Operador de sala de bombas |
| Prioridad | Imprescindible |
| Componente(s) | ACT (Activo simulado (simulador/): planta EPANET con verdad oculta, instrumentos, enclavamientos y panel local), BRK (Bróker MQTT (broker/): autenticación, ACL por tópico, TLS), CON (Conector MQTT único del gemelo (live/connector.py)) |
| Criterio de aceptación (medible) | Mensajes perdidos por secuencia = 0 en operación normal; 27 tags presentes en /api/vivo/estado |
| Método de verificación | Prueba de extremo a extremo |
| Prueba(s) | E2E-01, test_vqk_rechaza_mensajes_mal_formados, docs/evidencias/estabilidad.json |

### REQ-02

*Tabla 12. REQ-02. Fuente: elaboración propia a partir del repositorio.*

| Campo | Valor |
|---|---|
| Enunciado | Cada lectura llega con estructura V/Q/K y marca temporal UTC ISO 8601 de origen; los mensajes que no la cumplen se rechazan sin detener el conector. |
| Capacidad de origen | CAP-01 — Supervisión en vivo de la zona de toboganes |
| Usuario beneficiario | Operador de sala de bombas |
| Prioridad | Imprescindible |
| Componente(s) | CON (Conector MQTT único del gemelo (live/connector.py)), CAL (Evaluación de la calidad del dato (live/engine.py, ingesta)) |
| Criterio de aceptación (medible) | Mensaje mal formado -> rechazado y registrado en el lago; el resto se procesa |
| Método de verificación | Prueba automática |
| Prueba(s) | test_vqk_rechaza_mensajes_mal_formados, test_lago_guarda_en_bruto_antes_de_procesar_incluso_rechazados |

### REQ-03

*Tabla 13. REQ-03. Fuente: elaboración propia a partir del repositorio.*

| Campo | Valor |
|---|---|
| Enunciado | El gemelo evalúa la calidad del dato: fuera de rango -> BAD; sin actualizar en 3 periodos -> BAD; 15 lecturas idénticas -> UNCERTAIN; activo desconectado -> BAD. |
| Capacidad de origen | CAP-01 — Supervisión en vivo de la zona de toboganes |
| Usuario beneficiario | Operador de sala de bombas |
| Prioridad | Imprescindible |
| Componente(s) | CAL (Evaluación de la calidad del dato (live/engine.py, ingesta)) |
| Criterio de aceptación (medible) | Cada regla produce la calidad y el motivo indicados |
| Método de verificación | Prueba automática |
| Prueba(s) | test_calidad_fuera_de_rango_y_dato_obsoleto, test_sensor_congelado_se_detecta_por_calidad, test_activo_desconectado_marca_todo_bad_y_suspende_diagnostico |

### REQ-04

*Tabla 14. REQ-04. Fuente: elaboración propia a partir del repositorio.*

| Campo | Valor |
|---|---|
| Enunciado | El operador ve en el panel, con un retardo inferior a 5 s, el valor, la calidad, la edad y el valor esperado por el modelo de cada señal. |
| Capacidad de origen | CAP-01 — Supervisión en vivo de la zona de toboganes |
| Usuario beneficiario | Operador de sala de bombas |
| Prioridad | Imprescindible |
| Componente(s) | UI (Dashboard y escena 3D (frontend/)), API (API FastAPI, roles y suscripción SSE (api/)) |
| Criterio de aceptación (medible) | Suscripción SSE con foto cada 1 s; edad mostrada < 5 s con el activo en línea |
| Método de verificación | Prueba de extremo a extremo |
| Prueba(s) | E2E-01, test_frontend_y_figuras_servidos |

### REQ-05

*Tabla 15. REQ-05. Fuente: elaboración propia a partir del repositorio.*

| Campo | Valor |
|---|---|
| Enunciado | El modelo hidráulico reproduce el caso base: caudal de diseño de cada tobogán ±5 % y conservación de la masa. |
| Capacidad de origen | CAP-01 — Supervisión en vivo de la zona de toboganes |
| Usuario beneficiario | Operador de sala de bombas |
| Prioridad | Imprescindible |
| Componente(s) | HID (Modelo hidráulico M-HID (EPANET 2.2) y su calibración) |
| Criterio de aceptación (medible) | 28/25/50 L/s ±5 %; continuidad < 0,01 L/s |
| Método de verificación | Prueba automática |
| Prueba(s) | test_caso_base_entrega_caudal_de_diseno, test_continuidad_y_ecuacion_de_energia, test_inp_base_se_abre_y_ejecuta_sin_errores |

### REQ-06

*Tabla 16. REQ-06. Fuente: elaboración propia a partir del repositorio.*

| Campo | Valor |
|---|---|
| Enunciado | El modelo hidráulico calibrado predice las medidas del activo en configuraciones NO usadas para calibrar dentro de los criterios declarados. |
| Capacidad de origen | CAP-01 — Supervisión en vivo de la zona de toboganes |
| Usuario beneficiario | Operador de sala de bombas |
| Prioridad | Imprescindible |
| Componente(s) | HID (Modelo hidráulico M-HID (EPANET 2.2) y su calibración) |
| Criterio de aceptación (medible) | RMSE validación: caudal tobogán ≤ 1,0 L/s; total ≤ 2,0 L/s; presión ≤ 0,5 m; potencia ≤ 1,0 kW |
| Método de verificación | Análisis |
| Prueba(s) | test_m_hid_calibrado_cumple_criterios_en_validacion_independiente |

### REQ-07

*Tabla 17. REQ-07. Fuente: elaboración propia a partir del repositorio.*

| Campo | Valor |
|---|---|
| Enunciado | El modelo de bomba predice la curva H-Q de un rodete no usado en el ajuste con datos reales del fabricante. |
| Capacidad de origen | CAP-05 — Análisis «qué pasaría si» y apoyo a la inversión |
| Usuario beneficiario | Dirección técnica del parque |
| Prioridad | Imprescindible |
| Componente(s) | BOM (Modelo de bomba M-BOMBA (pump_model.py)) |
| Criterio de aceptación (medible) | Error máximo ≤ 5 % de H en los 9 puntos del rodete de validación |
| Método de verificación | Análisis |
| Prueba(s) | test_m_bomba_validada_con_datos_reales_de_catalogo, test_curva_lowara_extraida_coincide_con_lecturas_de_la_grafica |

### REQ-08

*Tabla 18. REQ-08. Fuente: elaboración propia a partir del repositorio.*

| Campo | Valor |
|---|---|
| Enunciado | En operación normal el gemelo no genera alarmas de diagnóstico. |
| Capacidad de origen | CAP-02 — Detección y diagnóstico de anomalías ligadas a modos de fallo |
| Usuario beneficiario | Jefe de mantenimiento |
| Prioridad | Imprescindible |
| Componente(s) | DIA (Detección y diagnóstico en vivo (live/engine.py) y modelos M0/M1/M2 (detection.py)) |
| Criterio de aceptación (medible) | 0 ciclos con diagnóstico anómalo en 40 ciclos (prueba), en 60 s (E2E) y en 10 min de operación continua (estabilidad) |
| Método de verificación | Prueba automática |
| Prueba(s) | test_operacion_normal_sin_falsas_alarmas, E2E-01, docs/evidencias/estabilidad.json |

### REQ-09

*Tabla 19. REQ-09. Fuente: elaboración propia a partir del repositorio.*

| Campo | Valor |
|---|---|
| Enunciado | Una fuga en el ramal A se diagnostica como tal y el gemelo estima su caudal, que ningún sensor mide. |
| Capacidad de origen | CAP-02 — Detección y diagnóstico de anomalías ligadas a modos de fallo |
| Usuario beneficiario | Jefe de mantenimiento |
| Prioridad | Imprescindible |
| Componente(s) | DIA (Detección y diagnóstico en vivo (live/engine.py) y modelos M0/M1/M2 (detection.py)), HID (Modelo hidráulico M-HID (EPANET 2.2) y su calibración) |
| Criterio de aceptación (medible) | Diagnóstico «fuga_ramal_A» en < 60 s; error de la estimación del caudal de fuga < 25 % |
| Método de verificación | Prueba automática |
| Prueba(s) | test_fuga_ramal_A_se_diagnostica_y_se_estima, E2E-03 |

### REQ-10

*Tabla 20. REQ-10. Fuente: elaboración propia a partir del repositorio.*

| Campo | Valor |
|---|---|
| Enunciado | Un instrumento congelado se detecta y se excluye del diagnóstico, con alerta a mantenimiento. |
| Capacidad de origen | CAP-02 — Detección y diagnóstico de anomalías ligadas a modos de fallo |
| Usuario beneficiario | Jefe de mantenimiento |
| Prioridad | Imprescindible |
| Componente(s) | DIA (Detección y diagnóstico en vivo (live/engine.py) y modelos M0/M1/M2 (detection.py)), CAL (Evaluación de la calidad del dato (live/engine.py, ingesta)) |
| Criterio de aceptación (medible) | Motivo «posible_congelado» y alerta sensor_<tag> activas |
| Método de verificación | Prueba automática |
| Prueba(s) | test_sensor_congelado_se_detecta_por_calidad, test_sensor_congelado_se_detecta, E2E-04 |

### REQ-11

*Tabla 21. REQ-11. Fuente: elaboración propia a partir del repositorio.*

| Campo | Valor |
|---|---|
| Enunciado | La detección por residuos del modelo (M1) supera a las reglas de umbral (M0) en datos sintéticos con división por episodio. |
| Capacidad de origen | CAP-02 — Detección y diagnóstico de anomalías ligadas a modos de fallo |
| Usuario beneficiario | Jefe de mantenimiento |
| Prioridad | Imprescindible |
| Componente(s) | DIA (Detección y diagnóstico en vivo (live/engine.py) y modelos M0/M1/M2 (detection.py)) |
| Criterio de aceptación (medible) | F1(M1) > F1(M0); sin fuga de información entre entrenamiento y prueba |
| Método de verificación | Análisis |
| Prueba(s) | test_ia_metricas_calculadas_y_m1_supera_a_m0, test_ia_division_por_episodio_sin_fuga_de_informacion |

### REQ-12

*Tabla 22. REQ-12. Fuente: elaboración propia a partir del repositorio.*

| Campo | Valor |
|---|---|
| Enunciado | El diagnóstico localiza el elemento afectado en la jerarquía de la maqueta y lista sus tags relacionados. |
| Capacidad de origen | CAP-02 — Detección y diagnóstico de anomalías ligadas a modos de fallo |
| Usuario beneficiario | Jefe de mantenimiento |
| Prioridad | Deseable |
| Componente(s) | DIA (Detección y diagnóstico en vivo (live/engine.py) y modelos M0/M1/M2 (detection.py)), MAQ (Maqueta digital (maqueta/)) |
| Criterio de aceptación (medible) | Para una fuga, la ruta termina en RAMAL-A |
| Método de verificación | Prueba automática |
| Prueba(s) | test_fuga_ramal_A_se_diagnostica_y_se_estima |

### REQ-13

*Tabla 23. REQ-13. Fuente: elaboración propia a partir del repositorio.*

| Campo | Valor |
|---|---|
| Enunciado | El motor de decisión nunca recomienda una opción que viole una restricción dura, aunque consuma menos energía. |
| Capacidad de origen | CAP-03 — Recomendación operativa ante averías y lazo de retorno supervisado |
| Usuario beneficiario | Operador de sala de bombas |
| Prioridad | Imprescindible |
| Componente(s) | DEC (Motor de decisión con restricciones duras (decision.py)) |
| Criterio de aceptación (medible) | Opción elegida admisible; sin opción admisible -> PARADA / REVISIÓN |
| Método de verificación | Prueba automática |
| Prueba(s) | test_nunca_elige_inviable_aunque_gaste_menos, test_sin_solucion_admisible_recomienda_parar |

### REQ-14

*Tabla 24. REQ-14. Fuente: elaboración propia a partir del repositorio.*

| Campo | Valor |
|---|---|
| Enunciado | Ante el disparo de P1 el gemelo propone, en menos de 30 s, la mejor configuración con la reserva calculada con EPANET. |
| Capacidad de origen | CAP-03 — Recomendación operativa ante averías y lazo de retorno supervisado |
| Usuario beneficiario | Operador de sala de bombas |
| Prioridad | Imprescindible |
| Componente(s) | DEC (Motor de decisión con restricciones duras (decision.py)), DIA (Detección y diagnóstico en vivo (live/engine.py) y modelos M0/M1/M2 (detection.py)) |
| Criterio de aceptación (medible) | Recomendación con P2 y dos toboganes dentro de su ventana |
| Método de verificación | Prueba automática |
| Prueba(s) | test_disparo_P1_genera_recomendacion_y_el_lazo_la_ejecuta, test_con_p2_gana_una_opcion_admisible_y_tres_toboganes_es_inviable, E2E-02 |

### REQ-15

*Tabla 25. REQ-15. Fuente: elaboración propia a partir del repositorio.*

| Campo | Valor |
|---|---|
| Enunciado | El operador puede aplicar la recomendación; el comando viaja al activo, este responde y todo queda auditado. |
| Capacidad de origen | CAP-03 — Recomendación operativa ante averías y lazo de retorno supervisado |
| Usuario beneficiario | Operador de sala de bombas |
| Prioridad | Imprescindible |
| Componente(s) | API (API FastAPI, roles y suscripción SSE (api/)), CON (Conector MQTT único del gemelo (live/connector.py)), ACT (Activo simulado (simulador/): planta EPANET con verdad oculta, instrumentos, enclavamientos y panel local) |
| Criterio de aceptación (medible) | Estado de la recomendación «aplicada» tras la respuesta EJECUTADO; entrada en auditoria.jsonl |
| Método de verificación | Prueba de extremo a extremo |
| Prueba(s) | E2E-02, E2E-03, test_disparo_P1_genera_recomendacion_y_el_lazo_la_ejecuta |

### REQ-16

*Tabla 26. REQ-16. Fuente: elaboración propia a partir del repositorio.*

| Campo | Valor |
|---|---|
| Enunciado | El activo aplica sus propios enclavamientos: no arranca una bomba disparada ni la rearma sin confirmación en campo. |
| Capacidad de origen | CAP-03 — Recomendación operativa ante averías y lazo de retorno supervisado |
| Usuario beneficiario | Operador de sala de bombas |
| Prioridad | Imprescindible |
| Componente(s) | ACT (Activo simulado (simulador/): planta EPANET con verdad oculta, instrumentos, enclavamientos y panel local) |
| Criterio de aceptación (medible) | Comandos inseguros -> RECHAZADO con motivo |
| Método de verificación | Prueba automática |
| Prueba(s) | test_enclavamientos_del_activo, E2E-02 |

### REQ-17

*Tabla 27. REQ-17. Fuente: elaboración propia a partir del repositorio.*

| Campo | Valor |
|---|---|
| Enunciado | Sin datos fiables (activo desconectado o sensor esencial no fiable) el gemelo no recomienda operar. |
| Capacidad de origen | CAP-03 — Recomendación operativa ante averías y lazo de retorno supervisado |
| Usuario beneficiario | Operador de sala de bombas |
| Prioridad | Imprescindible |
| Componente(s) | DEC (Motor de decisión con restricciones duras (decision.py)), CAL (Evaluación de la calidad del dato (live/engine.py, ingesta)) |
| Criterio de aceptación (medible) | Recomendación suspendida o PARADA / REVISIÓN |
| Método de verificación | Prueba automática |
| Prueba(s) | test_sensor_esencial_averiado_recomienda_parar, test_activo_desconectado_marca_todo_bad_y_suspende_diagnostico, E2E-05 |

### REQ-18

*Tabla 28. REQ-18. Fuente: elaboración propia a partir del repositorio.*

| Campo | Valor |
|---|---|
| Enunciado | Las lecturas de cloro, pH y turbidez fuera del valor paramétrico o en condición de cierre (RD 742/2013, anexo I) generan una alerta dirigida al responsable de calidad. |
| Capacidad de origen | CAP-04 — Vigilancia de la calidad del agua del vaso |
| Usuario beneficiario | Responsable de calidad del agua |
| Prioridad | Imprescindible |
| Componente(s) | DIA (Detección y diagnóstico en vivo (live/engine.py) y modelos M0/M1/M2 (detection.py)) |
| Criterio de aceptación (medible) | Alerta con destinatario «Responsable de calidad del agua» y referencia normativa |
| Método de verificación | Prueba automática |
| Prueba(s) | test_calidad_agua_alerta_al_responsable, test_alarmas_de_calidad_con_umbrales_del_rd742, E2E-07 |

### REQ-19

*Tabla 29. REQ-19. Fuente: elaboración propia a partir del repositorio.*

| Campo | Valor |
|---|---|
| Enunciado | Los diez escenarios S00-S09 son reproducibles y guardan .inp, .rpt, serie, KPI y explicación. |
| Capacidad de origen | CAP-05 — Análisis «qué pasaría si» y apoyo a la inversión |
| Usuario beneficiario | Dirección técnica del parque |
| Prioridad | Imprescindible |
| Componente(s) | ESC (Escenarios S00-S09 y análisis (scenarios*.py, analysis.py)) |
| Criterio de aceptación (medible) | Misma configuración -> mismo resultado; ficheros presentes |
| Método de verificación | Prueba automática |
| Prueba(s) | test_cada_escenario_tiene_ficha_kpis_y_explicacion, test_reproducibilidad_misma_configuracion_mismo_resultado, test_escenarios_eps_guardan_inp_rpt_y_serie |

### REQ-20

*Tabla 30. REQ-20. Fuente: elaboración propia a partir del repositorio.*

| Campo | Valor |
|---|---|
| Enunciado | El usuario puede calcular con EPANET una configuración cualquiera desde el laboratorio y obtener la respuesta en < 5 s. |
| Capacidad de origen | CAP-05 — Análisis «qué pasaría si» y apoyo a la inversión |
| Usuario beneficiario | Dirección técnica del parque |
| Prioridad | Imprescindible |
| Componente(s) | API (API FastAPI, roles y suscripción SSE (api/)), HID (Modelo hidráulico M-HID (EPANET 2.2) y su calibración) |
| Criterio de aceptación (medible) | /api/simulate responde y coincide con el caso base |
| Método de verificación | Prueba automática |
| Prueba(s) | test_simulate_instante_coincide_con_caso_base, test_simulate_parar_p1_cambia_resultado, test_entradas_invalidas_dan_error_controlado |

### REQ-21

*Tabla 31. REQ-21. Fuente: elaboración propia a partir del repositorio.*

| Campo | Valor |
|---|---|
| Enunciado | AquaBot responde con cifras citando escenario y fichero y dice «no lo sabemos» cuando no hay dato. |
| Capacidad de origen | CAP-05 — Análisis «qué pasaría si» y apoyo a la inversión |
| Usuario beneficiario | Dirección técnica del parque |
| Prioridad | Deseable |
| Componente(s) | BOT (Asistente AquaBot (aquabot.py)) |
| Criterio de aceptación (medible) | Prueba de veracidad superada |
| Método de verificación | Prueba automática |
| Prueba(s) | test_aquabot_veracidad, test_aquabot_escenario_inexistente_dice_no_sabemos, test_aquabot_cita_escenario_y_fichero |

### REQ-22

*Tabla 32. REQ-22. Fuente: elaboración propia a partir del repositorio.*

| Campo | Valor |
|---|---|
| Enunciado | Todo mensaje se guarda en bruto en el lago antes de procesarse; el histórico procesado se consulta por tag y ventana temporal. |
| Capacidad de origen | CAP-06 — Gestión, seguridad y trazabilidad del dato |
| Usuario beneficiario | Administrador del gemelo |
| Prioridad | Imprescindible |
| Componente(s) | LAG (Lago de datos e histórico (live/lake.py)), CON (Conector MQTT único del gemelo (live/connector.py)) |
| Criterio de aceptación (medible) | Fichero raw/AAAA-MM-DD.jsonl con aceptados y rechazados; /api/vivo/historico responde |
| Método de verificación | Prueba automática |
| Prueba(s) | test_lago_guarda_en_bruto_antes_de_procesar_incluso_rechazados, test_dato_reenviado_tras_corte_va_al_historico_sin_pisar_el_actual |

### REQ-23

*Tabla 33. REQ-23. Fuente: elaboración propia a partir del repositorio.*

| Campo | Valor |
|---|---|
| Enunciado | Tras un corte de comunicaciones el activo reenvía lo almacenado con su marca temporal original y el gemelo lo incorpora al histórico sin alterar el estado actual. |
| Capacidad de origen | CAP-06 — Gestión, seguridad y trazabilidad del dato |
| Usuario beneficiario | Administrador del gemelo |
| Prioridad | Imprescindible |
| Componente(s) | ACT (Activo simulado (simulador/): planta EPANET con verdad oculta, instrumentos, enclavamientos y panel local), CON (Conector MQTT único del gemelo (live/connector.py)), LAG (Lago de datos e histórico (live/lake.py)) |
| Criterio de aceptación (medible) | Lecturas «retrasado» en el histórico tras el corte; estado GOOD tras reconectar |
| Método de verificación | Prueba de extremo a extremo |
| Prueba(s) | E2E-05, test_dato_reenviado_tras_corte_va_al_historico_sin_pisar_el_actual |

### REQ-24

*Tabla 34. REQ-24. Fuente: elaboración propia a partir del repositorio.*

| Campo | Valor |
|---|---|
| Enunciado | El bróker exige usuario y contraseña (hash Argon2), aplica ACL por tópico y ofrece TLS. |
| Capacidad de origen | CAP-06 — Gestión, seguridad y trazabilidad del dato |
| Usuario beneficiario | Administrador del gemelo |
| Prioridad | Imprescindible |
| Componente(s) | BRK (Bróker MQTT (broker/): autenticación, ACL por tópico, TLS) |
| Criterio de aceptación (medible) | Anónimo y contraseña errónea rechazados; el activo no puede publicar comandos ni el gemelo medidas |
| Método de verificación | Inspección |
| Prueba(s) | docs/evidencias/prueba_broker_acl.txt |

### REQ-25

*Tabla 35. REQ-25. Fuente: elaboración propia a partir del repositorio.*

| Campo | Valor |
|---|---|
| Enunciado | Las acciones sobre el activo exigen rol OPERADOR; recargar la calibración, rol ADMIN. |
| Capacidad de origen | CAP-06 — Gestión, seguridad y trazabilidad del dato |
| Usuario beneficiario | Administrador del gemelo |
| Prioridad | Imprescindible |
| Componente(s) | API (API FastAPI, roles y suscripción SSE (api/)) |
| Criterio de aceptación (medible) | Sin token -> 401; LECTOR -> 403 |
| Método de verificación | Prueba automática |
| Prueba(s) | test_api_vivo_exige_roles, E2E-06 |

### REQ-26

*Tabla 36. REQ-26. Fuente: elaboración propia a partir del repositorio.*

| Campo | Valor |
|---|---|
| Enunciado | Todo parámetro del modelo tiene clase de dato (A/B/C) y fuente; sin procedencia no se genera el modelo. |
| Capacidad de origen | CAP-06 — Gestión, seguridad y trazabilidad del dato |
| Usuario beneficiario | Administrador del gemelo |
| Prioridad | Imprescindible |
| Componente(s) | HID (Modelo hidráulico M-HID (EPANET 2.2) y su calibración), ESC (Escenarios S00-S09 y análisis (scenarios*.py, analysis.py)) |
| Criterio de aceptación (medible) | Parámetro sin fuente -> error |
| Método de verificación | Prueba automática |
| Prueba(s) | test_todos_los_parametros_tienen_procedencia_y_fuente_registrada, test_parametro_sin_fuente_bloquea, test_hipotesis_no_puede_ser_clase_A |

### REQ-27

*Tabla 37. REQ-27. Fuente: elaboración propia a partir del repositorio.*

| Campo | Valor |
|---|---|
| Enunciado | El gemelo no tiene acceso a los parámetros ocultos del activo simulado: los estima calibrando. |
| Capacidad de origen | CAP-06 — Gestión, seguridad y trazabilidad del dato |
| Usuario beneficiario | Administrador del gemelo |
| Prioridad | Imprescindible |
| Componente(s) | ACT (Activo simulado (simulador/): planta EPANET con verdad oculta, instrumentos, enclavamientos y panel local), HID (Modelo hidráulico M-HID (EPANET 2.2) y su calibración) |
| Criterio de aceptación (medible) | Ningún módulo del gemelo referencia el fichero de verdad oculta |
| Método de verificación | Inspección |
| Prueba(s) | test_gemelo_no_lee_la_verdad_oculta_del_activo |

### REQ-28

*Tabla 38. REQ-28. Fuente: elaboración propia a partir del repositorio.*

| Campo | Valor |
|---|---|
| Enunciado | La maqueta digital (glTF) usa los mismos identificadores que el modelo y el catálogo y enlaza cada elemento con sus tags. |
| Capacidad de origen | CAP-01 — Supervisión en vivo de la zona de toboganes |
| Usuario beneficiario | Operador de sala de bombas |
| Prioridad | Deseable |
| Componente(s) | MAQ (Maqueta digital (maqueta/)), UI (Dashboard y escena 3D (frontend/)) |
| Criterio de aceptación (medible) | Todos los tramos del modelo y todos los instrumentos están en el .glb con sus tags |
| Método de verificación | Prueba automática |
| Prueba(s) | test_maqueta_glb_ids_y_tags_coinciden, test_ids_de_red_coinciden_con_el_inp |

### REQ-29

*Tabla 39. REQ-29. Fuente: elaboración propia a partir del repositorio.*

| Campo | Valor |
|---|---|
| Enunciado | El sistema completo se levanta con una sola orden (scripts/arrancar_todo.sh o docker compose up) y se para de forma ordenada. |
| Capacidad de origen | CAP-07 — Despliegue, operación y sostenimiento |
| Usuario beneficiario | Administrador del gemelo |
| Prioridad | Imprescindible |
| Componente(s) | DEP (Despliegue y procedimientos (Dockerfile, docker-compose*, scripts/)) |
| Criterio de aceptación (medible) | Tres servicios en marcha y /api/health con gemelo_vivo.activo = online |
| Método de verificación | Inspección |
| Prueba(s) | E2E-01, docs/evidencias/despliegue_limpio.txt, docs/evidencias/docker_linux.txt |

### REQ-30

*Tabla 40. REQ-30. Fuente: elaboración propia a partir del repositorio.*

| Campo | Valor |
|---|---|
| Enunciado | Existen procedimientos probados de copia de seguridad y restauración del lago, el histórico y la calibración. |
| Capacidad de origen | CAP-07 — Despliegue, operación y sostenimiento |
| Usuario beneficiario | Administrador del gemelo |
| Prioridad | Imprescindible |
| Componente(s) | DEP (Despliegue y procedimientos (Dockerfile, docker-compose*, scripts/)) |
| Criterio de aceptación (medible) | Copia con SHA-256 verificada y restauración con el mismo número de lecturas |
| Método de verificación | Inspección |
| Prueba(s) | docs/evidencias/copia_restauracion.txt |

### REQ-31

*Tabla 41. REQ-31. Fuente: elaboración propia a partir del repositorio.*

| Campo | Valor |
|---|---|
| Enunciado | El modelo se recalibra con un procedimiento reproducible (campaña) y el gemelo carga la nueva calibración sin reiniciarse. |
| Capacidad de origen | CAP-07 — Despliegue, operación y sostenimiento |
| Usuario beneficiario | Administrador del gemelo |
| Prioridad | Deseable |
| Componente(s) | DEP (Despliegue y procedimientos (Dockerfile, docker-compose*, scripts/)), HID (Modelo hidráulico M-HID (EPANET 2.2) y su calibración) |
| Criterio de aceptación (medible) | scripts/campana_calibracion.py genera model/calibracion_activo.yaml y /api/vivo/calibracion/recargar lo aplica |
| Método de verificación | Inspección |
| Prueba(s) | test_m_hid_calibrado_cumple_criterios_en_validacion_independiente |

### REQ-32

*Tabla 42. REQ-32. Fuente: elaboración propia a partir del repositorio.*

| Campo | Valor |
|---|---|
| Enunciado | El despliegue funciona en una máquina distinta de la de desarrollo. |
| Capacidad de origen | CAP-07 — Despliegue, operación y sostenimiento |
| Usuario beneficiario | Administrador del gemelo |
| Prioridad | Deseable |
| Componente(s) | DEP (Despliegue y procedimientos (Dockerfile, docker-compose*, scripts/)) |
| Criterio de aceptación (medible) | Instalación desde cero, pruebas, E2E y Docker superados en una máquina distinta (runner Ubuntu x86-64 de GitHub). Además: instalación limpia y contenedores Linux en el equipo de desarrollo |
| Método de verificación | Inspección |
| Prueba(s) | docs/evidencias/ci_github.txt, docs/evidencias/despliegue_limpio.txt, docs/evidencias/docker_linux.txt, docs/evidencias/criterio_profesor_despliegue.txt |


# 3. Arquitectura y documento de diseño

## 3.1 Objeto

El concepto de operación explica para qué sirve el gemelo. Este documento, en cambio, describe **cómo está construido** AquaTwin Sentinel. Recorre su organización en capas, sus componentes, los equipos en los que se ejecuta, la forma en que se comunican las piezas entre sí y con el exterior, los flujos de funcionamiento, las tecnologías elegidas y las alternativas que descartamos.

Todo lo descrito existe realmente en el repositorio del proyecto. Para que cualquiera pueda comprobarlo, la tabla del § 3.11 enlaza cada componente con su código y con las pruebas que lo verifican.

## 3.2 Principios de diseño aplicados

Antes de construir, fijamos una serie de principios. Son reglas generales que guían todas las decisiones posteriores y que, además, se pueden comprobar en el código:

*Tabla 43. 3.2 Principios de diseño aplicados. Fuente: elaboración propia a partir del repositorio.*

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

![Fig. 2](../docs/cap7/figuras/fig2_arquitectura.png)

*Fig. 2. Arquitectura por capas. Fuente: elaboración propia.*

*Tabla 44. 3.3 Arquitectura por capas. Fuente: elaboración propia a partir del repositorio.*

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

*Tabla 45. 3.4 Descomposición hardware / software (despliegue). Fuente: elaboración propia a partir del repositorio.*

| Nodo | Hardware (prototipo) | Hardware (planta real, propuesto) | Procesos | Puertos |
|---|---|---|---|---|
| N1 Activo | Mismo ordenador (proceso aparte) o contenedor `activo` | PLC de la sala de bombas + pasarela MQTT (fuera del alcance) | `simulador/servicio.py` (uvicorn) | 8766 (panel local, solo en desarrollo) |
| N2 Bróker | Proceso o contenedor `broker` | Servidor en la red OT, dentro de la DMZ industrial | `broker/broker.py` (amqtt) | 1883 (solo desarrollo, en el propio equipo), 8883 con TLS |
| N3 Gemelo | Proceso o contenedor `gemelo` | Servidor en la red IT del parque | `aquatwin.api.main` (uvicorn) + hilos del conector y del ciclo | 8765 HTTP |
| N4 Cliente | Navegador del operador | Puesto de control o tableta | Panel (HTML + JS) | — |

Lo hemos probado en macOS 27 (procesador Apple Silicon) con Python 3.11.5. Los recursos que necesita son modestos: 1 núcleo de procesador y menos de 400 MB de memoria para los tres procesos. Asimismo, el motor de decisión evalúa 14 opciones en menos de 1 segundo.

## 3.5 Componentes

Cada componente es una pieza de software con una responsabilidad concreta. Usamos códigos de tres letras para referirnos a ellos en los requisitos y en las matrices:

*Tabla 46. 3.5 Componentes. Fuente: elaboración propia a partir del repositorio.*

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

*Tabla 47. 3.6 Interfaces internas. Fuente: elaboración propia a partir del repositorio.*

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

*Tabla 48. 3.7 Interfaces externas. Fuente: elaboración propia a partir del repositorio.*

| ID | Sistema externo | Protocolo | Especificación |
|---|---|---|---|
| IF-E1 | Planta (real o simulada) | MQTT 3.1.1, entrega garantizada al menos una vez (QoS 1), cifrado TLS opcional u obligatorio | Documento 4 (temas, formato de mensajes, órdenes, seguridad, desconexión) |
| IF-E2 | Usuarios | Navegador web y API con clave | Documento 4 § 4.3 y la documentación automática en `/docs` (OpenAPI) |
| IF-E3 | Servicio de modelo de lenguaje (opcional y desactivado por defecto) | HTTPS | `aquabot.py`; AquaBot funciona entero sin conexión |

## 3.8 Flujos de ejecución

Un **flujo de ejecución** describe paso a paso qué ocurre, y en qué orden, ante una situación concreta.

**F1 · Del dato de la planta al usuario (cada 2 s).** La planta publica una medida; el bróker la entrega al conector; el conector la guarda en bruto y la pasa al gemelo; este evalúa su calidad, la compara con EPANET y actualiza la foto que ve el operador.

![Fig. 3](../docs/cap7/figuras/fig3_flujo_datos.png)

*Fig. 3. Flujo de datos. Fuente: elaboración propia.*

**F2 · Lazo de retorno ante una avería.** Salta la protección de P1; el gemelo avisa y pide al motor de decisión la mejor opción; el operador la confirma; la orden viaja a la planta, que comprueba sus protecciones y la ejecuta.

![Fig. 4](../docs/cap7/figuras/fig4_lazo_retorno.png)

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

*Tabla 49. 3.9 Pila tecnológica y justificación. Fuente: elaboración propia a partir del repositorio.*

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

*Tabla 50. 3.10 Alternativas descartadas. Fuente: elaboración propia a partir del repositorio.*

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

*Tabla 51. 3.11 Correspondencia entre el diseño y la implementación. Fuente: elaboración propia a partir del repositorio.*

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

*Tabla 52. 3.12 Modelo de datos. Fuente: elaboración propia a partir del repositorio.*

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

*Tabla 53. 3.14 Algoritmo del ciclo del gemelo (cada 2 s). Fuente: elaboración propia a partir del repositorio.*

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

*Tabla 54. 3.15 Tolerancia a fallos y gestión de errores. Fuente: elaboración propia a partir del repositorio.*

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

*Tabla 55. 3.16 Diseño de seguridad (modelo de amenazas simplificado). Fuente: elaboración propia a partir del repositorio.*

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

*Tabla 56. 3.17 Configuración y entornos. Fuente: elaboración propia a partir del repositorio.*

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

*Tabla 57. 3.18 Despliegue en una planta real y relación con los estándares. Fuente: elaboración propia a partir del repositorio.*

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

*Tabla 58. 3.19 Riesgos técnicos y mitigación. Fuente: elaboración propia a partir del repositorio.*

| Riesgo | Mitigación |
|---|---|
| El modelo solo se ha calibrado frente al simulador | Se valida con configuraciones independientes, y la campaña de calibración puede reutilizarse tal cual con datos de una planta real (documento 6) |
| Un bróker escrito en Python es menos maduro | En producción, Mosquitto; además, la prueba de permisos se repite en cada despliegue |
| Relojes desincronizados entre la planta y el gemelo | Cada medida lleva la hora de origen, existe una regla de desfase y en producción se sincronizarían por NTP (documento 4) |
| Ciclo lento si hubiera muchas configuraciones | Los resultados de EPANET se guardan por configuración (unos 10 ms por cálculo nuevo) |


# 4. Especificación de interfaces y calidad del dato

Este documento define con precisión **cómo se comunica el gemelo con el exterior** y **cómo decide si puede fiarse de cada dato que recibe**. Ambas cosas son críticas. Si la comunicación no está bien definida, dos sistemas no se entienden; y si no se controla la calidad del dato, el gemelo podría tomar decisiones a partir de lecturas erróneas.

Para cada sistema externo redactamos una **ficha** que resume todo lo necesario para conectarse a él. Por su parte, la lista completa de las 27 señales (el **catálogo de tags**, donde un *tag* es el nombre único de cada señal, como «FT-A» para el caudal del tobogán A) está en el apartado 4b y se genera automáticamente desde `config/catalogo_tags.yaml`.

## 4.1 Ficha IF-E1 · Planta (zona de toboganes) ↔ gemelo

*Tabla 59. 4.1 Ficha IF-E1 · Planta (zona de toboganes) ↔ gemelo. Fuente: elaboración propia a partir del repositorio.*

| Campo | Valor y explicación |
|---|---|
| Sistema externo | En una instalación real, el autómata (PLC) o la pasarela de la sala de bombas; en el prototipo, la **planta simulada** (`simulador/`) |
| Protocolo | MQTT 3.1.1 sobre TCP. Con cifrado TLS 1.2 o superior en el puerto 8883 (obligatorio en producción); el puerto 1883, sin cifrar, solo se usa en desarrollo y dentro del propio equipo |
| Patrón de comunicación | Publicación/suscripción a través de un intermediario, el **bróker**: la planta publica sus datos en él y el gemelo se suscribe para recibirlos. En el gemelo, un único conector (`ConectorMQTT`) gestiona toda la comunicación |
| Garantía de entrega (QoS) | Nivel 1, «al menos una vez», en medidas, estados y órdenes: ningún mensaje se pierde, aunque alguno podría llegar repetido. Los duplicados no causan problemas, porque cada lectura se identifica por su señal y su hora |
| Mensajes retenidos | Los estados, las alarmas y `sistema/estado` se publican como **retenidos**: el bróker guarda el último y se lo entrega a quien se conecte después, de modo que el gemelo tiene una foto completa nada más conectarse. Las medidas no se retienen |
| Frecuencia | Todas las señales cada **2 segundos**. Esto supone unos 13,5 mensajes por segundo, es decir, alrededor de 1,2 millones al día |
| Nombres de los temas | `aquapark/galicia/zona-toboganes/<clase>/<tag>`, con clase igual a medidas, estados o alarmas, además de `sistema/estado`, `comandos/solicitud` y `comandos/respuesta`. Esta jerarquía sigue la idea de un **espacio unificado de nombres** (UNS), en el que la estructura de los temas refleja la de la planta |
| Codificación | JSON (texto estructurado) en UTF-8 |
| Reloj | Cada dato lleva la hora en que se midió (hora de **origen**), en UTC y en formato ISO 8601 con milisegundos. En producción, la planta y el gemelo se sincronizarían con la misma fuente horaria (NTP), y aun así el gemelo vigila el desfase (§ 4.4) |

### 4.1.1 Mensaje de medida o de estado: valor, calidad, clave y hora

Cada mensaje sigue una estructura fija que llamamos **V/Q/K**: **v**alor, calidad (*quality*) y clave (*key*), más la hora. Por ejemplo:

```json
{"k": "FT-A", "v": 28.04, "q": "GOOD", "t": "2026-11-30T16:23:22.762Z", "u": "L/s", "seq": 704, "src": "planta-sim-01"}
```

Este mensaje dice que el caudalímetro del tobogán A marcaba 28,04 L/s, con calidad buena, a las 16:23:22.762 (UTC), y que es el mensaje número 704 que envía la planta.

*Tabla 60. 4.1.1 Mensaje de medida o de estado: valor, calidad, clave y hora. Fuente: elaboración propia a partir del repositorio.*

| Campo | Significado | Reglas |
|---|---|---|
| `k` (clave) | Nombre de la señal en el catálogo | Debe existir en el catálogo; si no, el mensaje se rechaza |
| `v` (valor) | Valor numérico, en la unidad del catálogo | Vale `null` si el instrumento no da señal |
| `q` (calidad en origen) | `GOOD` (fiable) · `UNCERTAIN` (dudosa) · `BAD` (errónea), igual que en el estándar industrial OPC UA | El gemelo **nunca la mejora**: solo puede empeorarla si detecta un problema |
| `t` | Hora a la que se tomó la medida | Formato ISO 8601, en UTC |
| `u`, `seq`, `src` | Unidad, número de secuencia y emisor | El número de secuencia permite contar los mensajes perdidos, ya que si salta de 704 a 707 faltan dos |

### 4.1.2 Orden del gemelo a la planta y respuesta

Cuando el operador aplica una recomendación, el gemelo envía una orden como esta:

```json
{"accion": "aplicar_configuracion", "bombas": ["P2"], "toboganes": ["TBG-A", "TBG-B"], "aislar_ramales": [],
 "tcv_K": {"VE-A": 31.2, "VE-B": 12.7, "VE-C": 89.619}, "id": "9a8cd74e3a", "usuario": "OPERADOR",
 "t": "2026-11-30T16:21:04.201Z", "origen": "gemelo-aquatwin"}
```

Y la planta responde así:

```json
{"id": "9a8cd74e3a", "accion": "aplicar_configuracion", "resultado": "EJECUTADO", "motivo": "configuración aplicada",
 "estado": {"bombas": ["P2"], "toboganes": ["TBG-A", "TBG-B"], "aislados": []}, "t": "...", "src": "planta-sim-01"}
```

Solo se admiten dos acciones:

- `aplicar_configuracion`: qué bombas, qué toboganes y qué ajuste de válvulas;
- `rearmar`: volver a habilitar una bomba cuya protección saltó, lo que además exige `confirmado_en_campo: true`.

Cualquier otra acción, cualquier nombre desconocido o cualquier incoherencia (por ejemplo, abrir un tobogán cuyo ramal está aislado) recibe la respuesta `RECHAZADO` con su motivo. Asimismo, la planta **no arranca una bomba cuya protección ha saltado**, ya que es uno de sus enclavamientos propios. Los valores de ajuste del ejemplo son ilustrativos; los reales los calcula el motor de decisión.

### 4.1.3 Suscripción y acceso al histórico

- **El gemelo se suscribe** a `…/medidas/#`, `…/estados/#`, `…/alarmas/#`, `…/sistema/estado` y `…/comandos/respuesta`. El símbolo `#` significa «todo lo que cuelgue de aquí». Gracias a los estados retenidos, tiene la foto completa nada más conectarse o reconectarse.
- **Los usuarios no se conectan al bróker**, sino al gemelo. El panel recibe del gemelo una foto actualizada cada segundo mediante SSE (*Server-Sent Events*, una técnica que permite al servidor enviar datos al navegador de forma continua) en `GET /api/vivo/stream`.
- **El histórico** se consulta con `GET /api/vivo/historico/{tag}?desde=<hora>&hasta=<hora>&limite=<n>`. Para cada lectura devuelve su hora, el valor, la calidad en origen, la calidad evaluada por el gemelo, el motivo y si llegó con retraso. Además, el lago en bruto (`data/lake/raw/AAAA-MM-DD.jsonl`) conserva cada mensaje exactamente como llegó, por si hay que volver a procesarlo o auditarlo.

### 4.1.4 Seguridad de la interfaz

*Tabla 61. 4.1.4 Seguridad de la interfaz. Fuente: elaboración propia a partir del repositorio.*

| Medida | Cómo está implementada | Evidencia |
|---|---|---|
| Autenticación (comprobar quién es quién) | Cada servicio tiene su usuario y contraseña. Las contraseñas se guardan cifradas con **Argon2**, un algoritmo diseñado para que no se puedan descifrar, en `config/secretos/mqtt_passwd`, generado por `configurar_credenciales.py`. No se admiten usuarios anónimos | `prueba_broker_acl.txt` |
| Autorización por mínimo privilegio (cada uno solo puede lo imprescindible) | La cuenta de la planta solo puede publicar medidas, estados, alarmas, su estado y las respuestas, y solo puede leer `comandos/solicitud`. La cuenta del gemelo puede leerlo todo, pero solo publicar en `comandos/solicitud`. Estos permisos (ACL, listas de control de acceso) se aplican también en la **entrega** y en los mensajes retenidos | La misma evidencia, 7/7 correctas |
| Cifrado | TLS en el puerto 8883, con una autoridad certificadora propia para pruebas (`--tls`); en producción se usarían los certificados de la empresa | Conexión cifrada verificada |
| Secretos | Fuera del control de versiones (`.gitignore`), con permisos de lectura solo para su propietario y pasados como variables de entorno a los contenedores | `.gitignore` |
| Auditoría | Cada orden, recomendación y respuesta queda registrada en `data/lake/auditoria.jsonl` con el usuario y la hora | `GET /api/vivo/auditoria` |

**Un fallo de seguridad que encontramos y corregimos.** Con el control de permisos estándar de amqtt 0.12.2, un cliente al que se le denegaba una suscripción seguía recibiendo los mensajes retenidos. Por tanto, podía leer datos a los que no tenía derecho. Lo detectó nuestra propia prueba de seguridad y lo solucionamos añadiendo un filtro en la entrega de mensajes y otro en los retenidos (`AclEstricta` y `BrokerSeguro`). Después repetimos la prueba con resultado correcto.

### 4.1.5 Qué ocurre si se desconecta la planta

Uno de los puntos clave de una interfaz es su comportamiento ante una desconexión. MQTT ofrece para ello el **testamento** (en inglés, *Last Will and Testament*, LWT): un mensaje que cada cliente deja preparado en el bróker al conectarse y que el bróker publica automáticamente si ese cliente desaparece sin despedirse. Así, el gemelo se entera de inmediato de que la planta se ha caído.

*Tabla 62. 4.1.5 Qué ocurre si se desconecta la planta. Fuente: elaboración propia a partir del repositorio.*

| Situación | Cómo se detecta | Qué hace el gemelo | Qué hace la planta |
|---|---|---|---|
| Se cae la planta o su red | El bróker publica el testamento al vencer el plazo de 5 s sin noticias, o los datos dejan de llegar durante 3 periodos (6 s) | Marca todas las señales como erróneas (`activo_desconectado` o `dato_obsoleto`), pone el diagnóstico en «sin datos fiables», **suspende** la recomendación y lanza una alerta CRÍTICA al operador. Sigue mostrando el último valor con su antigüedad | Guarda sus lecturas en una memoria temporal (hasta 20 000 mensajes, unos 25 minutos) |
| Vuelve la conexión | Llega el mensaje «online» retenido y vuelven los datos | Los datos vuelven a ser fiables (GOOD). Las lecturas reenviadas se añaden al histórico marcadas como `retrasado` y **no sustituyen** al valor actual | Vacía su memoria en orden, con la hora original de cada lectura |
| Se cae el bróker o el gemelo | El conector pierde la conexión | Se reconecta solo, esperando de 1 a 30 segundos, y recupera la sesión | Encola los mensajes hasta que vuelve la conexión |

Lo hemos comprobado en la prueba de extremo a extremo E2E-05: la desconexión se detectó en unos 2 segundos y las lecturas reenviadas se incorporaron correctamente al histórico.

## 4.2 Calidad del dato evaluada por el gemelo

Además de la calidad que indica la planta, el gemelo aplica sus propias reglas para decidir si se fía de cada dato:

*Tabla 63. 4.2 Calidad del dato evaluada por el gemelo. Fuente: elaboración propia a partir del repositorio.*

| Regla | Condición | Calidad resultante | Motivo registrado |
|---|---|---|---|
| Sin señal | El valor es `null` o la planta ya lo marca como erróneo | BAD | `sin_señal` |
| Rango | El valor está fuera del rango del instrumento según el catálogo | BAD | `fuera_de_rango` |
| Hora imposible | La hora del dato es más de 2 s posterior a su recepción | UNCERTAIN | `marca_temporal_en_el_futuro` |
| Retraso | El dato llega más de 3 periodos tarde | Se conserva | `reenviado_tras_corte` (va al histórico sin sustituir el valor actual) |
| Lectura congelada | 15 lecturas exactamente iguales seguidas, algo imposible en un instrumento real, que siempre tiene algo de ruido, salvo en el mínimo de escala | UNCERTAIN | `posible_congelado` |
| Antigüedad | Sin actualización en 3 periodos (6 s) | BAD | `dato_obsoleto` |
| Planta desconectada | Llega el testamento o un «offline» | BAD | `activo_desconectado` |
| Incoherencia con el modelo | Un único sensor se separa del modelo tres veces más que el siguiente | Se excluye del diagnóstico | diagnóstico `sesgo_sensor` |
| Pérdidas | Saltos en el número de secuencia (sin contar los retenidos ni los reenviados) | Contador | `mensajes_perdidos_por_secuencia` |

**Consecuencia práctica:** solo las señales fiables (GOOD) entran en el cálculo de residuos y en el motor de decisión. Si una señal esencial, como el caudal de un tobogán (FT-A/B/C) o la presión del colector (PT-HDR), no es fiable, el motor no recomienda operar (requisito REQ-17), puesto que no podría comprobar que los toboganes están dentro de su rango seguro.

## 4.3 Ficha IF-E2 · Usuarios ↔ gemelo (API web)

*Tabla 64. 4.3 Ficha IF-E2 · Usuarios ↔ gemelo (API web). Fuente: elaboración propia a partir del repositorio.*

| Campo | Valor |
|---|---|
| Protocolo | HTTP/1.1, detrás de un proxy con cifrado TLS en producción. La documentación de todas las funciones se genera automáticamente (OpenAPI) y está en `/docs` |
| Autenticación | Cabecera `Authorization: Bearer <clave>`, con claves por rol guardadas en `config/secretos/credenciales.env` |
| Roles | **LECTOR**: consulta el estado, el histórico, las alertas y la auditoría (en desarrollo, la lectura es abierta). **OPERADOR**: además, aplica recomendaciones y envía órdenes (`POST /api/vivo/recomendacion/{id}/aplicar`, `POST /api/vivo/comandos`). **ADMIN**: además, recarga la calibración (`POST /api/vivo/calibracion/recargar`) |
| Errores | 401: falta la clave o no es válida; 403: el rol no tiene permiso; 409: la recomendación ya no está vigente o la planta está desconectada; 503: el gemelo en vivo no está en marcha |
| Evidencia | `test_api_vivo_exige_roles` y la prueba E2E-06 (401 sin clave, 403 con el rol LECTOR al intentar enviar una orden) |

Las principales funciones disponibles son `/api/vivo/estado`, `/api/vivo/stream`, `/api/vivo/historico/{tag}`, `/api/vivo/catalogo`, `/api/vivo/lago`, `/api/vivo/auditoria`, `/api/modelos/hidraulico/estado`, `/api/modelos/bomba/{ficha}/curva`, `/api/simulate`, `/api/decide`, `/api/scenarios/*` y `/api/aquabot`.

## 4.4 Sincronización temporal

Que todos los relojes coincidan es imprescindible para comparar datos. En el prototipo, los tres procesos comparten el reloj del mismo equipo, así que el problema no se da. En una instalación real, en cambio, se procedería así:

- la planta y el gemelo se sincronizarían con la misma fuente horaria de la red industrial (protocolo NTP);
- el gemelo usaría siempre la hora **de origen** para el histórico y la de recepción para calcular la antigüedad de cada dato;
- un dato con una hora más de 2 segundos posterior a la actual se marcaría como dudoso (UNCERTAIN), ya que revela un reloj mal ajustado.


# Catálogo de tags (generado)

Este catálogo recoge todas las señales (tags) que el activo envía al gemelo y se genera automáticamente desde `config/catalogo_tags.yaml` (versión 1.0). Todos los tópicos MQTT cuelgan de la raíz `aquapark/galicia/zona-toboganes`. Cada señal se publica cada 2.0 s y, si pasan más de 3 periodos sin recibirla, el gemelo la considera obsoleta y deja de fiarse de ella. Los nombres siguen la norma ISA-5.1 (la primera letra indica la magnitud: F caudal, P presión, J potencia, A análisis) junto con el identificador del elemento del modelo EPANET. Los rangos y las precisiones (σ, la incertidumbre de cada instrumento, relativa y absoluta) son hipótesis de clase C, basadas en la clase de instrumento habitual y no en una ficha de fabricante concreta.

*Tabla 65. Catálogo de tags (generado). Fuente: elaboración propia a partir del repositorio.*

| Tag | Descripción | Tipo | Unidad | Rango | σ (rel · abs) | Elemento del modelo | Equipo (maqueta) | Tópico |
|---|---|---|---|---|---|---|---|---|
| FT-TOT | Caudal total impulsado (colector) | analogica | L/s | 0 – 160 | 0.005 · 0.1 | T-COL | COL-01 | `medidas/FT-TOT` |
| FT-A | Caudal al tobogán A (ramal A) | analogica | L/s | 0 – 60 | 0.005 · 0.1 | T-A2 | TBG-A | `medidas/FT-A` |
| FT-B | Caudal al tobogán B (ramal B) | analogica | L/s | 0 – 60 | 0.005 · 0.1 | T-B2 | TBG-B | `medidas/FT-B` |
| FT-C | Caudal al tobogán C (ramal C) | analogica | L/s | 0 – 100 | 0.005 · 0.1 | T-C2 | TBG-C | `medidas/FT-C` |
| PT-ASP | Presión en la aspiración común | analogica | m | -5 – 10 | 0.0 · 0.05 | J-ASP | COL-ASP | `medidas/PT-ASP` |
| PT-HDR | Presión en el colector de impulsión | analogica | m | 0 – 60 | 0.0 · 0.08 | J-HDR | COL-01 | `medidas/PT-HDR` |
| PT-A | Presión a pie de torre A | analogica | m | 0 – 60 | 0.0 · 0.08 | J-A1 | TBG-A | `medidas/PT-A` |
| PT-B | Presión a pie de torre B | analogica | m | 0 – 60 | 0.0 · 0.08 | J-B1 | TBG-B | `medidas/PT-B` |
| PT-C | Presión a pie de torre C | analogica | m | 0 – 60 | 0.0 · 0.08 | J-C1 | TBG-C | `medidas/PT-C` |
| JT-P1 | Potencia eléctrica absorbida por P1 | analogica | kW | 0 – 60 | 0.01 · 0.05 | P1 | P1 | `medidas/JT-P1` |
| JT-P2 | Potencia eléctrica absorbida por P2 | analogica | kW | 0 – 40 | 0.01 · 0.05 | P2 | P2 | `medidas/JT-P2` |
| AT-CL | Cloro libre residual en el vaso de recepción | analogica | mg/L | 0 – 10 | 0.0 · 0.02 | R0 | VASO-01 | `medidas/AT-CL` |
| AT-PH | pH en el vaso de recepción | analogica | - | 0 – 14 | 0.0 · 0.01 | R0 | VASO-01 | `medidas/AT-PH` |
| AT-TUR | Turbidez en el vaso de recepción | analogica | UNF | 0 – 50 | 0.0 · 0.02 | R0 | VASO-01 | `medidas/AT-TUR` |
| YS-P1 | P1 en marcha (realimentación del contactor) | digital | bool | 0 – 1 | — | P1 | P1 | `estados/YS-P1` |
| YS-P2 | P2 en marcha (realimentación del contactor) | digital | bool | 0 – 1 | — | P2 | P2 | `estados/YS-P2` |
| XA-P1 | Disparo de la protección del motor de P1 | digital | bool | 0 – 1 | — | P1 | P1 | `alarmas/XA-P1` |
| XA-P2 | Disparo de la protección del motor de P2 | digital | bool | 0 – 1 | — | P2 | P2 | `alarmas/XA-P2` |
| ZS-VA-A | Válvula de servicio del tobogán A abierta | digital | bool | 0 – 1 | — | VA-A | TBG-A | `estados/ZS-VA-A` |
| ZS-VA-B | Válvula de servicio del tobogán B abierta | digital | bool | 0 – 1 | — | VA-B | TBG-B | `estados/ZS-VA-B` |
| ZS-VA-C | Válvula de servicio del tobogán C abierta | digital | bool | 0 – 1 | — | VA-C | TBG-C | `estados/ZS-VA-C` |
| ZS-VS-A | Válvula de seccionamiento del ramal A abierta | digital | bool | 0 – 1 | — | VS-A | RAMAL-A | `estados/ZS-VS-A` |
| ZS-VS-B | Válvula de seccionamiento del ramal B abierta | digital | bool | 0 – 1 | — | VS-B | RAMAL-B | `estados/ZS-VS-B` |
| ZS-VS-C | Válvula de seccionamiento del ramal C abierta | digital | bool | 0 – 1 | — | VS-C | RAMAL-C | `estados/ZS-VS-C` |
| ZT-VE-A | Ajuste de la válvula de equilibrado A (coeficiente K equivalente) | analogica | K | 0 – 2000 | — | VE-A | RAMAL-A | `estados/ZT-VE-A` |
| ZT-VE-B | Ajuste de la válvula de equilibrado B (coeficiente K equivalente) | analogica | K | 0 – 2000 | — | VE-B | RAMAL-B | `estados/ZT-VE-B` |
| ZT-VE-C | Ajuste de la válvula de equilibrado C (coeficiente K equivalente) | analogica | K | 0 – 2000 | — | VE-C | RAMAL-C | `estados/ZT-VE-C` |


# 5. Maqueta digital

La **maqueta digital** es la representación tridimensional y organizada de la instalación: qué equipos hay, dónde están, cómo se agrupan y qué sensores tiene cada uno. Mientras el modelo hidráulico (documento 6) calcula *cómo se comporta* el agua, la maqueta describe *qué es* cada cosa y *dónde está*. Por eso no la hemos tratado como un simple dibujo bonito, sino como una pieza que los servicios del gemelo consultan para localizar averías y relacionar cada medida con su equipo.

## 5.1 Ficheros

La maqueta se compone de cuatro ficheros, cada uno con una función concreta:

*Tabla 66. 5.1 Ficheros. Fuente: elaboración propia a partir del repositorio.*

| Fichero | Formato | Contenido |
|---|---|---|
| `maqueta/estructura.yaml` | YAML (texto estructurado, legible por personas y programas) | La jerarquía **Sitio › Área › Sistema › Equipo › Componente**. Para cada elemento indica su tipo, a qué elemento del modelo EPANET corresponde, qué tags (señales de sensores) tiene asociados y su configuración tal como está construido (*as-built*) |
| `maqueta/zona_toboganes.glb` | **glTF 2.0** binario, el estándar abierto de modelos 3D del consorcio Khronos (a menudo descrito como «el JPEG del 3D») | 43 objetos 3D: tramos de tubería, válvulas, bombas, vaso, torres, toboganes e instrumentos. Cada objeto se llama exactamente como su identificador y lleva en un campo de datos adicionales (`extras`) su tipo, el elemento del que depende en la jerarquía y sus tags |
| `maqueta/generar_maqueta.py` | Python | Genera los dos ficheros anteriores automáticamente a partir de la topología de EPANET y del catálogo de tags. De este modo, no hay geometría ni identificadores escritos a mano por separado que puedan quedar desactualizados |
| `frontend/maqueta.html` | Visor web | Carga el `.glb` con three.js (r170), una biblioteca para mostrar 3D en el navegador. Al hacer clic en un objeto muestra los valores **en vivo** de sus tags y, además, marca en rojo los elementos que señala el diagnóstico |

Asimismo, el `.glb` se puede abrir en cualquier visor glTF estándar o en Blender, donde los datos adicionales aparecen como propiedades personalizadas. Es decir, la maqueta no depende de nuestra aplicación para poder consultarse.

## 5.2 Jerarquía e identificadores

Organizamos la instalación en niveles, de lo más general a lo más concreto, igual que se haría en un sistema de gestión de mantenimiento: el parque contiene la zona de toboganes, la zona contiene la sala de bombas, la sala contiene las bombas, y así sucesivamente.

```
PARQUE-GAL-01 (parque ficticio; el resto del parque es contexto que no se simula)
└── ZONA-TOBOGANES
    ├── SALA-BOMBAS ......... P1, P2, PF-01, COL-ASP, COL-01, BP-01
    ├── DISTRIBUCION-Y-ATRACCIONES
    │   ├── RAMAL-A/B/C ..... VS-x (seccionamiento), VE-x (equilibrado), T-x1, T-x2
    │   └── TBG-A/B/C ....... VA-x (servicio), N-x (tobera)
    ├── VASO ................ VASO-01 (R0)
    └── INSTRUMENTACION ..... FT-TOT, FT-A/B/C, PT-ASP, PT-HDR, PT-A/B/C, JT-P1/P2, AT-CL/PH/TUR
```

Para leer los nombres de los instrumentos se sigue una convención habitual en la industria: la primera letra indica la magnitud medida (**F** caudal, *flow*; **P** presión; **J** potencia; **A** análisis químico) y la **T** indica transmisor. Así, FT-A es el caudalímetro del tobogán A y PT-HDR el sensor de presión del colector.

**Regla de identificadores.** Cada elemento tiene un único identificador, y ese mismo identificador aparece en todas partes: en el modelo hidráulico (`model/base_aquatwin.inp`), en el catálogo de tags, en el `.glb`, en la escena 3D del panel de control y en los mensajes del diagnóstico. Esto evita el problema típico de que un mismo equipo se llame de tres formas distintas según el documento. Además, una prueba automática (`test_maqueta_glb_ids_y_tags_coinciden`) lo vigila: comprueba que todos los tramos del modelo y todos los instrumentos están en el `.glb` con sus tags, que `TBG-A` lleva asociado `FT-A` y que `P1` depende de `SALA-BOMBAS`.

## 5.3 Vínculo con los tags (ejemplos del `.glb`)

Estos son algunos ejemplos de cómo cada objeto 3D queda ligado a sus señales:

*Tabla 67. 5.3 Vínculo con los tags (ejemplos del .glb). Fuente: elaboración propia a partir del repositorio.*

| Nodo | Tipo | Depende de | Tags |
|---|---|---|---|
| P1 | bomba | SALA-BOMBAS | JT-P1, XA-P1, YS-P1 |
| TBG-A | tobogán | DISTRIBUCION-Y-ATRACCIONES | FT-A, PT-A, ZS-VA-A |
| VE-B | válvula de equilibrado | RAMAL-B | ZT-VE-B |
| T-COL | tubería | SALA-BOMBAS | FT-TOT |
| R0 | vaso | VASO | AT-CL, AT-PH, AT-TUR |

Gracias a este vínculo, al seleccionar la bomba P1 en el visor aparecen directamente su potencia (JT-P1), su alarma (XA-P1) y su estado de marcha (YS-P1).

## 5.4 Configuración as-built

En ingeniería, la documentación ***as-built*** («tal como se construyó») recoge cómo quedó realmente la instalación, que no siempre coincide con el proyecto inicial. Por ello, cada equipo e instrumento tiene en `estructura.yaml` los campos `fabricante`, `modelo`, `numero_serie`, `firmware`, `fecha_instalacion` y `ultima_calibracion`:

- Las bombas tienen fabricante y modelo, ya que proceden de la selección de proyecto con datos de catálogo (dato de clase A).
- Los toboganes tienen su referencia «tipo».
- **El número de serie, el firmware y las fechas figuran como «N/D (activo ficticio)».** No los hemos inventado, puesto que la instalación no existe y cualquier valor sería falso. En una instalación real se rellenarían con el acta de recepción de obra y los certificados de calibración de los instrumentos. A partir de ahí, el gemelo leería `ultima_calibracion` para ajustar la incertidumbre de cada instrumento: un sensor calibrado hace poco merece más confianza que uno calibrado hace años.

## 5.5 Uso de la maqueta en los servicios (no solo para visualizar)

La maqueta participa activamente en el funcionamiento del gemelo de tres maneras:

1. **Diagnóstico (SRV-2).** Cuando el gemelo detecta un modo de fallo, `live/maqueta.py` busca el elemento en la jerarquía y devuelve su ruta completa, sus componentes y sus tags relacionados. Por ejemplo, en la prueba de extremo a extremo E2E-03, una fuga se localiza en `PARQUE-GAL-01 › ZONA-TOBOGANES › DISTRIBUCION-Y-ATRACCIONES › RAMAL-A`, con los componentes VS-A, VE-A, T-A1 y T-A2 y los tags FT-A, ZS-VS-A y ZT-VE-A. De este modo, el jefe de mantenimiento sabe directamente qué válvula cerrar y qué medidas revisar, sin tener que interpretar planos.
2. **Visor en vivo.** `maqueta.html` colorea en rojo los objetos que señala el diagnóstico o cuyos datos no son fiables. Por otro lado, al seleccionar un objeto muestra sus tags con el valor actual, la calidad del dato y su antigüedad.
3. **Coherencia del sistema.** El catálogo de tags, el modelo hidráulico y la maqueta se generan a partir de las mismas fuentes. Así mismo, una prueba automática impide que se separen con el tiempo, que es uno de los problemas más comunes cuando la documentación de una instalación se mantiene a mano.

## 5.6 Limitaciones

- **La geometría es esquemática.** Las tuberías se representan como cilindros entre nodos, situados a las cotas del modelo, y las bombas y torres como cajas. No es un modelo BIM (el estándar de modelado de edificios con información detallada) ni procede de un levantamiento real, ya que la instalación es ficticia. Para la función que cumple, que es localizar y relacionar, este nivel de detalle es suficiente.
- **Dos vistas 3D.** La escena de la pestaña 1 del panel de control se construye con la misma topología a través de la API, pero no carga el `.glb`. En cambio, el visor `maqueta.html` sí lo carga. Ambas comparten identificadores, de modo que muestran la misma información.


# 6. Modelos de comportamiento y diagnóstico: fichas, calibración y validación

Un **modelo** es una representación matemática de cómo se comporta algo. En este proyecto usamos varios modelos, cada uno con una función, y para cada uno explicamos tres cosas:

- **calibración:** cómo ajustamos sus parámetros para que se parezca a la realidad;
- **validación:** cómo comprobamos que acierta con datos que no se usaron para ajustarlo;
- **límites:** dónde deja de ser fiable.

Antes de empezar conviene aclarar las métricas que aparecen en las fichas:

- **RMSE** (raíz del error cuadrático medio): el error típico del modelo, en las mismas unidades que la variable. Si el RMSE de un caudal es 0,08 L/s, el modelo se equivoca, de media, en torno a 0,08 L/s.
- **Sesgo:** si el modelo tiende a pasarse o a quedarse corto de forma sistemática.
- **Error máximo relativo:** la peor desviación, en porcentaje del valor real.
- **R²** (coeficiente de determinación): qué parte de la variación de los datos explica el modelo; 1 sería un ajuste perfecto.

## 6.0 Jerarquía de modelos

Los modelos no funcionan aislados, sino que se apoyan unos en otros en forma de **jerarquía**: un modelo de componente (la bomba) alimenta al modelo del sistema completo (la red), y este, a su vez, alimenta al diagnóstico y a la toma de decisiones.

```
M-BOMBA (componente: curva altura-caudal de cada bomba) ─┐
                                                          ├──► M-HID (sistema: EPANET 2.2 de la zona) ──► M-DIAG (residuos + firmas de fallos)
parámetros con procedencia (A/B/C) + calibración ────────┘                                         └──► M-DEC (motor de decisión)
M-VASO (balance de agua del vaso, fuera de EPANET) · M0/M2 (detectores de comparación, en experimentos)
```

Cada modelo responde a un servicio del concepto de operación. Además, están **encapsulados como servicio**: cualquier programa puede consultarlos a través de la web, sin necesidad de importar nuestro código (`POST /api/modelos/hidraulico/estado`, `GET /api/modelos/bomba/{P1|P2}/curva`, `/api/decide` y `/api/vivo/estado` para el diagnóstico). Esto facilita su reutilización. No los hemos empaquetado como FMU, un formato de intercambio de modelos para cosimulación, ya que ningún usuario lo necesita (§ 3.10 del diseño).

**Qué datos usamos para validar cada modelo, sin ambigüedad:**

*Tabla 68. 6.0 Jerarquía de modelos. Fuente: elaboración propia a partir del repositorio.*

| Modelo | Datos de calibración | Datos de validación | ¿Son reales? |
|---|---|---|---|
| M-BOMBA | Catálogo Lowara, rodetes /450 y /300 | Catálogo Lowara, rodete /370 (no usado en el ajuste) | **Sí: datos publicados por el fabricante** (clase A). No son medidas de nuestra instalación, que es ficticia |
| M-HID | 3 configuraciones medidas en la planta simulada a través de MQTT | 4 configuraciones distintas de la misma planta | **No:** planta simulada (sintética), con parámetros ocultos distintos de los del gemelo |
| M-DIAG / M1 | Episodios sintéticos de entrenamiento | Episodios generados con otras semillas aleatorias + fallos provocados en la planta | **No** (sintéticos) |

---

## 6.1 Ficha M-BOMBA · curva altura-caudal por semejanza

**Para qué sirve.** Representa matemáticamente la curva de una bomba, es decir, cuánta altura da según el caudal que impulsa. En una bomba centrífuga, la curva depende del diámetro del **rodete**, la rueda con álabes que impulsa el agua: un fabricante ofrece el mismo cuerpo de bomba con varios rodetes, y uno más grande da más altura. Por eso el modelo usa **leyes de semejanza**, reglas físicas que permiten estimar la curva de un rodete a partir de la de otro.

*Tabla 69. 6.1 Ficha M-BOMBA · curva altura-caudal por semejanza. Fuente: elaboración propia a partir del repositorio.*

| Campo | Contenido |
|---|---|
| Servicio al que sirve | SRV-5 (elegir bomba y rodete, decidir inversiones) y SRV-2 (referencia para estimar cuánta altura ha perdido P1) |
| Entradas | Caudal Q (L/s) y diámetro del rodete D (mm) |
| Salida | Altura H (m) |
| Ecuación | H(Q; D) = r^m · P₃(Q / r^n), con r = D/D₀ y P₃ un polinomio de grado 3. Los exponentes m y n son los de la ley de semejanza |
| Parámetros calibrados | Familia e-NSC 150-315 (rodete de referencia D₀ = 330 mm): 4 coeficientes del polinomio, **m = 2,12** y **n = 1,20** |
| Cómo elegimos la forma del modelo | Comparamos un polinomio de grado 2 y otro de grado 3 mediante **validación cruzada «dejar uno fuera»**: se ajusta el modelo quitando un punto, se predice ese punto y se repite con todos. Esta comparación se hizo **solo con las curvas de calibración**. Resultado (RMSE): grado 2, 1,17 / 1,11 m; grado 3, 0,66 / 0,60 m. Por tanto, elegimos el grado 3 |
| Datos de calibración | Catálogo Lowara e-NSC, pág. 43: rodetes de 330 mm y 291 mm (17 puntos) |
| Datos de validación (independientes) | Rodete de 310 mm (/370): 9 puntos que no intervienen en el ajuste |
| Métricas y criterio | RMSE (m), sesgo (m), error máximo relativo (%) y R². Criterio de aceptación propio: **error máximo ≤ 5 % de la altura** |
| Resultado de la validación | **RMSE 0,121 m · sesgo −0,04 m · error máximo 0,93 % · R² 0,9994 → SE ACEPTA** |
| Comparación con la ley clásica (m = 2, n = 1) | En el mismo rodete: RMSE 0,42 m y error máximo del 3,9 % (se acepta). Sin embargo, en la familia 125-250 (de 259 a 235 mm), el error máximo llega al **7,35 % (no se acepta)**. Calibrar los exponentes mejora claramente el resultado |
| Rango validado | Rodetes entre 291 y 330 mm y caudales entre 0 y 154 L/s (rango del catálogo). Fuera de él, el modelo extrapola y no está validado |
| Rango de uso habitual | P1 (D = 291 mm) en su punto de trabajo, de 85 a 115 L/s |
| Análisis de errores | El error se concentra en los caudales altos, donde la altura cae deprisa y, por tanto, el error relativo crece. Además, las leyes de semejanza clásicas sobreestiman la altura al recortar el rodete (sesgo de +0,35 a +0,47 m) |
| Límites de validez | Una sola velocidad de giro (1450 rpm, motor de 4 polos a 50 Hz). No tiene en cuenta la viscosidad ni el desgaste. Asimismo, los datos del catálogo tienen la tolerancia de ensayo que declara el fabricante (ISO 9906, grado 3B; no hemos leído esa norma) |
| **Nota sobre la independencia de la validación** | Por transparencia, lo contamos: primero probamos un polinomio de grado 2, que **no** superó el criterio (error máximo del 5,84 %). Después adoptamos la regla de elegir el grado mediante validación cruzada con los datos de calibración. Aunque esa regla no utiliza los datos de validación, nosotros ya los habíamos visto, de modo que el resultado es algo menos independiente de lo que parece. Queda registrado en `docs/REGISTRO_EJECUCION.md` |
| Evidencias | `results/validacion_modelos/m_bomba_validacion.json` y `.png`; `test_m_bomba_validada_con_datos_reales_de_catalogo` |

![Fig. 5](../results/validacion_modelos/m_bomba_validacion.png)

*Fig. 5. Validación de M-BOMBA con datos del fabricante: los puntos son el catálogo y las líneas, el modelo. El rodete de validación no se usó para ajustar. Fuente: catálogo Lowara e-NSC, pág. 43; elaboración propia.*

---

## 6.2 Ficha M-HID · modelo hidráulico de la zona (EPANET 2.2)

**Para qué sirve.** Es el modelo central del gemelo. Dada una configuración (qué bombas funcionan y qué válvulas están abiertas), calcula los caudales y las presiones que *deberían* medirse. Si la realidad se separa de lo que calcula, algo está pasando.

*Tabla 70. 6.2 Ficha M-HID · modelo hidráulico de la zona (EPANET 2.2). Fuente: elaboración propia a partir del repositorio.*

| Campo | Contenido |
|---|---|
| Servicios a los que sirve | SRV-1 (valor esperado de cada señal), SRV-2 (residuos y firmas de fallo), SRV-3 (evaluar cada opción del motor de decisión) y SRV-5 (escenarios) |
| Entradas | **Configuración:** bombas en marcha, toboganes abiertos, ramales aislados y ajuste de las válvulas de equilibrado. **Física:** rugosidad de las tuberías, factor de altura de P1, presión necesaria en las toberas, área de una posible fuga y estado del prefiltro |
| Salidas | Caudales (total, por tobogán, por bomba y de fuga), presiones (aspiración, colector y pie de cada torre), y altura y potencia de cada bomba |
| Estructura | Red de 23 tramos, con 2 bombas con su curva de catálogo, 3 válvulas de equilibrado, toberas modeladas como emisores (el caudal depende de la presión: q = C·p^0,5), válvulas de retención y un bypass DN20. Fichero `model/base_aquatwin.inp` |
| Parámetros calibrados | La rugosidad ε, el factor de altura de P1 y la presión de tobera. En cambio, el estado del prefiltro **no** se calibra a propósito: lo dejamos como un error del modelo que la calibración no puede corregir, para comprobar cómo se comporta el gemelo ante un error estructural, como ocurriría con una planta real |
| Rango de uso | Configuraciones con 1 o 2 bombas y de 1 a 3 toboganes; fugas de 0 a 40 cm² en el ramal A |
| Datos de calibración | Campaña automática (`scripts/campana_calibracion.py`) que recorre toda la cadena real: API → MQTT → planta → MQTT → histórico. Usa 3 configuraciones con P1 (A+B+C, A+C y B+C) de 30 segundos cada una, es decir, unas 15 lecturas por señal |
| Datos de validación (independientes) | 4 configuraciones **no** usadas en el ajuste: P1 con A+B; P2 con A+B; P2 con C; y P1+P2 con A+B+C |
| Método de ajuste | **Búsqueda por rejilla**: probamos sistemáticamente 624 combinaciones de valores y nos quedamos con la que mejor reproduce las medidas, según el estadístico χ² (chi cuadrado), que suma los errores ponderados por la precisión de cada instrumento |
| Resultado del ajuste | Factor de altura de P1 = 0,96 y presión de tobera = 1,75 m, ambos bien identificados. La rugosidad sale 0,02 mm, pero cualquier valor entre 0,0015 y 0,05 mm explica igual de bien los datos, de modo que está **mal identificada**, ya que apenas influye en lo que miden los sensores. χ² reducido = 0,14 |
| Criterios de aceptación (fijados antes de ejecutar) | RMSE en validación: caudal por tobogán ≤ 1,0 L/s; caudal total ≤ 2,0 L/s; presión ≤ 0,5 m; potencia ≤ 1,0 kW |
| Resultado de la validación (modelo calibrado) | RMSE de FT-A 0,079, FT-B 0,046, FT-C 0,046 y FT-TOT 0,081 L/s; PT-HDR 0,029, PT-A 0,033, PT-B 0,035 y PT-C 0,050 m; JT-P1 0,062 y JT-P2 0,032 kW → **SE ACEPTA** |
| Comparación con el modelo sin calibrar | En validación, el modelo sin calibrar se equivoca en 2,42 L/s en el caudal total, 1,22 L/s en FT-B y 4,57 kW en la potencia de P2. Más aún, con P1 y P2 funcionando a la vez, el modelo sin calibrar concluye que P2 no aporta agua (su válvula de retención no llegaría a abrir), cuando en realidad consume 9,1 kW. Es decir, **el error no es solo numérico: cambia una conclusión**. De ahí la importancia de calibrar |
| Análisis de errores | Queda un pequeño sesgo positivo en las presiones (+0,03 m), coherente con el error del prefiltro que la calibración no puede representar |
| Límites de validez | Solo régimen permanente (sin fenómenos transitorios). Además, como la planta simulada también se construye con EPANET, el modelo y la «planta» comparten estructura. Por tanto, **esta validación mide lo bien que funciona la calibración, no lo fiel que es el modelo a la física real** |
| Uso para decidir | Es válido para comparar configuraciones del motor de decisión dentro de su rango de uso. **No** sirve para certificar que una atracción real puede abrir |
| Evidencias | `results/validacion_modelos/m_hid_calibracion_validacion.json`, `m_hid_errores.csv`, `m_hid_validacion.png`, `model/calibracion_activo.yaml`; `test_m_hid_calibrado_cumple_criterios_en_validacion_independiente` |

![Fig. 6](../results/validacion_modelos/m_hid_validacion.png)

*Fig. 6. Validación de M-HID en configuraciones que no se usaron para calibrar: cuanto más cerca de la diagonal, mejor. Fuente: campaña de calibración con datos de la planta simulada.*

---

## 6.3 Ficha M-DIAG · detección y diagnóstico en vivo (ligado al AMFE)

**Para qué sirve.** Decide, a partir de las medidas y del modelo, si hay un fallo y de qué tipo, y lo relaciona con los modos de fallo identificados en el análisis de riesgos (AMFE).

*Tabla 71. 6.3 Ficha M-DIAG · detección y diagnóstico en vivo (ligado al AMFE). Fuente: elaboración propia a partir del repositorio.*

| Campo | Contenido |
|---|---|
| Servicio | SRV-2 (diagnóstico y alertas a mantenimiento y a operación); además, activa SRV-3 (la recomendación) |
| Entradas | Las señales fiables (GOOD), la configuración leída de los estados y lo que calcula M-HID |
| Salidas | El estado diagnosticado, el elemento afectado y su ubicación en la maqueta, la similitud con cada patrón de fallo y estimaciones adicionales (caudal de fuga, pérdida de altura de P1, margen respecto al rango seguro) |
| Método | 1) Calcula el **residuo** de cada señal: r = (y − ŷ)/σ, es decir, la diferencia entre lo medido y lo esperado dividida por su incertidumbre, que combina la del instrumento y la del modelo (esta última, igual al RMSE de validación de M-HID). 2) Lo suaviza con una media móvil exponencial (EWMA, λ = 0,2), que filtra los picos aislados. 3) Da la alarma si el mayor valor suavizado supera 2 durante 4 ciclos (8 s). 4) Para saber *qué* falla, compara el patrón de residuos con la «firma» que M-HID simula para cada fallo en la configuración actual, mediante la similitud coseno (de 0 a 1, cuánto se parecen dos patrones) |
| Modos de fallo cubiertos (AMFE) | Disparo de bomba (alarma de la propia planta); desgaste de P1 (−8 % de altura); fuga en el ramal A; prefiltro obstruido; desviación o deriva de un instrumento (un único residuo dominante); instrumento congelado o sin señal (calidad del dato). Si ningún patrón se parece lo suficiente (similitud < 0,7), responde «indeterminado» en lugar de arriesgarse a un diagnóstico erróneo |
| Validación | **En pruebas:** 40 ciclos normales sin ninguna alarma, y una fuga de 20 cm² diagnosticada con un error de estimación inferior al 25 % (22,8 L/s estimados frente a unos 23 reales). **Con el sistema completo en marcha:** 0 alarmas en 60 segundos y en 10 minutos de operación normal; fuga diagnosticada en unos 10 segundos; caudalímetro FT-B congelado detectado en unos 30 segundos (15 lecturas × 2 s) |
| Límites | Solo localiza fugas en el ramal A. Los fallos simultáneos se distinguen mediante un diagnóstico diferencial (escenario S05, en los experimentos). Las firmas son lineales en torno al punto de trabajo |
| Evidencias | `tests/test_vivo.py`, `docs/evidencias/e2e_resultados.json`, `docs/evidencias/estabilidad.json` |

## 6.4 Ficha M1 / M0 / M2 · comparación de detectores

**Para qué sirve.** Justifica, con datos, por qué elegimos M1 como detector del gemelo. Comparamos cuatro enfoques:

- **M0**, reglas de umbral fijo: alarma si un valor baja de cierto nivel;
- **M1**, residuos frente al modelo físico;
- **M2**, un bosque aleatorio, un método de aprendizaje automático que combina muchos árboles de decisión;
- **Isolation Forest**, un método que busca datos «raros» sin saber qué es un fallo.

Para interpretar los resultados hay que tener presentes cuatro métricas:

- la **precisión**, qué parte de las alarmas son fallos reales;
- la **sensibilidad** (*recall*), qué parte de los fallos se detectan;
- la **F1**, que combina ambas en una nota de 0 a 1;
- el **retraso**, cuánto se tarda en detectar.

*Tabla 72. 6.4 Ficha M1 / M0 / M2 · comparación de detectores. Fuente: elaboración propia a partir del repositorio.*

| Campo | Contenido |
|---|---|
| Servicio | Justificar la elección de M1 para SRV-2 |
| Datos | 150 episodios de entrenamiento y 100 de prueba en cada una de las 3 repeticiones del experimento, generados con semillas aleatorias distintas y **separados por episodio completo**, para que ningún método vea durante el entrenamiento datos del mismo episodio que luego se evalúa. Además, una prueba «difícil» con fallos más pequeños. Todos sintéticos |
| Métricas | F1, precisión, sensibilidad, falsas alarmas por cada 100 horas, retraso mediano y acierto en el diagnóstico |
| Resultados (prueba) | **M1 (residuos frente al modelo): F1 de 0,975**, 0,07 falsas alarmas por cada 100 h, 1,5 minutos de retraso y 94,5 % de diagnósticos correctos. M2 (bosque aleatorio): F1 de 0,893 y 85,5 % de diagnósticos correctos. M0 (umbrales): F1 de 0,414. Isolation Forest: F1 de 0,025 |
| Límite crítico | Sin calibrar, M1 daría alarma el **99,7 %** del tiempo de una jornada normal (según la calibración sintética previa). Su ventaja depende, por tanto, de disponer de un M-HID calibrado, lo que confirma la jerarquía de modelos: el detector es tan bueno como el modelo físico en el que se apoya |
| Evidencias | `ai/experiments/resultados_ia.json`, `ai/COMPARATIVA_MODELOS.md` |

## 6.5 Ficha M-DEC · motor de decisión

**Para qué sirve.** Ante una avería, propone la mejor configuración segura posible.

*Tabla 73. 6.5 Ficha M-DEC · motor de decisión. Fuente: elaboración propia a partir del repositorio.*

| Campo | Contenido |
|---|---|
| Servicio | SRV-3 |
| Entradas | Bombas disponibles, ramales aislados, fiabilidad de los sensores esenciales y parámetros calibrados |
| Salidas | La decisión (operar con condiciones o «PARADA / REVISIÓN»), la configuración y la orden correspondiente, y todas las opciones evaluadas con el motivo por el que se descartó cada una |
| Método | Prueba todas las combinaciones de bombas, toboganes abiertos y reajuste de válvulas, y calcula cada una con EPANET. Después aplica las **restricciones duras**, condiciones que nunca se pueden incumplir: el rango de caudal de cada tobogán, el NPSH (que la bomba tenga suficiente presión a la entrada para no sufrir cavitación), que la fuga esté aislada y que los sensores sean fiables. Finalmente ordena las opciones válidas por este criterio: seguridad, número de toboganes abiertos, potencia y menor intervención |
| Validación | Pruebas de propiedades (nunca elige una opción insegura; si no hay ninguna admisible, recomienda parar) y prueba E2E-02: tras aplicar la recomendación, A recibe 28,2 L/s y B 24,6 L/s, dentro de sus rangos de 25-33,3 y 19-33,3 L/s |
| Límites | Solo evalúa configuraciones discretas: no optimiza las válvulas de forma continua, sino que usa el reequilibrado calculado en `balancing.py` |

## 6.6 Revalidación

Un modelo no se valida una sola vez, sino que hay que volver a comprobarlo cuando cambia la instalación. El plan de sostenimiento (documento 8, § 8.4) establece:

- recalibrar M-HID al inicio de cada temporada y tras cualquier cambio físico;
- revisar M-BOMBA si se cambia de rodete o de bomba.


# 7. Código, infraestructura y despliegue

Este documento explica dónde está cada parte del código, cómo se pone en marcha el sistema y qué procedimientos existen para operarlo con seguridad (arrancar, parar, hacer copias y restaurarlas). La idea es que otra persona pueda instalar y mantener el gemelo sin depender de nosotros.

## 7.1 Repositorio

Todo el proyecto vive en un único **repositorio**, la carpeta que contiene el código y su historial de cambios, organizado así:

*Tabla 74. 7.1 Repositorio. Fuente: elaboración propia a partir del repositorio.*

| Carpeta | Contenido |
|---|---|
| `backend/app/aquatwin/` | El núcleo: modelo hidráulico, escenarios, IA, motor de decisión, API web (`api/`) y gemelo en vivo (`live/`) |
| `simulador/` | El activo simulado, es decir, la «planta» que hace de instalación real: su física, su servicio MQTT, su panel local y los parámetros ocultos que el gemelo desconoce |
| `broker/` | El bróker MQTT, el servidor de mensajería que reparte los datos entre la planta y el gemelo, con autenticación, permisos y cifrado |
| `frontend/` | El panel de control web, el visor de la maqueta y las bibliotecas incluidas en el propio proyecto (para que funcione sin Internet) |
| `maqueta/`, `model/`, `config/` | La maqueta digital, el modelo EPANET con su calibración y el catálogo de tags |
| `scripts/` | Programas de apoyo: arranque, parada, copia, restauración, credenciales, campaña de calibración, prueba E2E y generación de matrices |
| `tests/` | Las pruebas automáticas (pytest) |
| `docs/cap7/` | Esta documentación técnica |

**Control de versiones.** Usamos Git, una herramienta que guarda cada cambio del código con su fecha, su autor y su motivo. El historial empieza el **01/12/2026**, y conviene explicar por qué:

- El primer *commit* (cada «foto» guardada del código) recoge el estado del prototipo tras su desarrollo entre el 26 y el 30 de noviembre, periodo en el que todavía no lo versionábamos. **No reconstruimos un historial ficticio** para aparentar lo contrario.
- A partir de ese *commit*, cada corrección se guarda por separado y con su motivo, de modo que se puede seguir la evolución del proyecto.
- Además, hay **integración continua** configurada en `.github/workflows/ci.yml`. El repositorio está publicado en GitHub con todo su historial y es público, de modo que cualquiera puede consultarlo: https://github.com/AlejandroVarela05/AquaTwin-Sentinel. Así, cada vez que se sube código, un servidor Linux ejecuta automáticamente las pruebas, el sistema completo con la prueba E2E y la de seguridad del bróker, y construye la imagen Docker.

## 7.2 Entornos

Un mismo sistema puede funcionar en dos **entornos**, que se eligen con una variable de configuración. El entorno de desarrollo es cómodo para programar y probar, mientras que el de producción es el que se usaría en una instalación real y, por tanto, es más estricto:

*Tabla 75. 7.2 Entornos. Fuente: elaboración propia a partir del repositorio.*

| | Desarrollo | Producción |
|---|---|---|
| Variable | `AQUATWIN_ENTORNO=desarrollo` (por defecto) | `AQUATWIN_ENTORNO=produccion` |
| MQTT | Puerto 1883 sin cifrar, solo accesible desde el propio equipo (127.0.0.1), y puerto 8883 cifrado disponible | **Solo el puerto 8883, cifrado con TLS** (`MQTT_TLS=1`) |
| Lectura de la API | Abierta: cualquiera puede consultar (rol LECTOR anónimo) | Exige un token de LECTOR |
| Panel del activo simulado | Publicado en el puerto 8766 | No se publica, ya que en una planta real no existiría |
| Fichero | `docker-compose.yml` | `docker-compose.yml` + `docker-compose.prod.yml` |

## 7.3 Contenedores y orquestación

Un **contenedor** es un paquete que incluye el programa y todo lo que necesita para funcionar (sistema base, bibliotecas, configuración), de forma que se comporta igual en cualquier ordenador. Para ello usamos Docker.

El sistema tiene una única imagen (`Dockerfile`, basada en Python 3.11-slim y ejecutada con un usuario sin privilegios, por seguridad) y tres servicios definidos en `docker-compose.yml`:

- `broker`, el servidor de mensajería;
- `activo`, la planta simulada;
- `gemelo`, el gemelo digital.

El gemelo y el activo esperan a que el bróker esté listo antes de arrancar. Para saberlo, cada servicio tiene una **comprobación de salud** (*healthcheck*): el puerto 1883 en el bróker y `GET /api/health` en el gemelo. Por otro lado, los datos se guardan en dos volúmenes, `secretos` y `lago`, que son espacios de almacenamiento independientes de los contenedores. Así, los datos sobreviven aunque los contenedores se borren y se vuelvan a crear.

```bash
docker compose build
docker compose up -d
docker compose ps
docker compose down          # parada (los volúmenes se conservan)
```

**Resultado de la verificación (01/12/2026, `docs/evidencias/docker_linux.txt`).** Lo probamos con Docker Desktop en contenedores **Linux ARM64**:

- la imagen se construye correctamente;
- **las 106 pruebas pasan dentro del contenedor**, con un usuario sin privilegios, en 3 ejecuciones seguidas (repetido el 08/12/2026 con la suite completa);
- `docker compose up -d` deja el bróker sano, el activo en línea y el gemelo conectado;
- **la prueba de seguridad (7/7) y la E2E (7/7) pasan contra los contenedores**;
- con la configuración de producción, el MQTT va cifrado entre contenedores, la API exige token para leer (responde 401, «no autorizado», si no se aporta) y no quedan expuestos ni el puerto 1883 ni el panel del activo.

Llevar el sistema a Linux fue muy útil, ya que destapó cinco problemas reales que en el equipo de desarrollo no aparecían. Todos están corregidos:

1. WNTR, la biblioteca que conecta Python con EPANET, no ofrece paquete precompilado para ARM64, así que hubo que compilarla.
2. Tampoco incluye la biblioteca EPANET para ARM64, de modo que la compilamos desde el código oficial, comprobando su huella SHA-256 para garantizar que es la versión auténtica.
3. EPANET escribe ficheros temporales en el directorio de trabajo, por lo que el usuario del contenedor necesitaba permisos de escritura.
4. Había una **condición de carrera** entre hilos: cuando dos partes del programa usaban EPANET a la vez, el gemelo podía cerrarse de golpe (ocurrió en 1 de cada 3 ejecuciones). Lo resolvimos con un cerrojo que obliga a usarlo por turnos.
5. El procedimiento de credenciales tenía un círculo vicioso: el gemelo necesitaba las credenciales del bróker y el bróker las del gemelo. Ahora el bróker las genera al arrancar.

Estas pruebas con contenedores se hicieron en nuestro propio ordenador. Después, la integración continua repitió la construcción y el arranque con Docker en una máquina distinta, con procesador x86-64 (§ 7.5).

## 7.4 Procedimientos (probados en el equipo de desarrollo)

Cada operación habitual tiene un procedimiento escrito y probado, para que no dependa de la memoria de nadie:

*Tabla 76. 7.4 Procedimientos (probados en el equipo de desarrollo). Fuente: elaboración propia a partir del repositorio.*

| Procedimiento | Orden | Qué hace | Verificado |
|---|---|---|---|
| Instalación | `python3 -m venv .venv && .venv/bin/pip install -r requirements.lock && .venv/bin/pip install -e .` | Crea un entorno aislado e instala las dependencias con sus versiones exactas fijadas | Sí, también en una instalación limpia (§ 7.5) |
| Credenciales | `.venv/bin/python scripts/configurar_credenciales.py --tls` | Genera las contraseñas MQTT (guardadas con Argon2, un algoritmo que impide recuperarlas aunque se robe el fichero), los tokens de cada rol y los certificados de pruebas para el cifrado | Sí |
| **Arranque** | `./scripts/arrancar_todo.sh` | Arranca el bróker, después el activo y por último el gemelo, esperando a que cada uno esté listo | Sí (E2E) |
| **Parada** | `./scripts/parar_todo.sh` | Para el gemelo, después el activo (que avisa de que se desconecta) y por último el bróker, de forma ordenada | Sí |
| **Copia de seguridad** | `./scripts/copia_seguridad.sh [destino]` | Copia el lago de datos, el histórico (de forma consistente, aunque el sistema esté escribiendo), la calibración y el catálogo en un `.tar.gz` con su huella SHA-256 | Sí (`docs/evidencias/copia_restauracion.txt`) |
| **Restauración** | `./scripts/restaurar.sh <copia.tar.gz>` | Comprueba la huella de la copia, para el sistema, restaura los datos y lo vuelve a arrancar | Sí (misma evidencia) |
| Recalibración | `.venv/bin/python scripts/campana_calibracion.py` | Ejecuta la campaña de medidas, ajusta, valida y carga la nueva calibración sin parar el gemelo | Sí |
| Pruebas | `.venv/bin/python -m pytest` y `.venv/bin/python scripts/prueba_extremo_a_extremo.py` | Pruebas unitarias, de integración y E2E | Sí |
| Seguridad del bróker | `.venv/bin/python scripts/prueba_broker_acl.py` | 7 comprobaciones de autenticación, cifrado y permisos | Sí |

Los secretos (`config/secretos/`) no se incluyen en la copia general, sino que se guardan aparte y cifrados. Esto se debe a que una copia de datos suele almacenarse en sitios con menos protección. Además, perderlos no es grave, ya que basta con volver a generarlos.

## 7.5 Despliegue en otra máquina

- **Instalación limpia.** Clonamos el repositorio en otra carpeta del mismo equipo, creamos un entorno virtual nuevo, instalamos desde `requirements.lock`, ejecutamos las pruebas y arrancamos el sistema (`docs/evidencias/despliegue_limpio.txt`). Así demostramos que el proyecto no depende de ficheros que estén fuera del repositorio.
- **Contenedores Linux ARM64.** El sistema completo, las pruebas y la E2E funcionan en un sistema operativo distinto del de desarrollo (`docs/evidencias/docker_linux.txt`).
- **Otra máquina: integración continua de GitHub (08/12/2026).** Al subir el repositorio, GitHub lo instaló desde cero en uno de sus servidores (Ubuntu 26.04, procesador x86-64), es decir, en un ordenador, un sistema operativo y una arquitectura distintos de los de desarrollo. Allí pasaron las 106 pruebas, la prueba de seguridad del bróker (7/7), la E2E con el sistema completo en marcha (7/7) y el ciclo de copia y restauración, y además se construyó y levantó la imagen Docker. Ejecución: https://github.com/AlejandroVarela05/AquaTwin-Sentinel/actions/runs/48093589279 (evidencia descargada en `docs/evidencias/ci_github.txt` y `docs/evidencias/ci_github/`). Esta comprobación se repite automáticamente cada vez que se sube un cambio.
- **Criterio del profesor (02/12/2026).** Nos indicó que bastaba con que el sistema funcionara en nuestro equipo (`docs/evidencias/criterio_profesor_despliegue.txt`). Aun así, gracias a la integración continua hemos podido demostrarlo también en otra máquina.


# 8. Verificación, validación y plan de sostenimiento

Antes de empezar conviene distinguir dos palabras que a menudo se confunden:

- **verificar** es comprobar que el sistema hace lo que dicen los requisitos («¿lo hemos construido bien?»);
- **validar** es comprobar que lo que hace sirve y se parece a la realidad («¿hemos construido lo correcto?»).

Este documento explica cómo hemos hecho ambas cosas y, a continuación, cómo se mantendría el gemelo en funcionamiento a lo largo del tiempo, que es lo que llamamos **sostenimiento**.

## 8.1 Estrategia

Las pruebas se organizan por niveles, de lo más pequeño a lo más grande. Esto se debe a que, si una pieza falla por separado, es mucho más fácil encontrar el error que si se descubre con todo el sistema en marcha:

*Tabla 77. 8.1 Estrategia. Fuente: elaboración propia a partir del repositorio.*

| Nivel | Qué se comprueba | Cómo | Dónde |
|---|---|---|---|
| Unidad / componente | Cada pieza por separado: hidráulica, red, procedencia de los datos, decisión, calidad del dato, lago de datos y enclavamientos | pytest (`tests/`) | En local, sin red |
| Integración | Que el activo y el gemelo se entienden, usando el mismo formato de mensaje pero sin red de por medio (`test_vivo.py`) | pytest | En local |
| Sistema (E2E, de extremo a extremo) | El recorrido completo: activo → MQTT → conector → modelo → servicio → usuario → comando → activo | `scripts/prueba_extremo_a_extremo.py` con el sistema desplegado | En local, con 3 procesos |
| Seguridad | Autenticación, cifrado TLS y permisos de acceso (ACL) | `scripts/prueba_broker_acl.py` y `test_api_vivo_exige_roles` | En local |
| Validación de modelos | M-BOMBA con datos del fabricante; M-HID con configuraciones independientes; M1 con episodios separados | Documento 6 | En local |
| Despliegue | Instalación desde cero, arranque, copia y restauración | `scripts/prueba_despliegue_limpio.sh` | En una carpeta limpia del mismo equipo |

## 8.2 Matriz de verificación

La matriz completa recoge, para cada uno de los 32 requisitos, el método, el lugar, el criterio, las evidencias y el resultado. No la escribimos a mano, sino que se **genera automáticamente** a partir de los resultados reales de las pruebas: ver `08b_MATRIZ_VERIFICACION.md` y `matriz_verificacion.csv`. Gracias a ello, la documentación no puede decir que algo funciona si las pruebas dicen lo contrario.

## 8.3 Puntos con matices: análisis y acciones

Todos los requisitos se cumplen. Aun así, por transparencia, recogemos aquí los aspectos que conviene matizar y lo que haríamos en una siguiente fase:

*Tabla 78. 8.3 Puntos con matices: análisis y acciones. Fuente: elaboración propia a partir del repositorio.*

| Aspecto | Situación | Causa | Acción propuesta | Responsable | Plazo |
|---|---|---|---|---|---|
| REQ-32 Despliegue en otra máquina | **CUMPLE**: probado en otra máquina el 08/12/2026 | — | La integración continua de GitHub lo instala y lo prueba desde cero en cada push (Ubuntu x86-64): 106 pruebas, bróker 7/7, E2E 7/7, copia y restauración, y Docker (https://github.com/AlejandroVarela05/AquaTwin-Sentinel/actions/runs/48093589279) | Nicolás Bentosinos Bouchot | Continuo, en cada push |
| Contenedores | **Probados** en Linux ARM64 (01/12/2026 y 08/12/2026) y en x86-64 en la integración continua (08/12/2026) | — | Mantener la construcción de la imagen en la integración continua | Alejandro Varela García | Continuo, en cada push |
| Historial de versiones | Disponible desde el 01/12/2026 (antes no se versionaba) | El desarrollo inicial no se guardó en Git | Mantener cambios pequeños y bien explicados, sin reconstruir un historial ficticio | Equipo | Continuo |
| REQ-06 Validación de M-HID | CUMPLE, pero frente al **simulador** | No disponemos de una instalación real | Si se consiguen datos de una instalación real, repetir la campaña (`campana_calibracion.py` admite cualquier fuente que publique el mismo catálogo de tags) | — | Fuera del alcance académico |
| Contraste del concepto de operación | No se ha hecho con usuarios externos | Requiere entrevistar a profesionales ajenos al equipo (un jefe de mantenimiento, un socorrista jefe) | Entrevista breve siguiendo el guion del documento 1, § 1.10 | Equipo | Siguiente fase del proyecto |

## 8.4 Plan de sostenimiento

Un gemelo digital no se instala y se olvida: los equipos se desgastan, los sensores pierden precisión, el software necesita actualizaciones y la normativa cambia. Por eso definimos quién hace qué y cada cuánto tiempo.

### Usuarios y roles

El sistema tiene tres roles técnicos, de menor a mayor permiso, y cada uno se asigna a un tipo de persona:

*Tabla 79. Usuarios y roles. Fuente: elaboración propia a partir del repositorio.*

| Rol (sistema) | Persona tipo | Puede | Responsable de |
|---|---|---|---|
| LECTOR | Socorrista jefe, dirección | Consultar el estado, el histórico y las alertas | — |
| OPERADOR | Operador de la sala de bombas (por turnos) | Además, aplicar recomendaciones y enviar comandos | Confirmar en campo antes de rearmar un equipo y registrar las incidencias |
| ADMIN | Administrador del gemelo (técnico de mantenimiento designado) | Además, recargar la calibración y gestionar credenciales y copias | Disponibilidad, copias, recalibración y cambios |
| Responsable de calidad del agua | Técnico del titular del vaso | Rol LECTOR, y además recibe las alertas relacionadas con el RD 742/2013 | Decidir el cierre del vaso |

### Periodicidades concretas

*Tabla 80. Periodicidades concretas. Fuente: elaboración propia a partir del repositorio.*

| Tarea | Periodicidad | Responsable | Procedimiento / criterio |
|---|---|---|---|
| Revisar las alertas activas y las incidencias del turno | Cada turno | Operador | Panel «En vivo»; cada incidencia con fecha, tag y acción tomada |
| Comprobar la salud del sistema (`/api/health`, mensajes perdidos, antigüedad de los datos) | Diaria | Administrador | Mensajes perdidos según el número de secuencia = 0; antigüedad de los datos < 6 s |
| Copia de seguridad | Diaria (automática con `cron`, el programador de tareas del sistema) y antes de cada cambio | Administrador | `copia_seguridad.sh`; conservar 30 copias diarias y 12 mensuales |
| Prueba de restauración | Trimestral | Administrador | `restaurar.sh` en un entorno de pruebas; debe recuperarse el mismo número de lecturas. Una copia que nunca se ha probado a restaurar no ofrece ninguna garantía |
| Prueba de seguridad del bróker | Tras cada cambio de configuración, y trimestral | Administrador | `prueba_broker_acl.py` con 7/7 |
| Rotación de credenciales y tokens | Semestral, o inmediata si alguna se ve comprometida | Administrador | `configurar_credenciales.py --forzar` y entrega de las nuevas credenciales |
| Calibración de instrumentos (certificados) | Anual, o según indique el fabricante | Mantenimiento | Actualizar `ultima_calibracion` en la maqueta |
| **Revalidación de M-HID** | **Al inicio de cada temporada**, tras cualquier cambio físico (bomba, rodete, tuberías, válvulas) y si el residuo medio de una señal supera 1 σ durante una semana sin un fallo identificado (señal de que el modelo se ha ido separando de la realidad) | Administrador y mantenimiento | `campana_calibracion.py`. Solo se acepta si cumple los criterios del documento 6; si no, se mantiene la calibración anterior y se abre una incidencia |
| Revisión de M-BOMBA | Al cambiar de bomba o de rodete | Mantenimiento | Repetir la validación con la curva del nuevo modelo |
| Revisión de los umbrales de diagnóstico (h, λ, persistencia) | Semestral | Administrador | Menos de 0,5 falsas alarmas por cada 100 h en el histórico de operación normal |
| Actualización de dependencias | Trimestral (las de seguridad, inmediatamente) | Administrador | Regenerar `requirements.lock` y ejecutar todas las pruebas y la E2E antes de desplegar |
| Revisión normativa (RD 742/2013, Decreto 119/2019, RD 487/2022) | Anual, y siempre que se publiquen cambios en el BOE o el DOG | Responsable de calidad | `legal/MATRIZ_NORMATIVA.csv` |

### Gestión de incidencias

Cada incidencia sigue siempre el mismo recorrido, para que ninguna se quede a medias:

1. **Detección**, por una alerta del gemelo o por aviso del operador.
2. **Registro**, con la fecha, el tag o elemento de la maqueta y la gravedad.
3. **Clasificación**, ya que no es lo mismo una avería que un error del sistema. Puede ser **del activo** (avería real de la instalación), **del dato** (fallo de un instrumento) o **del gemelo** (error del modelo o del *software*).
4. **Resolución.** En los fallos del gemelo, esto implica corregir el error, añadir una prueba que impida que se repita (prueba de regresión) y publicar una nueva versión.
5. **Cierre**, con una evidencia de que se ha resuelto.

Si el gemelo deja de estar disponible, **la instalación sigue funcionando con sus procedimientos locales**. Esto es así porque el gemelo es una herramienta de apoyo a la decisión y no un elemento de seguridad: las protecciones físicas de las bombas no dependen de él.

### Gestión de cambios y versiones

- Cualquier cambio en el modelo, el catálogo o los umbrales tiene que pasar todas las pruebas y la E2E antes de usarse.
- Los parámetros llevan una huella (*hash*) que permite saber exactamente qué versión se está usando. Asimismo, cada calibración lleva su fecha y su resultado de validación.
- Una recalibración que no cumple los criterios no se despliega.
- Los entornos de desarrollo y producción están separados (documento 7, § 7.2), de modo que las pruebas nunca afectan a la operación.

## 8.5 Informe de pruebas

El resumen de la última ejecución está en `docs/INFORME_PRUEBAS.md`, y las evidencias, en `docs/evidencias/`: `pytest.xml`, `e2e_resultados.json`, `prueba_broker_acl.txt`, `despliegue_limpio.txt` y `copia_restauracion.txt`.


# Matriz de verificación (generada)

Esta matriz se genera automáticamente a partir de los resultados reales de las pruebas (`docs/evidencias/pytest.xml`, `docs/evidencias/e2e_resultados.json`) y de las evidencias de inspección registradas. Para cada requisito indica cómo se verifica, dónde, con qué criterio y qué resultado se obtuvo. Gracias a ello, la documentación no puede afirmar que algo funciona si las pruebas dicen lo contrario. **32 cumplen · 0 no cumplen · 0 sin verificar** de 32.

*Tabla 81. Matriz de verificación (generada). Fuente: elaboración propia a partir del repositorio.*

| Requisito | Prio. | Método | Lugar | Criterio | Evidencias [resultado] | Resultado |
|---|---|---|---|---|---|---|
| REQ-01 | I | Prueba de extremo a extremo | inspección de la evidencia registrada; pytest local (macOS, Python 3.11); sistema desplegado en local (bróker + activo + gemelo) | Mensajes perdidos por secuencia = 0 en operación normal; 27 tags presentes en /api/vivo/estado | E2E-01 [PASA]<br>test_vqk_rechaza_mensajes_mal_formados [PASA]<br>docs/evidencias/estabilidad.json [EVIDENCIA] | **CUMPLE** |
| REQ-02 | I | Prueba automática | pytest local (macOS, Python 3.11) | Mensaje mal formado -> rechazado y registrado en el lago; el resto se procesa | test_vqk_rechaza_mensajes_mal_formados [PASA]<br>test_lago_guarda_en_bruto_antes_de_procesar_incluso_rechazados [PASA] | **CUMPLE** |
| REQ-03 | I | Prueba automática | pytest local (macOS, Python 3.11) | Cada regla produce la calidad y el motivo indicados | test_calidad_fuera_de_rango_y_dato_obsoleto [PASA]<br>test_sensor_congelado_se_detecta_por_calidad [PASA]<br>test_activo_desconectado_marca_todo_bad_y_suspende_diagnostico [PASA] | **CUMPLE** |
| REQ-04 | I | Prueba de extremo a extremo | pytest local (macOS, Python 3.11); sistema desplegado en local (bróker + activo + gemelo) | Suscripción SSE con foto cada 1 s; edad mostrada < 5 s con el activo en línea | E2E-01 [PASA]<br>test_frontend_y_figuras_servidos [PASA] | **CUMPLE** |
| REQ-05 | I | Prueba automática | pytest local (macOS, Python 3.11) | 28/25/50 L/s ±5 %; continuidad < 0,01 L/s | test_caso_base_entrega_caudal_de_diseno [PASA]<br>test_continuidad_y_ecuacion_de_energia [PASA]<br>test_inp_base_se_abre_y_ejecuta_sin_errores [PASA] | **CUMPLE** |
| REQ-06 | I | Análisis | pytest local (macOS, Python 3.11) | RMSE validación: caudal tobogán ≤ 1,0 L/s; total ≤ 2,0 L/s; presión ≤ 0,5 m; potencia ≤ 1,0 kW | test_m_hid_calibrado_cumple_criterios_en_validacion_independiente [PASA] | **CUMPLE** |
| REQ-07 | I | Análisis | pytest local (macOS, Python 3.11) | Error máximo ≤ 5 % de H en los 9 puntos del rodete de validación | test_m_bomba_validada_con_datos_reales_de_catalogo [PASA]<br>test_curva_lowara_extraida_coincide_con_lecturas_de_la_grafica [PASA] | **CUMPLE** |
| REQ-08 | I | Prueba automática | inspección de la evidencia registrada; pytest local (macOS, Python 3.11); sistema desplegado en local (bróker + activo + gemelo) | 0 ciclos con diagnóstico anómalo en 40 ciclos (prueba), en 60 s (E2E) y en 10 min de operación continua (estabilidad) | test_operacion_normal_sin_falsas_alarmas [PASA]<br>E2E-01 [PASA]<br>docs/evidencias/estabilidad.json [EVIDENCIA] | **CUMPLE** |
| REQ-09 | I | Prueba automática | pytest local (macOS, Python 3.11); sistema desplegado en local (bróker + activo + gemelo) | Diagnóstico «fuga_ramal_A» en < 60 s; error de la estimación del caudal de fuga < 25 % | test_fuga_ramal_A_se_diagnostica_y_se_estima [PASA]<br>E2E-03 [PASA] | **CUMPLE** |
| REQ-10 | I | Prueba automática | pytest local (macOS, Python 3.11); sistema desplegado en local (bróker + activo + gemelo) | Motivo «posible_congelado» y alerta sensor_<tag> activas | test_sensor_congelado_se_detecta_por_calidad [PASA]<br>test_sensor_congelado_se_detecta [PASA]<br>E2E-04 [PASA] | **CUMPLE** |
| REQ-11 | I | Análisis | pytest local (macOS, Python 3.11) | F1(M1) > F1(M0); sin fuga de información entre entrenamiento y prueba | test_ia_metricas_calculadas_y_m1_supera_a_m0 [PASA]<br>test_ia_division_por_episodio_sin_fuga_de_informacion [PASA] | **CUMPLE** |
| REQ-12 | D | Prueba automática | pytest local (macOS, Python 3.11) | Para una fuga, la ruta termina en RAMAL-A | test_fuga_ramal_A_se_diagnostica_y_se_estima [PASA] | **CUMPLE** |
| REQ-13 | I | Prueba automática | pytest local (macOS, Python 3.11) | Opción elegida admisible; sin opción admisible -> PARADA / REVISIÓN | test_nunca_elige_inviable_aunque_gaste_menos [PASA]<br>test_sin_solucion_admisible_recomienda_parar [PASA] | **CUMPLE** |
| REQ-14 | I | Prueba automática | pytest local (macOS, Python 3.11); sistema desplegado en local (bróker + activo + gemelo) | Recomendación con P2 y dos toboganes dentro de su ventana | test_disparo_P1_genera_recomendacion_y_el_lazo_la_ejecuta [PASA]<br>test_con_p2_gana_una_opcion_admisible_y_tres_toboganes_es_inviable [PASA]<br>E2E-02 [PASA] | **CUMPLE** |
| REQ-15 | I | Prueba de extremo a extremo | pytest local (macOS, Python 3.11); sistema desplegado en local (bróker + activo + gemelo) | Estado de la recomendación «aplicada» tras la respuesta EJECUTADO; entrada en auditoria.jsonl | E2E-02 [PASA]<br>E2E-03 [PASA]<br>test_disparo_P1_genera_recomendacion_y_el_lazo_la_ejecuta [PASA] | **CUMPLE** |
| REQ-16 | I | Prueba automática | pytest local (macOS, Python 3.11); sistema desplegado en local (bróker + activo + gemelo) | Comandos inseguros -> RECHAZADO con motivo | test_enclavamientos_del_activo [PASA]<br>E2E-02 [PASA] | **CUMPLE** |
| REQ-17 | I | Prueba automática | pytest local (macOS, Python 3.11); sistema desplegado en local (bróker + activo + gemelo) | Recomendación suspendida o PARADA / REVISIÓN | test_sensor_esencial_averiado_recomienda_parar [PASA]<br>test_activo_desconectado_marca_todo_bad_y_suspende_diagnostico [PASA]<br>E2E-05 [PASA] | **CUMPLE** |
| REQ-18 | I | Prueba automática | pytest local (macOS, Python 3.11); sistema desplegado en local (bróker + activo + gemelo) | Alerta con destinatario «Responsable de calidad del agua» y referencia normativa | test_calidad_agua_alerta_al_responsable [PASA]<br>test_alarmas_de_calidad_con_umbrales_del_rd742 [PASA]<br>E2E-07 [PASA] | **CUMPLE** |
| REQ-19 | I | Prueba automática | pytest local (macOS, Python 3.11) | Misma configuración -> mismo resultado; ficheros presentes | test_cada_escenario_tiene_ficha_kpis_y_explicacion [PASA]<br>test_reproducibilidad_misma_configuracion_mismo_resultado [PASA]<br>test_escenarios_eps_guardan_inp_rpt_y_serie [PASA] | **CUMPLE** |
| REQ-20 | I | Prueba automática | pytest local (macOS, Python 3.11) | /api/simulate responde y coincide con el caso base | test_simulate_instante_coincide_con_caso_base [PASA]<br>test_simulate_parar_p1_cambia_resultado [PASA]<br>test_entradas_invalidas_dan_error_controlado [PASA] | **CUMPLE** |
| REQ-21 | D | Prueba automática | pytest local (macOS, Python 3.11) | Prueba de veracidad superada | test_aquabot_veracidad [PASA]<br>test_aquabot_escenario_inexistente_dice_no_sabemos [PASA]<br>test_aquabot_cita_escenario_y_fichero [PASA] | **CUMPLE** |
| REQ-22 | I | Prueba automática | pytest local (macOS, Python 3.11) | Fichero raw/AAAA-MM-DD.jsonl con aceptados y rechazados; /api/vivo/historico responde | test_lago_guarda_en_bruto_antes_de_procesar_incluso_rechazados [PASA]<br>test_dato_reenviado_tras_corte_va_al_historico_sin_pisar_el_actual [PASA] | **CUMPLE** |
| REQ-23 | I | Prueba de extremo a extremo | pytest local (macOS, Python 3.11); sistema desplegado en local (bróker + activo + gemelo) | Lecturas «retrasado» en el histórico tras el corte; estado GOOD tras reconectar | E2E-05 [PASA]<br>test_dato_reenviado_tras_corte_va_al_historico_sin_pisar_el_actual [PASA] | **CUMPLE** |
| REQ-24 | I | Inspección | inspección de la evidencia registrada | Anónimo y contraseña errónea rechazados; el activo no puede publicar comandos ni el gemelo medidas | docs/evidencias/prueba_broker_acl.txt [EVIDENCIA] | **CUMPLE** |
| REQ-25 | I | Prueba automática | pytest local (macOS, Python 3.11); sistema desplegado en local (bróker + activo + gemelo) | Sin token -> 401; LECTOR -> 403 | test_api_vivo_exige_roles [PASA]<br>E2E-06 [PASA] | **CUMPLE** |
| REQ-26 | I | Prueba automática | pytest local (macOS, Python 3.11) | Parámetro sin fuente -> error | test_todos_los_parametros_tienen_procedencia_y_fuente_registrada [PASA]<br>test_parametro_sin_fuente_bloquea [PASA]<br>test_hipotesis_no_puede_ser_clase_A [PASA] | **CUMPLE** |
| REQ-27 | I | Inspección | pytest local (macOS, Python 3.11) | Ningún módulo del gemelo referencia el fichero de verdad oculta | test_gemelo_no_lee_la_verdad_oculta_del_activo [PASA] | **CUMPLE** |
| REQ-28 | D | Prueba automática | pytest local (macOS, Python 3.11) | Todos los tramos del modelo y todos los instrumentos están en el .glb con sus tags | test_maqueta_glb_ids_y_tags_coinciden [PASA]<br>test_ids_de_red_coinciden_con_el_inp [PASA] | **CUMPLE** |
| REQ-29 | I | Inspección | inspección de la evidencia registrada; sistema desplegado en local (bróker + activo + gemelo) | Tres servicios en marcha y /api/health con gemelo_vivo.activo = online | E2E-01 [PASA]<br>docs/evidencias/despliegue_limpio.txt [EVIDENCIA]<br>docs/evidencias/docker_linux.txt [EVIDENCIA] | **CUMPLE** |
| REQ-30 | I | Inspección | inspección de la evidencia registrada | Copia con SHA-256 verificada y restauración con el mismo número de lecturas | docs/evidencias/copia_restauracion.txt [EVIDENCIA] | **CUMPLE** |
| REQ-31 | D | Inspección | pytest local (macOS, Python 3.11) | scripts/campana_calibracion.py genera model/calibracion_activo.yaml y /api/vivo/calibracion/recargar lo aplica | test_m_hid_calibrado_cumple_criterios_en_validacion_independiente [PASA] | **CUMPLE** |
| REQ-32 | D | Inspección | inspección de la evidencia registrada | Instalación desde cero, pruebas, E2E y Docker superados en una máquina distinta (runner Ubuntu x86-64 de GitHub). Además: instalación limpia y contenedores Linux en el equipo de desarrollo | docs/evidencias/ci_github.txt [EVIDENCIA]<br>docs/evidencias/despliegue_limpio.txt [EVIDENCIA]<br>docs/evidencias/docker_linux.txt [EVIDENCIA]<br>docs/evidencias/criterio_profesor_despliegue.txt [EVIDENCIA] | **CUMPLE** |


# 9. Glosario

Este glosario reúne los términos técnicos que aparecen en la documentación, explicados de forma que se puedan entender sin conocimientos previos de gemelos digitales ni de hidráulica. Cuando un término tiene un significado particular en este proyecto, lo indicamos.

*Tabla 82. 9. Glosario. Fuente: elaboración propia a partir del repositorio.*

| Término | Qué significa en este proyecto |
|---|---|
| Activo | El objeto real que el gemelo representa: la zona de tres toboganes. En el prototipo lo sustituye un **simulador** (`simulador/`), ya que no disponemos de una instalación real |
| Activo simulado | Programa que hace de instalación real. Calcula la física con EPANET usando unos parámetros **ocultos** que el gemelo no conoce, añade el error típico de los instrumentos y publica las medidas por MQTT. No es una planta real, pero obliga al gemelo a trabajar igual que lo haría con una |
| ACL | Lista de control de acceso. Define qué usuario puede publicar, suscribirse o recibir mensajes en cada tópico MQTT, del mismo modo que una lista de invitados define quién entra a cada sala |
| AMFE | Análisis modal de fallos y efectos (`engineering/AMFE_RIESGOS.md`). Es un método para enumerar de forma sistemática qué puede fallar, qué consecuencias tendría y con qué gravedad. De él salen los modos de fallo que el gemelo sabe diagnosticar |
| API | Interfaz de programación. Es la «ventanilla» a través de la cual otros programas (como el panel web) piden datos al gemelo o le envían órdenes |
| As-built | Documentación de la instalación «tal como se construyó»: número de serie, firmware, fecha de calibración, etc. En este proyecto figura como «N/D (activo ficticio)», ya que la instalación no existe |
| Bróker | Servidor MQTT que recibe los mensajes y los reparte a quien los ha pedido, como una oficina de correos (`broker/broker.py`) |
| Calidad del dato (Q) | Etiqueta que acompaña a cada medida e indica cuánto podemos fiarnos de ella: GOOD (buena), UNCERTAIN (dudosa) o BAD (mala). Combina la calidad que declara el instrumento con la evaluación del propio gemelo (si el valor está en rango, si es reciente, si está congelado o si el equipo se ha desconectado) |
| Calibración | Ajuste de los parámetros del modelo (rugosidad, factor de altura de P1 y presión de tobera) para que sus resultados coincidan con las medidas. Es parecido a ajustar una báscula para que marque el peso correcto |
| Clase de dato A/B/C | Clasificación según la procedencia de cada dato. A: real y documentado con su fuente. B: derivado de forma reproducible a partir de datos A. C: hipótesis o dato sintético |
| CONOPS | Concepto de operación. Explica para qué sirve el gemelo, a quién le sirve y en qué situaciones (documento 1) |
| E2E | Prueba de extremo a extremo (*end to end*). Comprueba el sistema completo funcionando, desde el sensor de la planta hasta el usuario y de vuelta |
| EPANET 2.2 | Programa de cálculo de redes de tuberías a presión, desarrollado por la Agencia de Protección Ambiental de EE. UU. (EPA). Es de uso libre y muy extendido, y es el único motor físico del gemelo |
| EPS | Simulación en periodo extendido. En lugar de calcular un único instante, calcula una jornada completa de 24 horas en pasos de 5 minutos |
| EWMA | Media móvil exponencialmente ponderada. Es una media que da más peso a los valores recientes, de modo que suaviza el ruido de las medidas pero reacciona cuando una desviación se mantiene en el tiempo |
| Firma de fallo | El patrón de desviaciones que deja cada tipo de fallo en el conjunto de sensores, calculado simulando ese fallo con EPANET. Funciona como una huella dactilar: el gemelo compara lo que observa con cada firma para saber qué está pasando |
| Gemelo / sombra digital | En una **sombra digital** los datos viajan automáticamente solo del activo al modelo. En cambio, en un **gemelo digital** también vuelven del modelo al activo. El nuestro es un gemelo con lazo **supervisado**, ya que la vuelta siempre pasa por la confirmación del operador (CONOPS § 1.7) |
| glTF | Formato estándar y abierto de modelos 3D, mantenido por el consorcio Khronos. El fichero `.glb` es su versión binaria, en un único archivo |
| Lago de datos | Almacén donde se guarda en bruto, sin modificar, todo lo que se recibe, antes de procesarlo (`data/lake/raw/`). Así, si un procesamiento resulta erróneo, siempre se puede repetir desde el original |
| Lazo de retorno | El camino de vuelta del gemelo al activo: una recomendación que confirma el operador se convierte en un comando MQTT, pasa por los enclavamientos de seguridad y, finalmente, se ejecuta |
| LWT (testamento) | Mensaje que el bróker publica en nombre de un cliente que se desconecta sin despedirse. Gracias a él sabemos que el activo ha caído, en vez de pensar simplemente que «no hay novedades» |
| M-BOMBA, M-HID, M-DIAG, M-DEC | Los modelos de la bomba, hidráulico, de diagnóstico y de decisión (documento 6) |
| M0 / M1 / M2 | Los detectores que comparamos: umbrales fijos / residuos frente al modelo físico suavizados con EWMA / bosque aleatorio (aprendizaje automático) |
| Maqueta digital | La estructura jerárquica de la instalación junto con su modelo 3D estándar, enlazados con los tags (documento 5) |
| MQTT | Protocolo de mensajería ligero, muy usado en el internet de las cosas (IoT), basado en publicar y suscribirse a temas (versión 3.1.1) |
| NPSH | Margen de presión que necesita una bomba en la entrada para que el agua no llegue a hervir por baja presión (cavitación), algo que la dañaría |
| QoS 1 | Nivel de calidad de servicio de MQTT «al menos una vez»: el mensaje se reenvía hasta que se confirma su recepción, de modo que no se pierde, aunque podría llegar duplicado |
| Residuo | La diferencia entre lo que se mide y lo que el modelo esperaba, dividida por su incertidumbre (σ). Un residuo cercano a 0 indica normalidad; uno grande y persistente indica que algo ocurre |
| Restricción dura | Condición que una opción tiene que cumplir siempre (rango de caudal, NPSH, sensores fiables). No se puede compensar con otras ventajas: por mucho que una opción ahorre energía, si incumple una restricción dura se descarta |
| Retenido (mensaje) | El último mensaje de un tópico que el bróker guarda para entregarlo a quien se suscriba más tarde, de modo que un nuevo cliente conoce el estado actual sin esperar a la siguiente medida |
| RMSE | Raíz del error cuadrático medio. Es el error típico de un modelo, expresado en las mismas unidades que la variable |
| SSE | *Server-Sent Events*. Mecanismo por el que el servidor envía actualizaciones al navegador en cuanto se producen, sin que la página tenga que preguntar continuamente |
| Tag | Señal con un identificador único, por ejemplo FT-A, el caudal del tobogán A |
| TCV | Válvula de control de pérdida de carga. Así se representan en EPANET las válvulas de equilibrado, que frenan más o menos el agua para repartir el caudal entre toboganes |
| TLS | Protocolo de cifrado de las comunicaciones, el mismo que protege las páginas web «https». Impide que un tercero lea o modifique los mensajes |
| Token | Clave larga que identifica a un usuario ante la API y determina qué rol tiene (LECTOR, OPERADOR o ADMIN) |
| UNS | Espacio unificado de nombres. Es la jerarquía de tópicos MQTT, que refleja la organización de la planta (parque › zona › sistema › equipo) |
| V/Q/K | Estructura de cada mensaje de medida: valor (V), calidad (Q) y clave del tag (K), junto con la marca de tiempo de origen |
| Ventana de caudal | Rango de caudal que fija el fabricante del tobogán para que funcione de forma segura. Con poca agua los usuarios pueden frenarse; con demasiada, salir despedidos |
| Verdad oculta | Los parámetros del activo simulado que el gemelo no conoce y tiene que estimar mediante la calibración, igual que ocurriría con una instalación real |


# Bibliografía

Formato APA 7. Solo fuentes leídas (las normas UNE/EN de pago no se han leído y no se citan como fuente de ningún umbral).

- AENOR (tienda en línea). (2025). *UNE-EN 15288-1:2019+A1:2025 Piscinas de uso público. Parte 1 (ficha de producto)* [ficha comercial de norma]. https://tienda.aenor.com/es/p/norma-une-en-15288-1-2019-a1-2025-n0074230 Consultado el 2026-11-26.
- AENOR (tienda en línea). (2026). *DIN EN 1069-2:2026-09 Water slides - Part 2: Instructions (ficha de producto)* [ficha comercial de norma]. https://tienda.aenor.com/es/p/norma-din-en-1069-2-2026-09-404064857 Consultado el 2026-11-26.
- AENOR (tienda en línea). (2026). *EN 1069-1:2026 Water slides - Part 1 (ficha de producto)* [ficha comercial de norma]. https://tienda.aenor.com/es/p/norma-cen-en-1069-1-2026-80286 Consultado el 2026-11-26.
- AENOR (tienda en línea). (2026). *UNE-EN 13451-3:2023+A1:2026 Equipamiento para piscinas. Parte 3 (ficha de producto)* [ficha comercial de norma]. https://tienda.aenor.com/p/norma-une-en-13451-3-2023-a1-2026-n0075584 Consultado el 2026-11-26.
- AQUARENA. (2017). *AQUARENA image brochure 2017 (EN)* [catálogo de fabricante]. https://www.aquarena.com/wp-content/uploads/2017/06/aquarena_image2017_E_web.pdf Consultado el 2026-11-26.
- AQUARENA. (s. f.). *AquaRacer (ficha web)* [ficha de producto]. https://www.aquarena.com/en/waterslides/tubeslides/aquaracer/ Consultado el 2026-11-26.
- AQUARENA. (s. f.). *Bodyslide flumes / open water slides (ficha web)* [ficha de producto]. https://www.aquarena.com/en/waterslides/bodyslides/flumes/ Consultado el 2026-11-26.
- AQUARENA. (s. f.). *TurboSlide (ficha web)* [ficha de producto]. https://www.aquarena.com/en/waterslides/adrenalinslides/turboslide/ Consultado el 2026-11-26.
- Agencia Estatal Boletín Oficial del Estado. (2026). *Análisis jurídico del RD 487/2022 (modificación por RD 614/2024)* [ficha BOE]. https://www.boe.es/buscar/doc.php?id=BOE-A-2022-10297 Consultado el 2026-11-26.
- Agencia Estatal Boletín Oficial del Estado. (2026). *Análisis jurídico del RD 742/2013 (referencias posteriores)* [ficha BOE]. https://www.boe.es/buscar/doc.php?id=BOE-A-2013-10580 Consultado el 2026-11-26.
- Comisión Europea (DOUE L 272, copia BOE). (2019). *Reglamento (UE) 2019/1781 de la Comisión, de 1 de octubre de 2019, requisitos de diseño ecológico para motores eléctricos y variadores de velocidad* [legislación UE (DOUE)]. https://www.boe.es/doue/2019/272/L00075-00094.pdf Consultado el 2026-11-26.
- Equipo. (2026). *AquaTwin: propuesta al profesor (presentación previa)* [documento del equipo].
- España. Ministerio de Sanidad, Servicios Sociales e Igualdad. (2013). *Real Decreto 742/2013, de 27 de septiembre, por el que se establecen los criterios técnico-sanitarios de las piscinas (texto consolidado)* [legislación (consolidación informativa)]. https://www.boe.es/eli/es/rd/2013/09/27/742/con Consultado el 2026-11-26.
- España. Ministerio de Sanidad. (2022). *Real Decreto 487/2022, de 21 de junio, por el que se establecen los requisitos sanitarios para la prevención y el control de la legionelosis (consolidado)* [legislación (consolidación informativa)]. https://www.boe.es/eli/es/rd/2022/06/21/487/con Consultado el 2026-11-26.
- España. Ministerio de la Presidencia, Justicia y Relaciones con las Cortes. (2026). *Real Decreto 952/2026, de 4 de noviembre, por el que se regula el registro y las condiciones de autorización, fabricación, comercialización y uso de biocidas* [legislación (texto original)]. https://www.boe.es/eli/es/rd/2026/11/04/952 Consultado el 2026-11-26.
- Eurostat. (2026). *Electricity prices for non-household consumers - bi-annual data (nrg_pc_205), ES, 20-499 MWh* [dataset oficial]. https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/nrg_pc_205?format=JSON&lang=EN&geo=ES&nrg_cons=MWH20-499&tax=X_VAT&currency=EUR&unit=KWH&sinceTimePeriod=2023-S1 Consultado el 2026-11-26.
- Eurostat. (2026). *Electricity prices for non-household consumers - bi-annual data (nrg_pc_205), ES, 500-1999 MWh* [dataset oficial]. https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/nrg_pc_205?format=JSON&lang=EN&geo=ES&nrg_cons=MWH500-1999&tax=X_VAT&currency=EUR&unit=KWH&sinceTimePeriod=2023-S1 Consultado el 2026-11-26.
- Instituto Nacional de Estadística. (2026). *Estadística sobre el suministro y saneamiento del agua. Año 2024* [estadística oficial]. https://ine.es/dyngs/Prensa/es/ESSA2024.htm Consultado el 2026-11-26.
- Khronos Group. (2021). *glTF 2.0 Specification* [especificación técnica]. https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html
- Kritzinger, W., Karner, M., Traar, G., Henjes, J., & Sihn, W. (2018). Digital Twin in manufacturing: A categorical literature review and classification. *IFAC-PapersOnLine, 51*(11), 1016–1022.
- OASIS. (2014). *MQTT Version 3.1.1* (OASIS Standard) [especificación técnica].
- U.S. Environmental Protection Agency. (2021). *EPANET 2.2 Manual del usuario (versión en español)* [manual técnico]. https://www.epa.gov/system/files/documents/2021-07/epanet_users_manual_2.2.0-1.pdf Consultado el 2026-11-26.
- U.S. Environmental Protection Agency. (s. f.). *EPANET: Application for Modeling Drinking Water Distribution Systems* [web institucional]. https://www.epa.gov/water-research/epanet Consultado el 2026-11-26.
- UIE. (2026). *Caso naval: informe al armador (enunciado)* [documento docente].
- UIE. (2026). *Caso naval: rúbrica* [documento docente].
- UIE. (2026). *Contrato de Enseñanza-Aprendizaje «Empresa Inteligente y Gemelos Digitales» G26GXX4.08A, curso 2026-2027* [documento docente].
- UIE. (2026). *Práctica ciudad: la ampliación de Outeiro (enunciado)* [documento docente].
- UIE. (2026). *Práctica ciudad: rúbrica* [documento docente].
- USEPA / Sandia National Laboratories. (s. f.). *WNTR: Water Network Tool for Resilience (repositorio)* [repositorio de software]. https://github.com/USEPA/WNTR Consultado el 2026-11-26.
- WhiteWater West Industries. (2022). *Water Slide Guide 301* [catálogo de fabricante]. https://www.whitewaterwest.com/wp-content/uploads/2022/06/301-Water-Slide-Guide.pdf Consultado el 2026-11-26.
- Xunta de Galicia. (2019). *Ficha del Decreto 119/2019 en el Portal de Transparencia* [ficha administrativa]. https://transparencia.xunta.gal/tema/informacion-de-relevancia-xuridica/normativa-en-tramitacion/aprobada-e-publicada-no-dog/-/nt/0300/decreto-1192019-19-setembro-polo-que-regulan-criterios-hixienico-sanitarios-das Consultado el 2026-11-26.
- Xunta de Galicia. Consellería de Sanidade. (2019). *Decreto 119/2019, de 19 de septiembre, por el que se regulan los criterios higiénico-sanitarios de las piscinas de Galicia* [legislación autonómica (publicación original)]. https://www.xunta.gal/dog/Publicados/2019/20191008/AnuncioC3K1-300919-0001_es.html Consultado el 2026-11-26.
- Xylem / Lowara. (2015). *e-NSC Baureihe 50 Hz - Technischer Katalog (cod. 191002953 Rev. C, 03/2015)* [catálogo técnico de fabricante]. https://www.xylem.com/siteassets/location-specific-content-for-country-sites/germany/aaa-technical-documents/191002953_c_03-2015_e-nsc-32-300_50hz--de-2015-03-25.pdf Consultado el 2026-11-26.
