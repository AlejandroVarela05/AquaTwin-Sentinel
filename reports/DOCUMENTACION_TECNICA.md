# Documentación técnica de AquaTwin Sentinel (capítulo 7)

**Gemelo digital de la zona de tres toboganes de un parque acuático ficticio en Galicia.** Prototipo académico de la asignatura de Gemelos Digitales (UIE). Equipo: Alejandro Varela García, Nicolás Bentosinos Bouchot. Versión 1.1.

> No es un proyecto visado ni una autorización. El activo es un **simulador** y todos sus datos son sintéticos. Los únicos datos reales usados para validar son los del catálogo del fabricante de las bombas.

## Estructura

*Tabla 1. Estructura. Fuente: elaboración propia a partir del repositorio.*

| Nº | Documento | Fichero |
|---|---|---|
| 1 | Propósito y concepto de operación (CONOPS, OV-1, capacidades, madurez) | `01_CONOPS.md` |
| 2 | Especificación de requisitos (32) y trazabilidad | `02_REQUISITOS.md`, `02b_FICHAS_REQ_Y_TRAZABILIDAD.md` (generado), `requisitos.yaml` (fuente) |
| 3 | Arquitectura y documento de diseño | `03_DOCUMENTO_DISENO.md` |
| 4 | Especificación de interfaces y calidad del dato | `04_ESPECIFICACION_INTERFACES.md`, `04b_CATALOGO_TAGS.md` (generado) |
| 5 | Maqueta digital | `05_MAQUETA_DIGITAL.md` + `maqueta/` |
| 6 | Modelos: fichas, calibración y validación | `06_FICHAS_MODELOS.md` |
| 7 | Código, infraestructura y despliegue | `07_DESPLIEGUE_Y_OPERACION.md` |
| 8 | Verificación, validación y sostenimiento | `08_VERIFICACION_Y_SOSTENIMIENTO.md`, `08b_MATRIZ_VERIFICACION.md` (generado) |
| 9 | Glosario | `09_GLOSARIO.md` |

Versión en PDF (todo en un documento, con figuras y tablas numeradas): `reports/DOCUMENTACION_TECNICA.pdf`. El análisis del caso (escenarios S00-S09, economía, normativa) está en `reports/MEMORIA_FINAL.pdf`.

**Sobre la plantilla:** no hemos tenido acceso a la *Guía para la construcción de un gemelo digital* (capítulo 7 y anexos 10.1, 10.2 y 10.4). Ordenamos los documentos según los criterios de la rúbrica. Si la guía fija otra estructura o fichas con otros campos, hay que adaptarlo (ver `docs/PENDIENTES.md`).

## Correspondencia con la rúbrica

*Tabla 2. Correspondencia con la rúbrica. Fuente: elaboración propia a partir del repositorio.*

| Criterio | Evidencia principal |
|---|---|
| Condición 1: flujo de datos real y automático con calidad y marca temporal | Activo simulado → MQTT → conector (doc. 4); E2E-01 |
| Condición 2: al menos un modelo validado contra datos reales con métrica declarada | M-BOMBA frente al catálogo del fabricante: RMSE 0,12 m, error máx. 0,93 % (doc. 6 § 6.1) |
| Condición 3: un servicio entrega valor a un usuario identificado | SRV-3 al operador (E2E-02); SRV-4 al responsable de calidad (E2E-07) |
| Condición 4: despliegue reproducible en otra máquina | Scripts + Compose (doc. 7). **Otra máquina física: pendiente** |
| Condición 5: decisiones documentadas y trazadas | `docs/DECISIONES.md` + trazabilidad generada (doc. 2) |
| A1-A9 | Documentos 1-9 |
| B1-B5 | `presentation/` (diapositivas, guion de 6 min 35 s, guion de la demo en vivo) |


# 1. Propósito y concepto de operación (CONOPS)

> Documento 1 de la documentación técnica (capítulo 7 de la *Guía para la construcción de un gemelo digital*). No disponemos del texto de la guía: seguimos los entregables que enumera la rúbrica y señalamos dónde una plantilla oficial podría diferir.

## 1.1 Problema que resolvemos

El activo es la **zona de tres toboganes de un parque acuático ficticio en Galicia**: dos bombas centrífugas (P1 principal; P2 de reserva, más pequeña), tres ramales enterrados con válvulas de seccionamiento y de equilibrado, tres toboganes que solo son seguros dentro de la ventana de caudal de su fabricante, y el vaso de recepción.

La pregunta de explotación es: **¿qué hacemos, en minutos y sin improvisar, cuando P1 falla, aparece una fuga o un sensor miente, y cómo lo sabemos antes de que un tobogán funcione fuera de su ventana?**

Hoy la respuesta habitual es la experiencia del operador. Arrancar la reserva y dejarlo todo abierto parece razonable, pero según el modelo deja los tres toboganes por debajo de su caudal mínimo: 38,9 % de disponibilidad frente a 77,8 % con la configuración correcta (escenario S03). Ningún sensor dice eso directamente. Lo dice el modelo físico.

## 1.2 Objetivos (priorizados)

*Tabla 3. 1.2 Objetivos (priorizados). Fuente: elaboración propia a partir del repositorio.*

| Prioridad | Objetivo | Indicador | Valor alcanzado (fuente) |
|---|---|---|---|
| O1 (seguridad) | Que ningún tobogán opere fuera de su ventana sin que alguien lo sepa | Tiempo hasta la alerta | < 5 s tras un disparo de P1 (E2E-02) |
| O2 (servicio) | Recuperar el máximo de toboganes seguros tras una avería | Disponibilidad del día de la avería | 77,8 % frente a 38,9 % de la política ingenua (S03) |
| O3 (mantenimiento) | Detectar degradaciones y fugas antes del fallo funcional | Antelación; F1 | Desgaste de P1 detectado el día 2 (fallo funcional el día 38, S01); F1 = 0,975 (M1) |
| O4 (calidad del dato) | No decidir con datos malos | Datos BAD/UNCERTAIN marcados y excluidos | 100 % de los casos probados (REQ-03, REQ-10, REQ-17) |
| O5 (energía y coste) | Entre las opciones seguras, la de menor potencia | kW de la opción elegida | 14,1 kW (S03) |

El orden es lexicográfico: nunca cambiamos seguridad por energía (D-08 en `docs/DECISIONES.md`).

## 1.3 Actores y servicios

*Tabla 4. 1.3 Actores y servicios. Fuente: elaboración propia a partir del repositorio.*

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

