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

![Fig. 1. OV-1](figuras/fig1_ov1.png)

*Fig. 1. Concepto de operación: a la izquierda, la planta (simulada); en el centro, el bróker MQTT; a la derecha, el gemelo y sus usuarios. Las flechas continuas indican el flujo automático de datos y las discontinuas, el lazo de retorno confirmado por el operador. Fuente: elaboración propia; identificadores de `config/catalogo_tags.yaml`.*

## 1.6 Tabla de capacidades

Una **capacidad** es algo que el sistema sabe hacer y que responde a una necesidad. Cada una se concreta después en requisitos verificables (documento 2):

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
