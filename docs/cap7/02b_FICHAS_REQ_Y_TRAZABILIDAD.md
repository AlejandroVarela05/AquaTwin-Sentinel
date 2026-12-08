# Fichas de requisitos y trazabilidad (generado)

Este apartado lo genera automáticamente `scripts/generar_matrices.py` a partir de `docs/cap7/requisitos.yaml`, el fichero único donde están escritos los requisitos. Primero se muestra la **trazabilidad**, es decir, de qué capacidad nace cada requisito, qué componentes lo hacen posible y qué pruebas lo comprueban. La trazabilidad se presenta en los dos sentidos: de la capacidad a la prueba y, a la inversa, del componente a los requisitos que atiende. Después se incluye la ficha completa de cada requisito.

## Matriz de trazabilidad: capacidad → requisito → componente → prueba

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