![Fig. 1. OV-1](file:///Users/nbentosinos/Documents/Proyecto_final_gemelos/AquaTwin-Sentinel/docs/cap7/figuras/fig1_ov1.png)

*Fig. 1. Concepto de operación (vista operativa de alto nivel). Fuente: elaboración propia; identificadores de `config/catalogo_tags.yaml`.*

## 1.6 Tabla de capacidades

*Tabla 5. 1.6 Tabla de capacidades. Fuente: elaboración propia a partir del repositorio.*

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

*Tabla 6. 1.8 Nivel de madurez. Fuente: elaboración propia a partir del repositorio.*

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


# 2. Especificación de requisitos y trazabilidad

**Fuente única:** `docs/cap7/requisitos.yaml` (32 requisitos). `scripts/generar_matrices.py` genera a partir de ella las fichas REQ, la matriz de trazabilidad en ambos sentidos (`02b_FICHAS_REQ_Y_TRAZABILIDAD.md`) y la matriz de verificación con resultados (`08b_MATRIZ_VERIFICACION.md`). La prueba `tests/test_trazabilidad.py` impide que un requisito apunte a una prueba que no existe y que quede una capacidad o un componente sin requisitos.

## 2.1 Reglas de redacción

- Cada requisito tiene identificador `REQ-nn`, prioridad (**I** imprescindible / **D** deseable), un criterio de aceptación **medible** y un método de verificación: prueba automática (P), prueba de extremo a extremo con el sistema desplegado (E), análisis (A) o inspección (N).
- Cada requisito deriva de una capacidad del CONOPS (CAP-01..07) y se asigna a uno o varios componentes del documento de diseño (ACT, BRK, CON, LAG, CAL, HID, BOM, DIA, DEC, API, UI, MAQ, ESC, BOT, DEP).
- Prohibimos los deseos no verificables («rápido», «robusto»): cada adjetivo lleva su número.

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

Total: 32 requisitos (27 imprescindibles, 5 deseables). Las fichas completas, con enunciado, usuario beneficiario, componente, criterio y pruebas, están en `02b_FICHAS_REQ_Y_TRAZABILIDAD.md`. **Plantilla:** la ficha sigue una estructura propia, porque el anexo 10.1 de la guía no estaba disponible; si su plantilla tiene otros campos, basta con añadirlos a `requisitos.yaml` y regenerar.

## 2.3 Requisitos con riesgo de no cumplirse

- **REQ-32** (despliegue en otra máquina): el profesor nos indicó (02/12/2026) que basta con que funcione en nuestro equipo. Además lo hemos probado en una instalación limpia y en contenedores Linux.
- **REQ-06** se cumple frente al **activo simulado**, no frente a una instalación real (documento 6, ficha M-HID).


# Fichas de requisitos y trazabilidad (generado)

Generado por `scripts/generar_matrices.py` desde `docs/cap7/requisitos.yaml` el 02/12/2026 17:10 UTC. Plantilla de ficha propia (la del anexo 10.1 de la guía no estaba disponible: adaptar si difiere).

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
| CAP-07 | REQ-32 | Deseable | DEP | docs/evidencias/criterio_profesor_despliegue.txt<br>docs/evidencias/despliegue_limpio.txt<br>docs/evidencias/docker_linux.txt |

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
| Criterio de aceptación (medible) | Criterio del profesor (02/12/2026): basta con que funcione en el equipo de los estudiantes. Además: instalación limpia y contenedores Linux |
| Método de verificación | Inspección |
| Prueba(s) | docs/evidencias/criterio_profesor_despliegue.txt, docs/evidencias/despliegue_limpio.txt, docs/evidencias/docker_linux.txt |


# 3. Arquitectura y documento de diseño

## 3.1 Objeto

Este documento describe **cómo está construido** AquaTwin Sentinel: capas, componentes, despliegue en nodos, interfaces internas y externas, flujos de ejecución, pila tecnológica y alternativas descartadas. Todo lo descrito existe en el repositorio. La tabla del § 3.11 enlaza cada componente con su código y sus pruebas, para que el diseño se pueda comprobar contra lo implementado.

## 3.2 Principios de diseño aplicados

*Tabla 43. 3.2 Principios de diseño aplicados. Fuente: elaboración propia a partir del repositorio.*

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

![Fig. 2](file:///Users/nbentosinos/Documents/Proyecto_final_gemelos/AquaTwin-Sentinel/docs/cap7/figuras/fig2_arquitectura.png)

*Fig. 2. Arquitectura por capas. Fuente: elaboración propia.*

*Tabla 44. 3.3 Arquitectura por capas. Fuente: elaboración propia a partir del repositorio.*

| Capa | Responsabilidad | Componentes |
|---|---|---|
| Activo | Producir señales y ejecutar órdenes con sus enclavamientos | ACT |
| Integración | Transportar mensajes y peticiones de forma autenticada | BRK, CON, API |
| Datos | Conservar lo recibido (bruto e histórico) y lo decidido (auditoría) | LAG |
| Modelos | Explicar y predecir el comportamiento | HID, BOM, DIA (M1), CAL |
| Servicios | Convertir modelo + datos en información, alertas y recomendaciones | DIA (servicio), DEC, ESC, BOT |
| Presentación | Llevar el servicio al usuario | UI, MAQ |

## 3.4 Descomposición hardware / software (despliegue)

*Tabla 45. 3.4 Descomposición hardware / software (despliegue). Fuente: elaboración propia a partir del repositorio.*

| Nodo | Hardware (prototipo) | Hardware (planta real, propuesto) | Procesos | Puertos |
|---|---|---|---|---|
| N1 Activo | Mismo PC (proceso aparte) o contenedor `activo` | PLC de la sala de bombas + pasarela MQTT (fuera del alcance) | `simulador/servicio.py` (uvicorn) | 8766 (panel local, solo en desarrollo) |
| N2 Bróker | Proceso o contenedor `broker` | Servidor en la red OT, en la DMZ industrial | `broker/broker.py` (amqtt) | 1883 (solo desarrollo, 127.0.0.1), 8883 TLS |
| N3 Gemelo | Proceso o contenedor `gemelo` | Servidor en la red IT del parque | `aquatwin.api.main` (uvicorn) + hilos del conector y del ciclo | 8765 HTTP |
| N4 Cliente | Navegador del operador | Puesto de control / tableta | Dashboard (HTML + JS) | — |

Probado en macOS 27 (Apple Silicon) con Python 3.11.5. Requisitos mínimos observados: 1 núcleo y < 400 MB de RAM para los tres procesos. Una evaluación de 14 opciones del motor de decisión tarda < 1 s.

## 3.5 Componentes

*Tabla 46. 3.5 Componentes. Fuente: elaboración propia a partir del repositorio.*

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

*Tabla 47. 3.6 Interfaces internas. Fuente: elaboración propia a partir del repositorio.*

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

*Tabla 48. 3.7 Interfaces externas. Fuente: elaboración propia a partir del repositorio.*

| ID | Sistema externo | Protocolo | Especificación |
|---|---|---|---|
| IF-E1 | Activo (planta o simulador) | MQTT 3.1.1, QoS 1, TLS opcional/obligatorio | Documento 4 (tópicos, V/Q/K, comandos, seguridad, desconexión) |
| IF-E2 | Usuarios | HTTP (navegador) y API REST con token | Documento 4 § 4.7 y `/docs` (OpenAPI generado por FastAPI) |
| IF-E3 | Servicio LLM (opcional, desactivado por defecto) | HTTPS (SDK de Anthropic) | `aquabot.py`. AquaBot funciona entero sin conexión |

## 3.8 Flujos de ejecución

**F1 · Dato del activo al usuario (cada 2 s).** Ver Fig. 3.

![Fig. 3](file:///Users/nbentosinos/Documents/Proyecto_final_gemelos/AquaTwin-Sentinel/docs/cap7/figuras/fig3_flujo_datos.png)

*Fig. 3. Flujo de datos. Fuente: elaboración propia.*

**F2 · Lazo de retorno ante una avería.** Ver Fig. 4.

![Fig. 4](file:///Users/nbentosinos/Documents/Proyecto_final_gemelos/AquaTwin-Sentinel/docs/cap7/figuras/fig4_lazo_retorno.png)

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

*Tabla 49. 3.9 Pila tecnológica y justificación. Fuente: elaboración propia a partir del repositorio.*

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

*Tabla 50. 3.10 Alternativas descartadas. Fuente: elaboración propia a partir del repositorio.*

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

*Tabla 51. 3.11 Correspondencia diseño ↔ implementación. Fuente: elaboración propia a partir del repositorio.*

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

## 3.12 Modelo de datos

*Tabla 52. 3.12 Modelo de datos. Fuente: elaboración propia a partir del repositorio.*

| Almacén | Formato | Esquema | Retención propuesta | Quién escribe / lee |
|---|---|---|---|---|
| Lago en bruto | JSON Lines, un fichero por día UTC (`data/lake/raw/AAAA-MM-DD.jsonl`) | `{t_recv, topic, payload (texto tal cual), estado: aceptado/rechazado, motivo?}` | 2 años (medido: 279 B por mensaje → ≈ 0,33 GB/día sin comprimir; ≈ 20 veces menos con gzip) | Conector / reprocesado, auditoría |
| Histórico procesado | SQLite en modo WAL (`historico.sqlite`), índice (tag, t) | `lecturas(tag, t, v, q_origen, q, motivo, t_recv, seq, retrasado)` | 1 año en línea; después se agrega a medias de 1 min | Gemelo / API `/api/vivo/historico` |
| Auditoría | JSON Lines (`auditoria.jsonl`) | `{t, tipo: recomendacion/comando/respuesta_activo, usuario, id, …}` | Toda la vida del sistema | Gemelo / API `/api/vivo/auditoria` |
| Calibración vigente | YAML versionado (`model/calibracion_activo.yaml`) | `parametros{rugosidad_mm, factor_altura_P1, p_tobera_m}, sigma_modelo{tag}, validacion_resumen` | Una versión por campaña (Git) | Campaña / gemelo |
| Catálogo de tags | YAML versionado | `{id, clase, tipo, descripcion, unidad, rango, sigma_rel, sigma_abs, elemento, equipo, variable_modelo}` | — | Todos |
| Parámetros del modelo | YAML con procedencia | `{valor, unidad, clase A/B/C, data_id, fuente_id, nota}` | — | Generador del .inp |
| Estado en memoria | Diccionarios Python (foto) | `actual[tag] = {v, t, q_origen, q, motivo, t_recv, unidad}` + residuos, diagnóstico, alertas, recomendación | Volátil (se reconstruye en ≤ 2 s con los retenidos) | Ciclo / API |

**Claves y unicidad.** Una lectura se identifica por (tag, t de origen). Los duplicados QoS 1 se toleran en el histórico (mismo valor), y el estado actual solo avanza si `t` es posterior.

## 3.13 Máquinas de estados

**Recomendación (SRV-3):**

```
           evento (disparo/fuga)                       operador (token OPERADOR)          respuesta del activo
[ninguna] ─────────────────────► [propuesta] ─────────────────────────────► [enviada] ──► EJECUTADO ──► [aplicada]
                                     │ activo offline / datos BAD                     └──► RECHAZADO ──► [rechazada_por_el_activo]
                                     └──────────────► [suspendida]
                 la configuración actual ya es la recomendada ──► [vigente] (no se vuelve a proponer)
                 el evento desaparece ──► se retira (salvo «aplicada», que queda como registro)
```

**Calidad de una señal:** `GOOD → UNCERTAIN` (marca temporal en el futuro, posible congelado) `→ BAD` (sin señal, fuera de rango, obsoleta, activo desconectado). Vuelve a GOOD en cuanto llega un dato válido y reciente. La calidad de origen nunca se mejora.

**Activo (visto desde el gemelo):** `desconocido → online` (mensaje retenido de nacimiento) `→ offline` (testamento MQTT o parada ordenada) `→ online`.

**Alerta:** `activa → resuelta` (cuando su condición desaparece), con una entrada en el historial en cada transición.

## 3.14 Algoritmo del ciclo del gemelo (cada 2 s)

1. **Foto de calidad vigente:** a cada señal se le aplica la obsolescencia (sin dato en 6 s → BAD) y, si el activo está offline, BAD.
2. **Configuración operativa** a partir de los estados (YS, ZS-VA, ZS-VS, ZT-VE). Si falta alguno o es BAD → «configuración desconocida»: no hay diagnóstico.
3. **Valor esperado:** `Hidraulica.estado(configuración, física calibrada)` (EPANET; caché por configuración).
4. **Residuo** por señal GOOD: r = (y − ŷ) / √(σ²_instrumento + σ²_modelo). **EWMA** z ← λ·r + (1 − λ)·z, con λ = 0,2.
5. **Detección:** max|z| > h = 2 durante 4 ciclos seguidos (8 s).
   - Con ruido blanco, la desviación típica de z es √(λ/(2 − λ)) = 0,33. El umbral equivale a ≈ 6 desviaciones: falsa alarma despreciable.
   - Un sesgo de 1 σ se detecta en ~3-4 ciclos.
6. **Diagnóstico** (prioridad):
   1. alarmas del propio activo (disparo);
   2. calidad del dato (señal no fiable);
   3. si hay detección: firma con similitud coseno ≥ 0,7 frente a las firmas simuladas para la configuración actual, regla de «un solo sensor» (residuo > 3 veces el del siguiente) o «indeterminado».
7. **Estimaciones** solo si el diagnóstico lo pide: área y caudal de fuga (búsqueda 1D con EPANET); altura relativa de P1.
8. **Servicios:**
   - alertas por destinatario;
   - recomendación en un hilo aparte (no bloquea el ciclo) cuando cambia la clave (evento + configuración).

Presupuesto de tiempo medido en el equipo de desarrollo (Apple M1):

*Tabla 53. 3.14 Algoritmo del ciclo del gemelo (cada 2 s). Fuente: elaboración propia a partir del repositorio.*

| Paso | Tiempo |
|---|---|
| Ingesta de 27 mensajes | 0,5 ms (mediana) |
| Ciclo con la configuración en caché | 1,2 ms (mediana); 10,4 ms (máximo) |
| Cálculo EPANET sin caché | 9,1 ms |
| Recomendación (14 opciones) | 0,81 s |

Holgura frente al periodo de 2 s: más de 2 órdenes de magnitud.

**Parámetros elegidos y por qué:**

- λ = 0,2 con 4 ciclos: equilibrio entre retardo (~8-10 s) y robustez frente a picos aislados.
- σ_modelo = RMSE de validación de M-HID: el modelo calibrado se «cree» tanto como se ha validado.
- 15 muestras para «congelado» (30 s): con ruido de instrumento real, 15 lecturas idénticas son prácticamente imposibles, salvo en el mínimo de escala, que se excluye.

Se revisan cada semestre (documento 8).

## 3.15 Tolerancia a fallos y gestión de errores

*Tabla 54. 3.15 Tolerancia a fallos y gestión de errores. Fuente: elaboración propia a partir del repositorio.*

| Fallo | Detección | Respuesta del sistema | Prueba |
|---|---|---|---|
| Mensaje mal formado o tag desconocido | Validación V/Q/K | Se guarda como «rechazado» en el lago y no se procesa; el conector sigue | `test_vqk_*`, `test_lago_*` |
| Excepción al procesar un mensaje | `try` en el conector | Se registra y se descarta ese mensaje | Diseño |
| Excepción en el ciclo o en la recomendación | `try` en el bucle o en el hilo | Se registra; el ciclo siguiente continúa | Diseño |
| Caída del activo | LWT / obsolescencia | Todo BAD, recomendaciones suspendidas, alerta CRÍTICA | E2E-05 |
| Caída del bróker | Desconexión de paho | Reconexión con espera creciente (1-30 s); sesión persistente | Diseño (paho) |
| Caída del gemelo | Ausencia del proceso | Al reiniciar: estados retenidos en ≤ 2 s; el histórico persiste en disco | E2E (reinicios) |
| Comando sin respuesta | Estado «enviado» sin ACK | Se muestra; nada se reintenta automáticamente (decisión de seguridad) | Diseño |
| Comando inseguro | Enclavamientos del activo | RECHAZADO con motivo | `test_enclavamientos_del_activo` |
| Calibración que no cumple criterios | Campaña | No se despliega; se mantiene la anterior | Procedimiento (doc. 8) |
| Reloj desincronizado | Desfase > 2 s | UNCERTAIN | `test_calidad_*` |

## 3.16 Diseño de seguridad (modelo de amenazas simplificado)

*Tabla 55. 3.16 Diseño de seguridad (modelo de amenazas simplificado). Fuente: elaboración propia a partir del repositorio.*

| Activo a proteger | Amenaza | Mitigación implementada | Pendiente (producción) |
|---|---|---|---|
| Canal de comandos | Un tercero publica un comando | Solo la cuenta `gemelo` puede publicar en `comandos/solicitud` (ACL); la API exige el rol OPERADOR; enclavamientos en el activo | Segmentación de red OT/IT; firma de comandos |
| Datos de proceso | Escucha o alteración en tránsito | TLS en 8883 (obligatorio en producción) | Certificados de la PKI corporativa; mTLS |
| Credenciales | Robo o filtración | Hash Argon2 en el bróker; secretos fuera de Git; permisos 600; tokens por rol | Gestor de secretos; rotación semestral |
| Confidencialidad entre cuentas | Una cuenta lee lo que no debe | ACL de suscripción, entrega y retenidos (fuga de amqtt corregida) | Repetir `prueba_broker_acl.py` en cada cambio |
| Disponibilidad | Saturación del bróker | Mínimo privilegio; volumen bajo (13,5 msg/s) | Límites de tasa; Mosquitto/EMQX |
| Trazabilidad | Negación de una acción | Auditoría con usuario, hora y respuesta del activo | Registro inmutable centralizado |

Referencia de buenas prácticas: familia IEC 62443 (vista en la asignatura). **No** afirmamos conformidad con ella.

## 3.17 Configuración y entornos

*Tabla 56. 3.17 Configuración y entornos. Fuente: elaboración propia a partir del repositorio.*

| Variable | Valor por defecto | Efecto |
|---|---|---|
| `AQUATWIN_ENTORNO` | `desarrollo` | `produccion`: TLS obligatorio y lectura de la API con token |
| `AQUATWIN_VIVO` | `0` | `1`: arranca el conector y el ciclo del gemelo con la API |
| `MQTT_HOST`, `MQTT_PORT`, `MQTT_TLS`, `MQTT_CA` | `127.0.0.1`, 1883/8883, 0/1 | Conexión al bróker |
| `MQTT_BIND`, `MQTT_PORT_TLS` | `127.0.0.1`, 8883 | Escucha del bróker |
| `PORT`, `PORT_ACTIVO` | 8765, 8766 | Puertos HTTP |
| `AQUATWIN_SECRETOS`, `AQUATWIN_LAGO` | `config/secretos`, `data/lake` | Rutas de secretos y datos |
| `AQUABOT_LLM` | `0` | `1`: reformulación opcional con un LLM (cifras verificadas) |

## 3.18 Despliegue físico propuesto para una planta real y relación con los estándares

*Tabla 57. 3.18 Despliegue físico propuesto para una planta real y relación con los estándares. Fuente: elaboración propia a partir del repositorio.*

| Nivel Purdue / ISA-95 | Elemento en una planta real | En el prototipo |
|---|---|---|
| 0 Proceso | Bombas, válvulas, toboganes, vaso | Física en EPANET con la verdad oculta |
| 1 Instrumentación y control | Transmisores 4-20 mA, contactores, relés de protección | Instrumentos simulados (ruido, fallos) |
| 2 Supervisión | PLC de la sala de bombas + pasarela OPC UA → MQTT | `simulador/servicio.py` (publica y ejecuta con enclavamientos) |
| 3 Operaciones | Bróker en la DMZ industrial + gemelo | `broker/` + gemelo (`api`, `live`) |
| 4 Empresa | Dirección, mantenimiento (GMAO), informes | Dashboard, informes, economía |

**Relación con ISO 23247-1** (marco de gemelo digital para fabricación, citado en la guía docente), por analogía de entidades:

- elementos observables → la zona de toboganes;
- entidad de comunicación con dispositivos (recogida de datos y control de dispositivos) → activo, bróker y conector;
- entidad núcleo del gemelo (sincronización, modelado, analítica) → lago, M-HID, M-DIAG, M-DEC;
- entidad de usuario → dashboard, AquaBot y API con roles.

**RAMI 4.0 / AAS:** la maqueta (`estructura.yaml`) contiene la información típica de los submodelos de una *Asset Administration Shell*: placa de características (fabricante, modelo, nº de serie), datos técnicos (curva, rango) y datos operativos (tags). Exportarla al formato AAS sería el paso natural para interoperar en un espacio de datos industrial (evolución propuesta, **no implementada**).

## 3.19 Riesgos técnicos y mitigación

*Tabla 58. 3.19 Riesgos técnicos y mitigación. Fuente: elaboración propia a partir del repositorio.*

| Riesgo | Mitigación |
|---|---|
| Modelo calibrado solo contra el simulador | Validación con configuraciones independientes. Campaña de calibración reutilizable con datos de campo (documento 6) |
| Bróker en Python con poca madurez | Mosquitto en producción; la prueba de ACL se repite en cada despliegue |
| Reloj desincronizado entre activo y gemelo | Marca temporal en origen; regla de desfase; NTP en producción (documento 4) |
| Ciclo del gemelo lento con muchas configuraciones | Caché de estados EPANET por configuración (~10 ms por cálculo sin caché) |


# 4. Especificación de interfaces y calidad del dato

Una ficha por sistema externo. La estructura de cada ficha es nuestra: el anexo 10.2 de la guía no estaba disponible y habría que adaptarla si su plantilla difiere. El catálogo completo de tags está en `04b_CATALOGO_TAGS.md`, generado desde `config/catalogo_tags.yaml`.

## 4.1 Ficha IF-E1 · Activo (zona de toboganes) ↔ gemelo

*Tabla 59. 4.1 Ficha IF-E1 · Activo (zona de toboganes) ↔ gemelo. Fuente: elaboración propia a partir del repositorio.*

| Campo | Valor |
|---|---|
| Sistema externo | Autómata o pasarela de la sala de bombas. En el prototipo, el **activo simulado** (`simulador/`) |
| Protocolo | MQTT 3.1.1 sobre TCP. TLS 1.2+ en el puerto 8883 (obligatorio en producción); 1883 sin cifrar solo en desarrollo y en 127.0.0.1 |
| Patrón | Publicación/suscripción a través del bróker. Un único conector en el gemelo (`ConectorMQTT`) |
| QoS | 1 (al menos una vez) en medidas, estados y comandos. Los duplicados se toleran: la clave es (tag, t) |
| Retención | Estados, alarmas y `sistema/estado` retenidos (dan la foto inmediata al conectar); medidas sin retener |
| Frecuencia | Todas las señales cada **2 s** (`periodo_publicacion_s`). Volumen ≈ 13,5 mensajes/s ≈ 1,2 millones de mensajes/día |
| Espacio de nombres | `aquapark/galicia/zona-toboganes/<clase>/<tag>`, con clase ∈ {medidas, estados, alarmas}; además `sistema/estado`, `comandos/solicitud` y `comandos/respuesta` (estilo de espacio unificado de nombres, UNS) |
| Codificación | JSON UTF-8 |
| Reloj | Marca temporal en **origen**, UTC, ISO 8601 con milisegundos. En producción, activo y gemelo sincronizados por NTP con la misma fuente; el gemelo vigila el desfase (§ 4.4) |

### 4.1.1 Mensaje de medida/estado: estructura V/Q/K con marca temporal

```json
{"k": "FT-A", "v": 28.04, "q": "GOOD", "t": "2026-11-30T16:23:22.762Z", "u": "L/s", "seq": 704, "src": "planta-sim-01"}
```

*Tabla 60. 4.1.1 Mensaje de medida/estado: estructura V/Q/K con marca temporal. Fuente: elaboración propia a partir del repositorio.*

| Campo | Significado | Reglas |
|---|---|---|
| `k` (clave) | Identificador del tag del catálogo | Debe existir en el catálogo; si no, el mensaje se rechaza |
| `v` (valor) | Valor numérico en la unidad del catálogo | `null` si el instrumento no da señal |
| `q` (calidad en origen) | `GOOD` · `UNCERTAIN` · `BAD`, como en OPC UA | El gemelo **no la mejora nunca**: solo puede empeorarla |
| `t` | Marca temporal de la medida en origen | ISO 8601 UTC |
| `u`, `seq`, `src` | Unidad, nº de secuencia del emisor, emisor | `seq` permite contar las pérdidas |

*Interpretamos «V/Q/K» como valor / calidad / clave, más la marca temporal. Si la guía define otra cosa con esas letras, hay que ajustar el nombre de los campos en `live/vqk.py`.*

### 4.1.2 Comando (gemelo → activo) y respuesta

```json
{"accion": "aplicar_configuracion", "bombas": ["P2"], "toboganes": ["TBG-A", "TBG-B"], "aislar_ramales": [],
 "tcv_K": {"VE-A": 31.2, "VE-B": 12.7, "VE-C": 89.619}, "id": "9a8cd74e3a", "usuario": "OPERADOR",
 "t": "2026-11-30T16:21:04.201Z", "origen": "gemelo-aquatwin"}
```
```json
{"id": "9a8cd74e3a", "accion": "aplicar_configuracion", "resultado": "EJECUTADO", "motivo": "configuración aplicada",
 "estado": {"bombas": ["P2"], "toboganes": ["TBG-A", "TBG-B"], "aislados": []}, "t": "...", "src": "planta-sim-01"}
```

Acciones admitidas: `aplicar_configuracion` y `rearmar` (este exige `confirmado_en_campo: true`). Cualquier otra acción, cualquier identificador desconocido o cualquier incoherencia (un tobogán abierto con su ramal aislado) da como resultado `RECHAZADO` con su motivo. El activo **no arranca una bomba disparada** (enclavamiento propio). Los valores de `tcv_K` del ejemplo son ilustrativos: los reales los calcula el motor de decisión.

### 4.1.3 Suscripción y acceso a históricos

- **Suscripción del gemelo:** `…/medidas/#`, `…/estados/#`, `…/alarmas/#`, `…/sistema/estado` y `…/comandos/respuesta`. Los estados retenidos dan la foto completa al (re)conectar.
- **Suscripción de los usuarios:** no se conectan al bróker. El panel se suscribe al gemelo por Server-Sent Events (`GET /api/vivo/stream`, una foto por segundo).
- **Históricos:** `GET /api/vivo/historico/{tag}?desde=<ISO>&hasta=<ISO>&limite=<n>` devuelve `[{t, v, q_origen, q, motivo, retrasado}]` desde SQLite. El lago en bruto (`data/lake/raw/AAAA-MM-DD.jsonl`) guarda cada mensaje tal como llegó, para reprocesarlo o auditarlo.

### 4.1.4 Seguridad de la interfaz

*Tabla 61. 4.1.4 Seguridad de la interfaz. Fuente: elaboración propia a partir del repositorio.*

| Medida | Implementación | Evidencia |
|---|---|---|
| Autenticación | Usuario y contraseña por servicio. Hash **Argon2** en `config/secretos/mqtt_passwd`, generado por `configurar_credenciales.py`. Sin acceso anónimo | `prueba_broker_acl.txt` |
| Autorización (mínimo privilegio) | `simulador`: publica medidas, estados, alarmas, sistema y respuestas; solo lee `comandos/solicitud`. `gemelo`: lee todo; solo publica `comandos/solicitud`. ACL también en la **entrega** y en los mensajes retenidos | idem, 7/7 OK |
| Cifrado | TLS en 8883 con CA propia de pruebas (`--tls`). En producción, la PKI de la organización | conexión TLS verificada |
| Secretos | Fuera de Git (`.gitignore`); permisos 600; variables de entorno en los contenedores | `.gitignore` |
| Auditoría | Cada comando, recomendación y respuesta queda en `data/lake/auditoria.jsonl` con usuario y hora | `GET /api/vivo/auditoria` |

**Hallazgo de seguridad corregido.** Con la ACL estándar de amqtt 0.12.2, un cliente cuya suscripción se denegaba (SUBACK 0x80) recibía igualmente los mensajes retenidos. Lo detectó nuestra propia prueba. Lo corregimos con un filtro de entrega y un filtro de retenidos (`AclEstricta`, `BrokerSeguro`).

### 4.1.5 Comportamiento ante desconexión del activo

*Tabla 62. 4.1.5 Comportamiento ante desconexión del activo. Fuente: elaboración propia a partir del repositorio.*

| Situación | Detección | Comportamiento del gemelo | Comportamiento del activo |
|---|---|---|---|
| Caída del activo o de su red | Testamento MQTT (LWT) publicado por el bróker al vencer el keepalive (5 s); o falta de datos durante 3 periodos (6 s) | Todas las señales a **BAD** (`activo_desconectado` / `dato_obsoleto`). Diagnóstico «sin datos fiables». Recomendación **suspendida**. Alerta CRÍTICA al operador. Se muestra el último valor con su edad | Guarda las lecturas en un búfer local (hasta 20 000 mensajes ≈ 25 min) |
| Reconexión | Mensaje `online` retenido y llegada de datos | Vuelve a GOOD. Las lecturas reenviadas van al histórico marcadas `retrasado` y **no sustituyen** al valor actual | Vacía el búfer en orden, con la marca temporal original |
| Caída del bróker o del gemelo | El conector pierde la sesión | Reconexión automática (1-30 s); sesión persistente (QoS 1) | Encola los mensajes (paho) |

Evidencia: E2E-05. Detección en 2,1 s; 7 lecturas reenviadas incorporadas al histórico.

## 4.2 Calidad del dato evaluada por el gemelo

*Tabla 63. 4.2 Calidad del dato evaluada por el gemelo. Fuente: elaboración propia a partir del repositorio.*

| Regla | Condición | Calidad | Motivo |
|---|---|---|---|
| Sin señal | `v = null` o `q` de origen BAD | BAD | `sin_señal` |
| Rango | v fuera del rango del catálogo | BAD | `fuera_de_rango` |
| Marca temporal | t posterior a la recepción en más de 2 s | UNCERTAIN | `marca_temporal_en_el_futuro` |
| Retraso | t anterior a la recepción en más de 3 periodos | se conserva | `reenviado_tras_corte` (al histórico; no pisa el actual) |
| Congelado | 15 lecturas exactamente iguales seguidas (los instrumentos reales tienen ruido) | UNCERTAIN | `posible_congelado` |
| Obsolescencia | Sin actualización en 3 periodos | BAD | `dato_obsoleto` |
| Activo desconectado | LWT u `offline` | BAD | `activo_desconectado` |
| Coherencia con el modelo | Residuo de un único sensor > 3 veces el del siguiente | se excluye del diagnóstico | diagnóstico `sesgo_sensor` |
| Pérdidas | Saltos en `seq` del mismo emisor (sin contar los retenidos) | contador | `mensajes_perdidos_por_secuencia` |

Solo las señales GOOD entran en el residuo del modelo y en el motor de decisión. Si una señal esencial (FT-A/B/C o PT-HDR) no es GOOD, el motor no recomienda operar (REQ-17).

## 4.3 Ficha IF-E2 · Usuarios ↔ gemelo (API HTTP)

*Tabla 64. 4.3 Ficha IF-E2 · Usuarios ↔ gemelo (API HTTP). Fuente: elaboración propia a partir del repositorio.*

| Campo | Valor |
|---|---|
| Protocolo | HTTP/1.1 (detrás de un proxy TLS en producción); OpenAPI en `/docs` |
| Autenticación | `Authorization: Bearer <token>`. Tokens por rol en `config/secretos/credenciales.env` |
| Roles | **LECTOR**: estado, histórico, alertas, auditoría (en desarrollo, la lectura es abierta). **OPERADOR**: `POST /api/vivo/recomendacion/{id}/aplicar`, `POST /api/vivo/comandos`. **ADMIN**: `POST /api/vivo/calibracion/recargar` |
| Errores | 401 sin token o con token inválido; 403 rol insuficiente; 409 recomendación no vigente o activo fuera de línea; 503 gemelo en vivo no arrancado |
| Evidencia | `test_api_vivo_exige_roles`, E2E-06 (401/403) |

Principales recursos: `/api/vivo/estado`, `/api/vivo/stream`, `/api/vivo/historico/{tag}`, `/api/vivo/catalogo`, `/api/vivo/lago`, `/api/vivo/auditoria`, `/api/modelos/hidraulico/estado`, `/api/modelos/bomba/{ficha}/curva`, `/api/simulate`, `/api/decide`, `/api/scenarios/*`, `/api/aquabot`.

## 4.4 Sincronización temporal

En el prototipo los tres procesos comparten el reloj de la máquina. En producción:

- Activo y gemelo se sincronizan por NTP con la misma fuente de la red OT.
- El gemelo usa siempre la marca **de origen** para el histórico y la de recepción para la obsolescencia.
- Un desfase hacia el futuro de más de 2 s marca UNCERTAIN.


# Catálogo de tags (generado)

Generado desde `config/catalogo_tags.yaml` (versión 1.0). Raíz de tópicos: `aquapark/galicia/zona-toboganes`. Periodo de publicación: 2.0 s para todas las señales. Obsolescencia: 3 periodos. Nomenclatura ISA-5.1 + identificador del elemento del modelo EPANET. Rangos y precisiones: hipótesis C (clase de instrumento habitual, no ficha de fabricante).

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

## 5.1 Ficheros

*Tabla 66. 5.1 Ficheros. Fuente: elaboración propia a partir del repositorio.*

| Fichero | Formato | Contenido |
|---|---|---|
| `maqueta/estructura.yaml` | YAML | Jerarquía **Sitio › Área › Sistema › Equipo › Componente**, con el tipo, el elemento del modelo EPANET, los tags y la configuración as-built de cada nodo |
| `maqueta/zona_toboganes.glb` | **glTF 2.0** binario (estándar de Khronos) | 43 objetos 3D: tramos, válvulas, bombas, vaso, torres, toboganes e instrumentos. Cada nodo se llama como su identificador y lleva en `extras` su tipo, su padre en la jerarquía y sus tags |
| `maqueta/generar_maqueta.py` | Python | Genera ambos ficheros desde la topología de EPANET y el catálogo de tags. No hay geometría ni identificadores escritos a mano por separado |
| `frontend/maqueta.html` | Visor web | Carga el `.glb` (GLTFLoader de three.js r170). Al hacer clic en un objeto muestra los valores **en vivo** de sus tags y marca en rojo los elementos que señala el diagnóstico |

El `.glb` se abre también en cualquier visor glTF estándar o en Blender (los `extras` aparecen como propiedades personalizadas).

## 5.2 Jerarquía e identificadores

```
PARQUE-GAL-01 (parque ficticio; resto = entorno contextual no simulado)
└── ZONA-TOBOGANES
    ├── SALA-BOMBAS ......... P1, P2, PF-01, COL-ASP, COL-01, BP-01
    ├── DISTRIBUCION-Y-ATRACCIONES
    │   ├── RAMAL-A/B/C ..... VS-x (seccionamiento), VE-x (equilibrado), T-x1, T-x2
    │   └── TBG-A/B/C ....... VA-x (servicio), N-x (tobera)
    ├── VASO ................ VASO-01 (R0)
    └── INSTRUMENTACION ..... FT-TOT, FT-A/B/C, PT-ASP, PT-HDR, PT-A/B/C, JT-P1/P2, AT-CL/PH/TUR
```

**Regla de identificadores:** un solo identificador por elemento, el mismo en `model/base_aquatwin.inp`, en el catálogo de tags, en el `.glb`, en la escena 3D del dashboard y en los mensajes del diagnóstico. La prueba `test_maqueta_glb_ids_y_tags_coinciden` comprueba que todos los tramos del modelo y todos los instrumentos están en el `.glb` con sus tags, y que `TBG-A` lleva `FT-A` y `P1` cuelga de `SALA-BOMBAS`.

## 5.3 Vínculo con los tags (ejemplos del `.glb`)

*Tabla 67. 5.3 Vínculo con los tags (ejemplos del .glb). Fuente: elaboración propia a partir del repositorio.*

| Nodo | Tipo | Padre | Tags |
|---|---|---|---|
| P1 | bomba | SALA-BOMBAS | JT-P1, XA-P1, YS-P1 |
| TBG-A | tobogán | DISTRIBUCION-Y-ATRACCIONES | FT-A, PT-A, ZS-VA-A |
| VE-B | válvula de equilibrado | RAMAL-B | ZT-VE-B |
| T-COL | tubería | SALA-BOMBAS | FT-TOT |
| R0 | vaso | VASO | AT-CL, AT-PH, AT-TUR |

## 5.4 Configuración as-built

Cada equipo e instrumento tiene en `estructura.yaml` los campos `fabricante`, `modelo`, `numero_serie`, `firmware`, `fecha_instalacion` y `ultima_calibracion`.

- Las bombas tienen fabricante y modelo (selección de proyecto, dato A).
- Los toboganes tienen su referencia «tipo».
- **Número de serie, firmware y fechas: «N/D (activo ficticio)».** No los inventamos. En una instalación real se rellenarían con la recepción de obra y los certificados de calibración de los instrumentos. El gemelo leería `ultima_calibracion` para ajustar la incertidumbre de cada instrumento.

## 5.5 Uso de la maqueta en los servicios (no solo visualización)

1. **Diagnóstico (SRV-2).** Cuando el gemelo diagnostica un modo de fallo, `live/maqueta.py` localiza el elemento en la jerarquía y devuelve su ruta, sus componentes y sus tags relacionados. Ejemplo real de E2E-03: una fuga → `PARQUE-GAL-01 › ZONA-TOBOGANES › DISTRIBUCION-Y-ATRACCIONES › RAMAL-A`, con los componentes VS-A, VE-A, T-A1 y T-A2 y los tags FT-A, ZS-VS-A y ZT-VE-A. Así el jefe de mantenimiento sabe qué válvula cerrar y qué medidas revisar.
2. **Visor en vivo.** `maqueta.html` colorea en rojo los objetos señalados por el diagnóstico o con datos no fiables, y al seleccionar un objeto muestra sus tags con valor, calidad y edad.
3. **Coherencia del sistema.** El catálogo, el modelo y la maqueta se generan desde las mismas fuentes; una prueba automática impide que diverjan.

## 5.6 Limitaciones

- La geometría es esquemática: tuberías como cilindros entre nodos con las cotas del modelo, y cajas para bombas y torres. No es un modelo BIM ni un levantamiento real.
- La escena del dashboard (pestaña 1) se construye con la misma topología vía API, pero no carga el `.glb`. El visor `maqueta.html` sí lo carga.


# 6. Modelos de comportamiento y diagnóstico: fichas, calibración y validación

## 6.0 Jerarquía de modelos

```
M-BOMBA (componente: curva H-Q de cada bomba)  ──┐
                                                  ├──► M-HID (sistema: EPANET 2.2 de la zona) ──► M-DIAG (residuos + firmas de modos de fallo)
parámetros con procedencia (A/B/C) + calibración ─┘                                         └──► M-DEC (motor de decisión, restricciones duras)
M-VASO (balance de agua del vaso, fuera de EPANET) · M0/M2 (comparación de detectores, fuera de línea)
```

Cada modelo responde a un servicio del CONOPS. Están **encapsulados** como servicio con API: `POST /api/modelos/hidraulico/estado`, `GET /api/modelos/bomba/{P1|P2}/curva`, `/api/decide`, `/api/vivo/estado` (diagnóstico). Cualquier cliente HTTP puede reutilizarlos sin importar el código. No los empaquetamos como FMU (§ 3.10 del diseño).

**Qué datos usamos para validar, sin ambigüedad:**

*Tabla 68. 6.0 Jerarquía de modelos. Fuente: elaboración propia a partir del repositorio.*

| Modelo | Datos de calibración | Datos de validación | ¿Reales? |
|---|---|---|---|
| M-BOMBA | Catálogo Lowara, rodetes /450 y /300 | Catálogo Lowara, rodete /370 (no usado en el ajuste) | **Sí: datos publicados por el fabricante** (clase A). No son medidas de nuestra instalación, que es ficticia |
| M-HID | 3 configuraciones medidas en el activo simulado vía MQTT | 4 configuraciones distintas del mismo activo | **No:** activo simulado (sintético), con parámetros ocultos distintos de los del gemelo |
| M-DIAG / M1 | Episodios sintéticos de entrenamiento | Episodios con semillas disjuntas + fallos provocados en el activo | **No** (sintético) |

---

## 6.1 Ficha M-BOMBA · curva H-Q por semejanza

*Tabla 69. 6.1 Ficha M-BOMBA · curva H-Q por semejanza. Fuente: elaboración propia a partir del repositorio.*

| Campo | Contenido |
|---|---|
| Servicio al que sirve | SRV-5 (selección de bomba y rodete, inversión). SRV-2 (referencia para estimar la pérdida de altura de P1) |
| Entradas | Caudal Q (L/s); diámetro de rodete D (mm) |
| Salidas | Altura H (m) |
| Ecuación | H(Q; D) = r^m · P₃(Q / r^n), con r = D/D₀ y P₃ un polinomio cúbico |
| Parámetros calibrados | Familia e-NSC 150-315 (D₀ = 330 mm): 4 coeficientes del polinomio, **m = 2,12**, **n = 1,20** |
| Elección de la estructura | Grado 3 frente a 2, con validación cruzada «deja uno fuera» **solo en las curvas de calibración** (RMSE LOO grado 2: 1,17 / 1,11 m; grado 3: 0,66 / 0,60 m) |
| Datos de calibración | Catálogo Lowara e-NSC pág. 43: rodetes de 330 mm y 291 mm (17 puntos) |
| Datos de validación (independientes) | Rodete de 310 mm (/370): 9 puntos que no intervienen en el ajuste |
| Métrica declarada y criterio | RMSE (m), sesgo (m), error máximo relativo (%), R². Criterio propio: **error máximo ≤ 5 % de H** |
| Resultado de validación | **RMSE 0,121 m · sesgo −0,04 m · error máx. 0,93 % · R² 0,9994 → ACEPTA** |
| Referencia (afinidad clásica m = 2, n = 1) | Validación en el mismo rodete: RMSE 0,42 m, máx. 3,9 % (acepta). En la familia 125-250 (de 259 a 235 mm): máx. **7,35 % (no acepta)** |
| Rango validado | D entre 291 y 330 mm; Q entre 0 y 154 L/s (rango del catálogo). Fuera de él, extrapolación sin validar |
| Rango nominal de uso | P1 (D = 291 mm) en el punto de trabajo, de 85 a 115 L/s |
| Análisis de errores | El error se concentra en el extremo de caudal alto, donde H cae deprisa (error relativo mayor). Las leyes de afinidad clásicas sobreestiman H al recortar el rodete (sesgo +0,35 a +0,47 m) |
| Límites de validez | Una sola velocidad (1450 rpm, 4 polos, 50 Hz). Sin efecto de la viscosidad ni del desgaste. Los datos del catálogo tienen la tolerancia del ensayo que declara el fabricante (ISO 9906 grado 3B; norma no leída) |
| **Advertencia de independencia** | Primero probamos el polinomio cuadrático, que **no** superó el criterio (máx. 5,84 %). Después adoptamos la regla de elegir el grado por validación cruzada con los datos de calibración. La regla no usa los datos de validación, pero ya los habíamos visto; por eso el resultado es menos independiente de lo que parece. Lo declaramos en `docs/REGISTRO_EJECUCION.md` |
| Evidencias | `results/validacion_modelos/m_bomba_validacion.json` y `.png`; `test_m_bomba_validada_con_datos_reales_de_catalogo` |

![Fig. 5](file:///Users/nbentosinos/Documents/Proyecto_final_gemelos/AquaTwin-Sentinel/results/validacion_modelos/m_bomba_validacion.png)

*Fig. 5. Validación de M-BOMBA con datos del fabricante. Fuente: catálogo Lowara e-NSC, pág. 43; elaboración propia.*

---

## 6.2 Ficha M-HID · modelo hidráulico de la zona (EPANET 2.2)

*Tabla 70. 6.2 Ficha M-HID · modelo hidráulico de la zona (EPANET 2.2). Fuente: elaboración propia a partir del repositorio.*

| Campo | Contenido |
|---|---|
| Servicio al que sirve | SRV-1 (valor esperado de cada señal); SRV-2 (residuos y firmas); SRV-3 (cada opción del motor de decisión); SRV-5 (escenarios) |
| Entradas | Configuración operativa: bombas en marcha, toboganes abiertos, ramales aislados, K de las válvulas de equilibrado. Física: rugosidad, factor de altura de P1, presión residual de tobera, área de fuga, factor del prefiltro |
| Salidas | Caudales (total, por tobogán, por bomba, fuga), presiones (aspiración, colector, pie de torre), altura y potencia de cada bomba |
| Estructura | Red de 23 tramos: 2 bombas con curva del catálogo, 3 válvulas TCV, emisores en las toberas (q = C·p^0,5), válvulas de retención, bypass DN20. `model/base_aquatwin.inp` |
| Parámetros calibrados | Rugosidad ε, factor de altura de P1, presión de tobera. El factor del prefiltro **no** es calibrable: es un error estructural deliberado |
| Rango nominal | Configuraciones con 1 o 2 bombas y de 1 a 3 toboganes; fuga de 0 a 40 cm² en el ramal A |
| Datos de calibración | Campaña automática (`scripts/campana_calibracion.py`) por la cadena real: API → MQTT → activo → MQTT → histórico. 3 configuraciones con P1 (A+B+C, A+C, B+C), 30 s cada una (~15 lecturas por tag) |
| Datos de validación (independientes) | 4 configuraciones **no** usadas: P1 con A+B; P2 con A+B; P2 con C; P1+P2 con A+B+C |
| Ajuste | Rejilla de 624 combinaciones; mínimo χ² ponderado por la precisión de cada instrumento |
| Resultado | ε = 0,02 mm (identificable solo en el intervalo 0,0015-0,05 mm: **mal identificada**); factor de altura de P1 = 0,96 [0,96-0,96]; presión de tobera = 1,75 m [1,75-1,75]. χ² reducido 0,14 |
| Métrica y criterio (declarados antes de ejecutar) | RMSE en validación: caudal por tobogán ≤ 1,0 L/s; total ≤ 2,0 L/s; presión ≤ 0,5 m; potencia ≤ 1,0 kW |
| Resultado de validación (calibrado) | RMSE FT-A 0,079 · FT-B 0,046 · FT-C 0,046 · FT-TOT 0,081 L/s; PT-HDR 0,029 · PT-A 0,033 · PT-B 0,035 · PT-C 0,050 m; JT-P1 0,062 · JT-P2 0,032 kW → **ACEPTA** |
| Comparación con el modelo nominal (sin calibrar) | Validación: FT-TOT 2,42 L/s; FT-B 1,22 L/s; JT-P2 4,57 kW. Con P1 y P2 en paralelo, el modelo nominal dice que P2 no entrega caudal (su válvula de retención no abre) cuando en realidad entrega 9,1 kW: **el error cambia una conclusión cualitativa** |
| Análisis de errores | Sesgo residual positivo en presión (+0,03 m), compatible con el error estructural del prefiltro, que la calibración no puede representar |
| Límites de validez | Régimen permanente (sin transitorios). La verdad virtual es un simulador construido con EPANET: el modelo y el «activo» comparten estructura, así que **esta validación mide la calibración, no la fidelidad del modelo a la física real** |
| Uso para decidir | Válido para comparar configuraciones del motor de decisión dentro del rango nominal. **No** sirve para certificar que una atracción real puede abrir |
| Evidencias | `results/validacion_modelos/m_hid_calibracion_validacion.json`, `m_hid_errores.csv`, `m_hid_validacion.png`, `model/calibracion_activo.yaml`; `test_m_hid_calibrado_cumple_criterios_en_validacion_independiente` |

![Fig. 6](file:///Users/nbentosinos/Documents/Proyecto_final_gemelos/AquaTwin-Sentinel/results/validacion_modelos/m_hid_validacion.png)

*Fig. 6. Validación de M-HID en configuraciones no usadas en la calibración. Fuente: campaña de calibración, datos del activo simulado.*

---

## 6.3 Ficha M-DIAG · detección y diagnóstico en vivo (ligado al AMFE)

*Tabla 71. 6.3 Ficha M-DIAG · detección y diagnóstico en vivo (ligado al AMFE). Fuente: elaboración propia a partir del repositorio.*

| Campo | Contenido |
|---|---|
| Servicio | SRV-2 (diagnóstico y alertas a mantenimiento/operación); dispara SRV-3 |
| Entradas | Señales GOOD; configuración leída de los estados; salida de M-HID |
| Salidas | Estado diagnosticado, elemento y ruta en la maqueta, similitud con cada firma, estimaciones (caudal de fuga, altura relativa de P1, margen a la ventana) |
| Método | Residuo r = (y − ŷ)/σ, con σ² = σ²_instrumento + σ²_modelo (RMSE de validación de M-HID). EWMA con λ = 0,2. Alarma si max\|EWMA\| > 2 durante 4 ciclos (8 s). Diagnóstico por la similitud coseno con las firmas que simula M-HID para la configuración actual |
| Modos de fallo cubiertos (AMFE) | Disparo de bomba (alarma del activo); degradación de P1 (−8 % de altura); fuga en el ramal A; prefiltro colmatado; sesgo/deriva de instrumento (un solo residuo dominante); instrumento congelado o sin señal (calidad del dato); «indeterminado» si la similitud es < 0,7 |
| Validación | Prueba: 40 ciclos normales sin alarma; fuga de 20 cm² diagnosticada con estimación < 25 % de error (estimado 22,8 L/s frente a ~23 L/s reales). Sistema desplegado: 0 alarmas en 60 s; fuga diagnosticada en 9,8 s; FT-B congelado detectado en 28 s (15 muestras × 2 s) |
| Límites | Una sola fuga localizable (ramal A); fallos simultáneos solo mediante el diagnóstico diferencial (S05, fuera de línea). Las firmas son lineales alrededor del punto de trabajo |
| Evidencias | `tests/test_vivo.py`, `docs/evidencias/e2e_resultados.json` |

## 6.4 Ficha M1 / M0 / M2 · comparación de detectores (fuera de línea)

*Tabla 72. 6.4 Ficha M1 / M0 / M2 · comparación de detectores (fuera de línea). Fuente: elaboración propia a partir del repositorio.*

| Campo | Contenido |
|---|---|
| Servicio | Justifica la elección de M1 para SRV-2 |
| Datos | 150 episodios de entrenamiento y 100 de prueba por réplica (3 réplicas), con semillas disjuntas y división por episodio; prueba «difícil» con fallos más pequeños. Sintéticos |
| Métrica declarada | F1, precisión, *recall*, falsas alarmas por 100 h, retardo mediano, acierto de diagnóstico |
| Resultados (prueba) | **M1 residuos físicos: F1 0,975**, falsas alarmas 0,07/100 h, retardo 1,5 min, diagnóstico 94,5 %. M2 bosque aleatorio: F1 0,893, diagnóstico 85,5 %. M0 umbrales: F1 0,414. Isolation Forest: F1 0,025 |
| Límite crítico | Sin calibrar, M1 da alarma el **99,7 %** del tiempo de una jornada normal (calibración sintética previa). Su ventaja depende de tener un M-HID calibrado, lo que confirma la jerarquía de modelos |
| Evidencias | `ai/experiments/resultados_ia.json`, `ai/COMPARATIVA_MODELOS.md` |

## 6.5 Ficha M-DEC · motor de decisión

*Tabla 73. 6.5 Ficha M-DEC · motor de decisión. Fuente: elaboración propia a partir del repositorio.*

| Campo | Contenido |
|---|---|
| Servicio | SRV-3 |
| Entradas | Bombas disponibles, ramales aislados, fiabilidad de los sensores esenciales, parámetros calibrados |
| Salidas | Decisión (operar con condiciones / PARADA-REVISIÓN), configuración y comando, opciones evaluadas con sus motivos de rechazo |
| Método | Enumeración exhaustiva (bombas × combinaciones de toboganes × reequilibrado), EPANET en cada opción y restricciones duras (ventana de cada tobogán, NPSH, fuga aislada, sensores). Orden: seguridad > nº de toboganes > potencia > menor intervención |
| Validación | Pruebas de propiedades (nunca elige una opción inviable; sin opción admisible, para) y E2E-02 (tras aplicar: A 28,2 y B 24,6 L/s, dentro de sus ventanas de 25-33,3 y 19-33,3 L/s) |
| Límites | Solo configuraciones discretas; no optimiza en continuo las válvulas (usa el reequilibrado de `balancing.py`) |

## 6.6 Revalidación

Ver el plan de sostenimiento (documento 8, § 8.4): recalibrar M-HID cada temporada y tras cualquier cambio físico, y revisar M-BOMBA si se cambia de rodete o de bomba.


# 7. Código, infraestructura y despliegue

## 7.1 Repositorio

*Tabla 74. 7.1 Repositorio. Fuente: elaboración propia a partir del repositorio.*

| Carpeta | Contenido |
|---|---|
| `backend/app/aquatwin/` | Núcleo: modelo, escenarios, IA, decisión, API (`api/`), gemelo en vivo (`live/`) |
| `simulador/` | Activo simulado (planta, servicio MQTT, panel local, verdad oculta) |
| `broker/` | Bróker MQTT con autenticación, ACL y TLS |
| `frontend/` | Dashboard, visor de la maqueta y bibliotecas incluidas (vendored) |
| `maqueta/`, `model/`, `config/` | Maqueta, modelo EPANET + calibración, catálogo de tags |
| `scripts/` | Arranque, parada, copia, restauración, credenciales, campaña de calibración, E2E, matrices |
| `tests/` | Pruebas automáticas (pytest) |
| `docs/cap7/` | Esta documentación técnica |

**Control de versiones:** repositorio Git con historial **desde el 01/12/2026**.

- El primer commit recoge el estado del prototipo tras su desarrollo (26-30/11), que no se había versionado. **No reconstruimos un historial ficticio.**
- Desde ese commit, cada corrección va en un commit propio con su motivo.
- Integración continua en `.github/workflows/ci.yml`: pruebas, sistema completo + E2E + seguridad del bróker, e imagen Docker, en un *runner* Linux en cada push.

## 7.2 Entornos

*Tabla 75. 7.2 Entornos. Fuente: elaboración propia a partir del repositorio.*

| | Desarrollo | Producción |
|---|---|---|
| Variable | `AQUATWIN_ENTORNO=desarrollo` (por defecto) | `AQUATWIN_ENTORNO=produccion` |
| MQTT | 1883 sin cifrar en 127.0.0.1 (y 8883 TLS disponible) | **Solo 8883 TLS** (`MQTT_TLS=1`) |
| Lectura de la API | Abierta (rol LECTOR anónimo) | Exige token LECTOR |
| Panel del activo simulado | Publicado en 8766 | No publicado (en una planta real no existe) |
| Fichero | `docker-compose.yml` | `docker-compose.yml` + `docker-compose.prod.yml` |

## 7.3 Contenedores y orquestación

Una imagen (`Dockerfile`, Python 3.11-slim, usuario sin privilegios) y tres servicios en `docker-compose.yml`: `broker`, `activo` y `gemelo`. El gemelo y el activo esperan a que el bróker esté sano. Hay *healthchecks* (puerto 1883; `GET /api/health`). Volúmenes: `secretos` y `lago` (los datos sobreviven a los contenedores).

```bash
docker compose build
docker compose up -d
docker compose ps
docker compose down          # parada (los volúmenes se conservan)
```

**Estado de verificación (01/12/2026, `docs/evidencias/docker_linux.txt`):** probado con Docker Desktop en contenedores **Linux ARM64**:

- la imagen se construye;
- **105 pruebas pasan dentro del contenedor** con un usuario sin privilegios (3 ejecuciones seguidas);
- `docker compose up -d` deja el bróker sano, el activo en línea y el gemelo conectado;
- **la prueba de seguridad (7/7) y la E2E (7/7) pasan contra los contenedores**;
- con la superposición de producción, el MQTT va cifrado entre contenedores, la API exige token para leer (401 sin él) y no se exponen ni 1883 ni el panel del activo.

Llevarlo a Linux destapó cinco problemas reales, todos corregidos:

1. WNTR no tiene rueda para ARM64.
2. Tampoco trae la biblioteca EPANET para ARM64: la compilamos desde el código oficial con SHA-256 fijado.
3. EPANET escribe temporales en el directorio de trabajo.
4. Había una **carrera entre hilos** en EPANET que podía abortar el gemelo (1 de 3 ejecuciones sin cerrojo).
5. El procedimiento de credenciales tenía un círculo vicioso con el bróker.

Es la misma máquina física: la prueba en otro ordenador sigue pendiente (§ 7.5).

## 7.4 Procedimientos (probados en la máquina de desarrollo)

*Tabla 76. 7.4 Procedimientos (probados en la máquina de desarrollo). Fuente: elaboración propia a partir del repositorio.*

| Procedimiento | Orden | Qué hace | Verificado |
|---|---|---|---|
| Instalación | `python3 -m venv .venv && .venv/bin/pip install -r requirements.lock && .venv/bin/pip install -e .` | Dependencias fijadas | Sí (desarrollo); en limpio, ver § 7.5 |
| Credenciales | `.venv/bin/python scripts/configurar_credenciales.py --tls` | Contraseñas MQTT (Argon2), tokens por rol, CA y certificado de pruebas | Sí |
| **Arranque** | `./scripts/arrancar_todo.sh` | Bróker → activo → gemelo, esperando a cada puerto | Sí (E2E) |
| **Parada** | `./scripts/parar_todo.sh` | Gemelo → activo (publica «offline») → bróker, con TERM y espera | Sí |
| **Copia de seguridad** | `./scripts/copia_seguridad.sh [destino]` | Lago + histórico (copia consistente con la API *backup* de SQLite) + calibración + catálogo; `.tar.gz` + SHA-256 | Sí (`docs/evidencias/copia_restauracion.txt`) |
| **Restauración** | `./scripts/restaurar.sh <copia.tar.gz>` | Verifica SHA-256, para, restaura y vuelve a arrancar | Sí (idem) |
| Recalibración | `.venv/bin/python scripts/campana_calibracion.py` | Campaña, ajuste, validación y recarga en caliente | Sí |
| Pruebas | `.venv/bin/python -m pytest` y `.venv/bin/python scripts/prueba_extremo_a_extremo.py` | Unitarias, de integración y E2E | Sí |
| Seguridad del bróker | `.venv/bin/python scripts/prueba_broker_acl.py` | 7 comprobaciones de autenticación, TLS y ACL | Sí |

Los secretos (`config/secretos/`) no van en la copia general: se guardan aparte y cifrados con la herramienta corporativa. Perderlos solo obliga a regenerarlos.

## 7.5 Despliegue en otra máquina

- **Probado:** clonado limpio en otra carpeta de la misma máquina, con entorno virtual nuevo, instalación desde `requirements.lock`, pruebas y arranque (`docs/evidencias/despliegue_limpio.txt`). Esto demuestra que no dependemos de ficheros fuera del repositorio.
- **Contenedores Linux ARM64:** sistema completo, pruebas y E2E (`docs/evidencias/docker_linux.txt`).
- **Criterio del profesor (02/12/2026):** basta con que funcione en nuestro equipo (`docs/evidencias/criterio_profesor_despliegue.txt`). No lo hemos probado en otro ordenador físico; la integración continua lo haría al subir el repositorio a GitHub.


# 8. Verificación, validación y plan de sostenimiento

## 8.1 Estrategia

*Tabla 77. 8.1 Estrategia. Fuente: elaboración propia a partir del repositorio.*

| Nivel | Qué se comprueba | Cómo | Dónde |
|---|---|---|---|
| Unidad / componente | Hidráulica, red, procedencia, decisión, calidad del dato, lago, enclavamientos | pytest (`tests/`) | Local, sin red |
| Integración | Activo ↔ gemelo con el mismo formato de mensaje, sin red (`test_vivo.py`) | pytest | Local |
| Sistema (E2E) | Activo → MQTT → conector → modelo → servicio → usuario → comando → activo | `scripts/prueba_extremo_a_extremo.py` con el sistema desplegado | Local, 3 procesos |
| Seguridad | Autenticación, TLS, ACL | `scripts/prueba_broker_acl.py`, `test_api_vivo_exige_roles` | Local |
| Validación de modelos | M-BOMBA con datos del fabricante; M-HID con configuraciones independientes; M1 con episodios disjuntos | Documento 6 | Local |
| Despliegue | Instalación desde cero, arranque, copia y restauración | `scripts/prueba_despliegue_limpio.sh` | Directorio limpio en la misma máquina |

## 8.2 Matriz de verificación

La matriz completa (método, lugar, criterio, evidencias y resultado de los 32 requisitos) se **genera** a partir de los resultados reales: ver `08b_MATRIZ_VERIFICACION.md` y `matriz_verificacion.csv`. Así no puede contradecir a las pruebas.

## 8.3 Requisitos no cumplidos o no verificados: análisis y acciones

*Tabla 78. 8.3 Requisitos no cumplidos o no verificados: análisis y acciones. Fuente: elaboración propia a partir del repositorio.*

| Requisito | Situación | Causa | Acción propuesta | Responsable | Plazo |
|---|---|---|---|---|---|
| REQ-32 Despliegue en otra máquina | CUMPLE con el criterio del profesor | El profesor indicó (02/12/2026) que basta con que funcione en el equipo de los estudiantes | Funciona en local, en una instalación limpia y en contenedores Linux. Si se sube a GitHub, la CI lo prueba además en otra máquina | Nicolás Bentosinos Bouchot | Opcional |
| (A7) Contenedores | **Probados** en Linux ARM64 (01/12/2026) | — | Repetir en la CI de GitHub (x86-64) al subir el repositorio | Alejandro Varela García | Al subir |
| (A7) Historial de versiones | Desde el 01/12/2026 (antes, sin versionar) | El desarrollo inicial no se versionó | Mantener commits pequeños; no reescribir un historial ficticio | Equipo | Continuo |
| REQ-06 Validación de M-HID | CUMPLE, pero frente al **simulador** | No hay instalación real | Si se consiguen datos de una instalación real: repetir la campaña (`campana_calibracion.py` admite cualquier fuente que publique el mismo catálogo) | — | Fuera del alcance académico |
| Contraste del CONOPS | Pendiente | Requiere a una persona ajena | Entrevista breve (plantilla en CONOPS § 1.10) | Equipo | Antes de la entrega |

## 8.4 Plan de sostenimiento

### Usuarios y roles

*Tabla 79. Usuarios y roles. Fuente: elaboración propia a partir del repositorio.*

| Rol (sistema) | Persona tipo | Puede | Responsable de |
|---|---|---|---|
| LECTOR | Socorrista jefe, dirección | Consultar estado, histórico y alertas | — |
| OPERADOR | Operador de sala de bombas (turno) | Además, aplicar recomendaciones y enviar comandos | Confirmar en campo antes de rearmar; registrar incidencias |
| ADMIN | Administrador del gemelo (técnico de mantenimiento designado) | Además, recargar la calibración; gestionar credenciales y copias | Disponibilidad, copias, recalibración, cambios |
| Responsable de calidad del agua | Técnico del titular del vaso | Rol LECTOR + destinatario de las alertas del RD 742/2013 | Decidir el cierre del vaso |

### Periodicidades concretas

*Tabla 80. Periodicidades concretas. Fuente: elaboración propia a partir del repositorio.*

| Tarea | Periodicidad | Responsable | Procedimiento / criterio |
|---|---|---|---|
| Revisar alertas activas e incidencias del turno | Cada turno | Operador | Panel «En vivo»; incidencias con fecha, tag y acción |
| Comprobar la salud del sistema (`/api/health`, mensajes perdidos, edad de los datos) | Diaria | Administrador | Mensajes perdidos por secuencia = 0; edad < 6 s |
| Copia de seguridad | Diaria (automática con `cron`) + antes de cada cambio | Administrador | `copia_seguridad.sh`; conservar 30 diarias y 12 mensuales |
| Prueba de restauración | Trimestral | Administrador | `restaurar.sh` en un entorno de pruebas; mismo número de lecturas |
| Prueba de seguridad del bróker | Tras cada cambio de configuración, y trimestral | Administrador | `prueba_broker_acl.py` 7/7 |
| Rotación de credenciales y tokens | Semestral, o inmediata si se compromete alguna | Administrador | `configurar_credenciales.py --forzar` y redistribución |
| Calibración de instrumentos (certificados) | Anual, o según el fabricante | Mantenimiento | Actualizar `ultima_calibracion` en la maqueta |
| **Revalidación de M-HID** | **Al inicio de cada temporada**, tras cualquier cambio físico (bomba, rodete, tuberías, válvulas) y si el residuo medio de una señal supera 1 σ durante una semana sin fallo identificado | Administrador + mantenimiento | `campana_calibracion.py`; aceptar solo si cumple los criterios del documento 6; si no, quedarse con la calibración anterior y abrir una incidencia |
| Revisión de M-BOMBA | Al cambiar de bomba o de rodete | Mantenimiento | Repetir la validación con la curva del nuevo modelo |
| Revisión de umbrales de diagnóstico (h, λ, persistencia) | Semestral | Administrador | Falsas alarmas por 100 h < 0,5 en el histórico de operación normal |
| Actualización de dependencias | Trimestral (seguridad: inmediata) | Administrador | Regenerar `requirements.lock`, ejecutar todas las pruebas y la E2E antes de desplegar |
| Revisión normativa (RD 742/2013, Decreto 119/2019, RD 487/2022) | Anual, y ante cambios publicados en el BOE o el DOG | Responsable de calidad | `legal/MATRIZ_NORMATIVA.csv` |

### Gestión de incidencias

1. Detectada (alerta del gemelo o del operador).
2. Registrada (fecha, tag o elemento de la maqueta, severidad).
3. Clasificada como **del activo** (avería real), **del dato** (instrumento) o **del gemelo** (modelo, *software*).
4. Resuelta: en los fallos del gemelo, corrección + prueba de regresión + nueva versión.
5. Cerrada con evidencia.

Si el gemelo no está disponible, **la instalación sigue operando con los procedimientos locales**: el gemelo es un apoyo, no un elemento de seguridad.

### Gestión de cambios y versiones

- Todo cambio en el modelo, el catálogo o los umbrales pasa por las pruebas y la E2E.
- Los parámetros llevan hash y la calibración, fecha y resultado de validación.
- Las recalibraciones que no cumplen los criterios no se despliegan.
- Desarrollo y producción están separados (documento 7, § 7.2).

## 8.5 Informe de pruebas

Resumen de la última ejecución en `docs/INFORME_PRUEBAS.md` y evidencias en `docs/evidencias/`: `pytest.xml`, `e2e_resultados.json`, `prueba_broker_acl.txt`, `despliegue_limpio.txt`, `copia_restauracion.txt`.


# Matriz de verificación (generada)

Última generación: 02/12/2026 17:10 UTC. Fuentes: `docs/evidencias/pytest.xml`, `docs/evidencias/e2e_resultados.json` y evidencias de inspección. **32 cumplen · 0 no cumplen · 0 sin verificar** de 32.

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
| REQ-32 | D | Inspección | inspección de la evidencia registrada | Criterio del profesor (02/12/2026): basta con que funcione en el equipo de los estudiantes. Además: instalación limpia y contenedores Linux | docs/evidencias/criterio_profesor_despliegue.txt [EVIDENCIA]<br>docs/evidencias/despliegue_limpio.txt [EVIDENCIA]<br>docs/evidencias/docker_linux.txt [EVIDENCIA] | **CUMPLE** |


# 9. Glosario

*Tabla 82. 9. Glosario. Fuente: elaboración propia a partir del repositorio.*

| Término | Definición en este proyecto |
|---|---|
| Activo | La zona de tres toboganes. En el prototipo, un **simulador** que la sustituye (`simulador/`) |
| Activo simulado | Proceso que calcula la física con EPANET y unos parámetros **ocultos** al gemelo, añade el error de los instrumentos y publica por MQTT. No es una planta real |
| ACL | Lista de control de acceso: qué usuario puede publicar, suscribirse o recibir en cada tópico MQTT |
| AMFE | Análisis modal de fallos y efectos (`engineering/AMFE_RIESGOS.md`); de él salen los modos de fallo del diagnóstico |
| As-built | Configuración tal como se instaló (número de serie, firmware, calibración). En este proyecto, «N/D (activo ficticio)» |
| Bróker | Servidor MQTT que recibe y reparte los mensajes (`broker/broker.py`) |
| Calidad del dato (Q) | GOOD · UNCERTAIN · BAD. Combina la del origen con la evaluación del gemelo (rango, edad, congelado, desconexión) |
| Calibración | Ajuste de los parámetros del modelo (rugosidad, factor de altura de P1, presión de tobera) para que reproduzca las medidas |
| Clase de dato A/B/C | A: real documentado con fuente; B: derivado reproducible; C: hipótesis o sintético |
| CONOPS | Concepto de operación: para qué sirve el gemelo, a quién y en qué situaciones (documento 1) |
| EPANET 2.2 | Motor de cálculo de redes a presión de la EPA de EE. UU.; motor físico único del gemelo |
| EPS | Simulación en periodo extendido (jornada de 24 h en pasos de 5 min) |
| EWMA | Media móvil exponencialmente ponderada del residuo; suaviza el ruido para detectar desviaciones persistentes |
| Firma de fallo | Vector de residuos normalizado que produce un modo de fallo simulado con EPANET; se compara con el observado |
| Gemelo / sombra digital | Sombra: datos automáticos solo del activo al modelo. Gemelo: también de vuelta. El nuestro es un gemelo con lazo **supervisado** (CONOPS § 1.7) |
| glTF | Formato estándar abierto de modelos 3D (Khronos); `.glb` es su versión binaria |
| Lago de datos | Almacenamiento en bruto e inmutable de todo lo recibido, antes de procesarlo (`data/lake/raw/`) |
| Lazo de retorno | Camino gemelo → activo: recomendación confirmada por el operador → comando MQTT → enclavamientos → ejecución |
| LWT (testamento) | Mensaje que el bróker publica en nombre de un cliente que se desconecta sin despedirse; así sabemos que el activo ha caído |
| M-BOMBA, M-HID, M-DIAG, M-DEC | Modelos de bomba, hidráulico, de diagnóstico y de decisión (documento 6) |
| M0 / M1 / M2 | Detectores comparados: umbrales fijos / residuos físicos + EWMA / bosque aleatorio |
| Maqueta digital | Estructura jerárquica + modelo 3D estándar enlazados con los tags (documento 5) |
| MQTT | Protocolo de mensajería de publicación/suscripción para IoT (versión 3.1.1) |
| QoS 1 | Calidad de servicio MQTT «al menos una vez» |
| Residuo | Medida menos valor esperado por el modelo, dividido por su incertidumbre (σ) |
| Restricción dura | Condición que una opción debe cumplir siempre (ventana de caudal, NPSH, sensores fiables); no se compensa con ahorro energético |
| Retenido (mensaje) | Último mensaje de un tópico que el bróker guarda y entrega a quien se suscribe |
| SSE | Server-Sent Events: suscripción HTTP del panel a la foto del gemelo |
| Tag | Señal con identificador único (p. ej. FT-A, caudal del tobogán A) |
| TCV | Válvula de control de pérdida de carga (válvula de equilibrado en EPANET) |
| UNS | Espacio unificado de nombres: jerarquía de tópicos que refleja la de la planta |
| V/Q/K | Estructura del mensaje: valor, calidad y clave del tag, más la marca temporal de origen |
| Ventana de caudal | Rango de caudal del fabricante dentro del cual el tobogán funciona de forma segura (caso) |
| Verdad oculta | Parámetros del activo simulado que el gemelo no conoce y debe estimar |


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
