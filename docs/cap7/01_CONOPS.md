# 1. Propósito y concepto de operación (CONOPS)

> Documento 1 de la documentación técnica (capítulo 7 de la *Guía para la construcción de un gemelo digital*). No disponemos del texto de la guía: seguimos los entregables que enumera la rúbrica y señalamos dónde una plantilla oficial podría diferir.

## 1.1 Problema que resolvemos

El activo es la **zona de tres toboganes de un parque acuático ficticio en Galicia**: dos bombas centrífugas (P1 principal; P2 de reserva, más pequeña), tres ramales enterrados con válvulas de seccionamiento y de equilibrado, tres toboganes que solo son seguros dentro de la ventana de caudal de su fabricante, y el vaso de recepción.

La pregunta de explotación es: **¿qué hacemos, en minutos y sin improvisar, cuando P1 falla, aparece una fuga o un sensor miente, y cómo lo sabemos antes de que un tobogán funcione fuera de su ventana?**

Hoy la respuesta habitual es la experiencia del operador. Arrancar la reserva y dejarlo todo abierto parece razonable, pero según el modelo deja los tres toboganes por debajo de su caudal mínimo: 38,9 % de disponibilidad frente a 77,8 % con la configuración correcta (escenario S03). Ningún sensor dice eso directamente. Lo dice el modelo físico.

## 1.2 Objetivos (priorizados)

| Prioridad | Objetivo | Indicador | Valor alcanzado (fuente) |
|---|---|---|---|
| O1 (seguridad) | Que ningún tobogán opere fuera de su ventana sin que alguien lo sepa | Tiempo hasta la alerta | < 5 s tras un disparo de P1 (E2E-02) |
| O2 (servicio) | Recuperar el máximo de toboganes seguros tras una avería | Disponibilidad del día de la avería | 77,8 % frente a 38,9 % de la política ingenua (S03) |
| O3 (mantenimiento) | Detectar degradaciones y fugas antes del fallo funcional | Antelación; F1 | Desgaste de P1 detectado el día 2 (fallo funcional el día 38, S01); F1 = 0,975 (M1) |
| O4 (calidad del dato) | No decidir con datos malos | Datos BAD/UNCERTAIN marcados y excluidos | 100 % de los casos probados (REQ-03, REQ-10, REQ-17) |
| O5 (energía y coste) | Entre las opciones seguras, la de menor potencia | kW de la opción elegida | 14,1 kW (S03) |

El orden es lexicográfico: nunca cambiamos seguridad por energía (D-08 en `docs/DECISIONES.md`).

## 1.3 Actores y servicios

| Actor (usuario identificado) | Necesidad | Servicio que la cubre | Valor concreto para ese usuario |
|---|---|---|---|
| **Operador de sala de bombas** (turno) | Saber en qué estado está la zona y qué hacer ante una avería | SRV-1 Supervisión en vivo; SRV-3 Recomendación con lazo de retorno | Recibe la configuración segura con P2 calculada con EPANET en < 1 s, en lugar de probar a ciegas. La aplica con un clic y una confirmación. |
| **Jefe de mantenimiento** | Detectar desgaste, fugas e instrumentos averiados; planificar | SRV-2 Diagnóstico; histórico; maqueta | Sabe *qué* falla y *dónde* (ruta en la maqueta). Recibe estimaciones que ningún sensor da (caudal de fuga, altura relativa de P1). |
| **Responsable de calidad del agua** | Cumplir los controles del RD 742/2013 en el vaso | SRV-4 Alertas de calidad | Alerta con el umbral y el artículo exactos. La decisión de cierre sigue siendo suya. |
| **Dirección técnica** | Decidir inversiones (segunda bomba, variador, diámetros) | SRV-5 Laboratorio de escenarios y economía | Compara alternativas cuantificadas (p. ej., segunda bomba igual a P1: 77,8 % → 97,2 %; el variador no se amortiza en 10 años). |
| **Administrador del gemelo** | Mantener el gemelo vivo y fiable | Despliegue, copias, recalibración | Procedimientos y matriz de verificación (documentos 7 y 8). |

## 1.4 Escenarios operativos

1. **Operación normal.** El activo publica 27 señales cada 2 s. El gemelo compara cada medida con lo que EPANET espera para la configuración real (bombas y válvulas leídas de sus estados) y no genera alarmas.
2. **Disparo de P1.** El activo publica la alarma `XA-P1`. El gemelo avisa al operador y evalúa 14 opciones con EPANET. Propone «P2 con A+B y válvulas reequilibradas». El operador la aplica, el activo comprueba sus enclavamientos y la ejecuta, y el gemelo verifica que A y B quedan dentro de su ventana.
3. **Fuga en el ramal A.** Los residuos se separan del modelo con la firma de una fuga. El gemelo la diagnostica, estima su caudal (~23 L/s), la localiza en la maqueta (`RAMAL-A`) y propone aislar el ramal.
4. **Instrumento averiado.** Una lectura congelada o fuera de rango pasa a calidad UNCERTAIN o BAD. Se excluye del diagnóstico y se avisa a mantenimiento. Si es un sensor esencial, el gemelo no recomienda operar.
5. **Pérdida de comunicaciones.** El bróker publica el testamento del activo y el gemelo marca todo como BAD («activo desconectado») y suspende las recomendaciones. Al volver la conexión, el activo reenvía lo que guardó.
6. **Cloro bajo en el vaso.** Se envía una alerta al responsable de calidad con el umbral del RD 742/2013, anexo I.

## 1.5 OV-1

![Fig. 1. OV-1](figuras/fig1_ov1.png)

*Fig. 1. Concepto de operación (vista operativa de alto nivel). Fuente: elaboración propia; identificadores de `config/catalogo_tags.yaml`.*

