# AMFE académico (análisis de modos de fallo y sus efectos)

> La escala de prioridad (P × S × D, de 1 a 5 cada factor) es **una escala académica diseñada por nosotros**, no una norma ni una probabilidad real. Sirve para ordenar la discusión, no para estimar el riesgo de una instalación.

| # | Modo de fallo | Causa plausible | Variable observable | Efecto físico (evidencia) | Riesgo operativo | Detección | P | S | D | RPN | Mitigación | Límite del prototipo |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Degradación de P1 | Desgaste de anillos/rodete | PT-HDR, FT-TOT, JT-P1 (altura medida/curva) | −0,4 %/día de altura → TBG-A sale de ventana el día 38 (S01) | Tobogán con poca agua | M1 lo detecta el día 2, M0 el 30 (S01) | 3 | 3 | 2 | 18 | Estimación del factor de altura con presión y caudal; mantenimiento según condición | Tasa de desgaste hipotética; detección optimista sin error de modelo |
| 2 | Bomba parada (P1) | Fallo eléctrico/mecánico | ST-P1, JT-P1 = 0, PT-HDR cae | Caudal 0 en los tres toboganes; colector a 2,5 m (S02) | Atracciones sin agua con usuarios | Inmediata (estado + presión) | 2 | 4 | 1 | 8 | Arrancar P2 y abrir solo A+B reequilibrando (S03, disponibilidad 77,8 %) o reserva igual (alternativa B, 97,2 %) | No modelamos el tiempo real de arranque ni el vaciado de canales |
| 3 | Válvula bloqueada (VE-x o VS-x) | Agarrotamiento, maniobra errónea | FT-x, PT-x | Ramal cerrado sobrealimenta a los otros (S07: A a 33,9 L/s con A+B) | Exceso de velocidad en tobogán | FT-x fuera de ventana | 2 | 4 | 2 | 16 | Enclavamiento: no abrir con un ramal cerrado sin reequilibrar o sin variador | Posición de válvulas supuesta conocida |
| 4 | Fuga/rotura en zanja A | Golpe, junta | FT-TOT − ΣFT-x, PT-HDR | 23 L/s perdidos; TBG-A a 22,3 L/s; todos los ramales bajan (S04) | Pérdida de agua (542 m³/día sin aislar), servicio degradado | M1 en el primer minuto (S08) | 2 | 3 | 1 | 6 | Aislar VS-A; B y C siguen (29,9 y 54,7 L/s) | Orificio de área hipotética; no modelamos erosión del terreno |
| 5 | Pérdida de suministro eléctrico | Corte de red | Todas las bombas paradas | Igual que 2 para P1 y P2 a la vez | Parada total | Inmediata | 2 | 4 | 1 | 8 | Parada y evacuación de toboganes por personal | No hay grupo electrógeno en el caso |
| 6 | Caudalímetro sesgado (FT-B +10 %) | Deriva, suciedad en electrodos | Residuo de un solo sensor | Oculta caudal real bajo (S05) | Decisión errónea | M1 diagnóstico diferencial: «sesgo_sensor (FT-B)» | 3 | 3 | 3 | 27 | Contraste con presión y balance de masa; calibración periódica (Decreto 119/2019 art. 13.4 como buena práctica) | Sesgo inyectado de forma ideal |
| 7 | Transmisor de presión congelado | Fallo electrónico | Lecturas idénticas | Ninguno físico; información falsa | Recomendación ciega | Test de 15 lecturas idénticas (S08) | 2 | 3 | 2 | 12 | Sensor esencial no fiable → PARADA / REVISIÓN | Ruido real podría enmascarar el congelado |
| 8 | Pérdida de telemetría (30 % paquetes, 5 min latencia) | Red, pasarela | Huecos, retraso | Retrasa la detección 5 min con latencia (S08) | Reacción tardía | Vigilancia de huecos | 3 | 2 | 2 | 12 | Bus local con marca de tiempo; alarma de comunicación | No modelamos ciberseguridad (IEC 62443) |
| 9 | Anomalía de calidad del agua | Fallo de dosificación | AQ-CL, AQ-PH, AQ-TUR | Cloro libre cae (serie sintética) | Riesgo sanitario | Alarmas con umbrales del RD 742/2013 anexo I | 2 | 5 | 2 | 20 | Aviso «condición de cierre»; decisión del titular y control analítico | Datos sintéticos; no predice microbiología |
| 10 | Error de configuración del modelo | Parámetro mal introducido, sin calibrar | Residuos sistemáticos | M1 en alarma el 99,7 % del día con el modelo sin calibrar (calibración sintética) | Falsas alarmas → se ignoran | Validación de procedencia (tests) y puesta en marcha | 3 | 3 | 3 | 27 | Calibración + corrección de sesgo con una jornada de puesta en marcha (0 % de alarmas) | Demostración sintética |

## Interlocks conceptuales (el sistema recomienda; no actúa)
1. Sin información fiable de caudal por ramal o presión de colector → **PARADA / REVISIÓN POR PERSONAL COMPETENTE**.
2. Ninguna combinación cumple las restricciones duras → parada (probado con P2 al 30 % de altura).
3. Avería de bomba → se ejecuta automáticamente el estudio de contingencia (motor de decisión, S03).
4. Calidad del agua → solo alerta; las acciones (cierre, análisis) son humanas y siguen el RD 742/2013 y el protocolo de autocontrol.
5. Nunca se muestra «apto» o «aprobado»: solo «cumple criterios del caso».