## 1.6 Tabla de capacidades

| ID | Capacidad | Servicio | Usuario | Prioridad | Requisitos |
|---|---|---|---|---|---|
| CAP-01 | Supervisión en vivo de la zona de toboganes | SRV-1 | Operador | Imprescindible | REQ-01..06, 28 |
| CAP-02 | Detección y diagnóstico ligados a modos de fallo (AMFE) | SRV-2 | Jefe de mantenimiento | Imprescindible | REQ-08..12 |
| CAP-03 | Recomendación operativa y lazo de retorno supervisado | SRV-3 | Operador | Imprescindible | REQ-13..17 |
| CAP-04 | Vigilancia de la calidad del agua del vaso | SRV-4 | Responsable de calidad | Imprescindible | REQ-18 |
| CAP-05 | Análisis «qué pasaría si» y apoyo a la inversión | SRV-5 | Dirección técnica | Deseable | REQ-07, 19..21 |
| CAP-06 | Gestión, seguridad y trazabilidad del dato | transversal | Administrador | Imprescindible | REQ-22..27 |
| CAP-07 | Despliegue, operación y sostenimiento | transversal | Administrador | Imprescindible | REQ-29..32 |

La trazabilidad completa (capacidad → requisito → componente → prueba) está en `02b_FICHAS_REQ_Y_TRAZABILIDAD.md`.

## 1.7 Decisión explícita sobre el lazo de retorno: gemelo con supervisión humana

Distinguimos entre **sombra digital** (datos automáticos solo del activo al modelo) y **gemelo digital** (flujo automático en ambos sentidos), según Kritzinger et al. (2018).

**Decisión:** el flujo activo → gemelo es automático. El flujo gemelo → activo usa el mismo canal automático (MQTT), pero **solo se dispara cuando una persona con rol OPERADOR confirma la recomendación**, y el activo aplica sus propios enclavamientos. Por ejemplo, no arranca una bomba disparada ni la rearma sin confirmación en campo.

**Por qué no lo hacemos autónomo:** son atracciones con personas dentro. Ninguna recomendación del prototipo sustituye la verificación in situ ni la decisión de personal competente. Un lazo autónomo exigiría una validación con datos reales y un análisis de seguridad funcional que no tenemos.

En términos estrictos, nuestro sistema es un **gemelo con lazo cerrado supervisado sobre un activo simulado**. Frente a una instalación real sería, hoy, un modelo digital: no existe conexión con ninguna planta.

## 1.8 Nivel de madurez

La asignatura usa una escalera descriptivo → predictivo → prescriptivo → autónomo, y la rúbrica pide situar el proyecto en una escala de 0 a 5. Como no tenemos la definición oficial de esa escala, usamos esta escala de trabajo y pedimos que se contraste con la de la guía:

| Nivel | Definición que usamos | ¿Lo alcanzamos? | Evidencia |
|---|---|---|---|
| 0 | Modelo sin datos del activo | — | — |
| 1 | Descriptivo: datos automáticos del activo con calidad y marca temporal, visualizados (sombra) | Sí | REQ-01..04, E2E-01 |
| 2 | Diagnóstico: el modelo explica las medidas y localiza fallos | Sí | REQ-08..12, E2E-03/04 |
| 3 | Predictivo: «qué pasaría si» con el modelo calibrado y validado | Sí | REQ-06, REQ-19/20 |
| 4 | Prescriptivo con lazo de retorno supervisado | **Sí, sobre el activo simulado** | REQ-13..17, E2E-02/03 |
| 5 | Autónomo | No (decisión de diseño, § 1.7) | — |

**Nivel objetivo y alcanzado: 4, sobre un activo simulado.** Esto no equivale a un nivel 4 en una planta real: el modelo no se ha validado con datos de campo (documento 6).

## 1.9 Alcance y exclusiones

- **Dentro:** la hidráulica de la zona de toboganes (EPANET 2.2), la instrumentación de 27 señales, la calidad del agua del vaso como señal y alerta, la decisión operativa ante averías y la inversión en bombas.
- **Fuera (y por qué):**
  - El resto del parque, que en el 3D es entorno contextual no simulado, para mantener la zona acotada.
  - La dinámica transitoria (golpe de ariete) y el flujo en lámina del tobogán: EPANET no los modela.
  - El tratamiento químico del agua: solo vigilamos las lecturas.
  - La seguridad de las personas en la atracción.
  - El control automático, por la decisión del § 1.7.
- **Limitaciones principales:**
  - El activo es un simulador y sus datos son sintéticos.
  - Los toboganes son «tipo», no productos instalados.
  - Las normas UNE/EN no se han leído; solo sus fichas.
  - La calibración se hace contra el simulador.

## 1.10 Contraste con alguien ajeno al proyecto

**PENDIENTE (acción de las personas).** La rúbrica valora que el CONOPS se haya contrastado con alguien ajeno al proyecto, por ejemplo un profesional de mantenimiento o un compañero de otro equipo. No lo hemos hecho y no lo inventamos. Plantilla para registrarlo: persona y rol, fecha, preguntas planteadas (¿son estos los usuarios?, ¿falta algún escenario?, ¿confiaría en la recomendación?), observaciones y cambios aplicados.

## Referencias del documento

Kritzinger, W., Karner, M., Traar, G., Henjes, J., & Sihn, W. (2018). Digital Twin in manufacturing: A categorical literature review and classification. *IFAC-PapersOnLine, 51*(11), 1016–1022.

Real Decreto 742/2013, de 27 de septiembre, por el que se establecen los criterios técnico-sanitarios de las piscinas. *BOE*, 244, 11 de octubre de 2013 (texto consolidado consultado el 26/11/2026).
