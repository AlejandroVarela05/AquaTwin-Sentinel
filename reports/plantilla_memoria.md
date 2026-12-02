# 1. Identificación y alcance de este documento {: .nobreak }

**Autores:** Alejandro Varela García y Nicolás Bentosinos Bouchot. **Asignatura:** Empresa Inteligente y Gemelos Digitales (G26GXX4.08A), actividad AE03. **Repositorio:** `AquaTwin-Sentinel/`. **Motor de cálculo:** {{motor}}. **Huella de parámetros:** `{{hash}}`.

Esta memoria analiza el **caso** (escenarios, economía, normativa). La **documentación técnica del gemelo** que pide la rúbrica del proyecto (CONOPS, requisitos, diseño, interfaces, maqueta, fichas de modelo, despliegue, verificación y sostenimiento) está en `reports/DOCUMENTACION_TECNICA.pdf` (fuente: `docs/cap7/`). La correspondencia criterio a criterio está en `docs/MATRIZ_REQUISITOS_ACADEMICOS.md`. En las tablas usamos tres clases de dato: **A** (real documentado, con fuente y página), **B** (derivado con un cálculo reproducible) y **C** (hipótesis o dato sintético creado por nosotros). Ningún dato C se presenta como medida.

# 2. Resumen ejecutivo

**El problema.** En la zona de tres toboganes de un parque acuático (ficticio, en Galicia) una sola bomba principal, P1, alimenta las tres atracciones. Si falla, la reserva P2 es más pequeña. Queríamos saber, con cifras, qué se puede mantener abierto, cómo detectar antes el deterioro y qué mejora merece la pena.

**Lo que hemos construido.** Un gemelo digital académico que ejecuta EPANET 2.2 sobre un modelo trazable (curvas reales de bombas Lowara, caudales de toboganes de fichas de WhiteWater y AQUARENA, hipótesis declaradas), diez escenarios reproducibles, sensores virtuales con fallos inyectados, tres métodos de detección comparados, un motor de decisión con restricciones duras, un asistente (AquaBot) que responde solo con resultados, y un dashboard con el parque en 3D sincronizado con las simulaciones.

**Cifras principales (todas de `results/`).**
- Caso base (S00): P1 trabaja a {{qP1}} L/s y {{hP1}} m, rendimiento {{etaP1}} %, {{pelP1}} kW; los tres toboganes reciben {{qA}}, {{qB}} y {{qC}} L/s, dentro de sus ventanas. Energía de la jornada: {{e0}} kWh ({{c0}} €).
- Si P1 falla a las 14:00 y no se hace nada (S02), los tres toboganes se quedan sin agua: disponibilidad del servicio {{s2_disp}} %.
- Con la reserva P2 (S03) no se pueden alimentar los tres toboganes. El motor evaluó {{s3_nopt}} opciones con EPANET y recomienda abrir **{{s3_best}}** reequilibrando válvulas ({{s3_kw}} kW): disponibilidad {{s3_disp}} %. Mantener los tres abiertos («política ingenua») deja {{s3_nv_fuera}} horas·tobogán funcionando con caudal insuficiente.
- Una fuga de 20 cm² en el ramal A (S04) pierde {{s4_qf}} L/s y baja el caudal de **todos** los ramales; aislando VS-A en 15 minutos, B y C siguen funcionando. Sin aislar se perderían {{s4_vol}} m³ ese día.
- La detección por residuos físicos (M1) obtiene F1 = {{m1_f1}} frente a {{m0_f1}} de las reglas de umbral, y detecta la degradación de P1 el día {{d_m1}} frente al día {{d_m0}} (fallo funcional el día {{d_func}}). Es un resultado optimista: los datos son sintéticos.
- Una reserva igual a P1 elevaría la disponibilidad del día del fallo del {{s9_dispA}} % al {{s9_dispB}} %; un variador en P1 ahorraría {{s9_kwh}} kWh por temporada ({{s9_eur}} €), pero con nuestros supuestos no se amortiza en 10 años.

**Decisión: «sí, con condiciones»** (ver §16): el sistema puede apoyar la operación de la zona y la decisión de respaldo, siempre que se cumplan condiciones medibles y nunca como autorización de apertura.

# 3. Introducción: cómo funciona el agua de un tobogán

Un tobogán acuático necesita un caudal de agua continuo que lubrica el canal y controla la velocidad del usuario. Ese agua **no se consume**: una bomba la aspira del vaso de llegada, la eleva por una tubería a presión hasta la plataforma de salida, se vierte al canal y vuelve al vaso por gravedad en uno o dos minutos. Lo que sí se pierde es poco: evaporación, agua que sacan los bañistas, salpicaduras, lavado de filtros y fugas. Lo explicamos con detalle en `research/ESTADO_DEL_ARTE.md`; aquí basta con tres ideas:

1. **Caudal de circulación ≠ consumo.** En nuestro caso base recirculamos {{recirc}} m³ al día y las pérdidas netas estimadas son {{perd}} m³ (S06): unas {{ratio}} veces menos.
2. **Altura manométrica.** Es la «energía por unidad de peso» que la bomba da al agua, expresada en metros de columna de agua. Tiene que cubrir el desnivel hasta la tobera, la presión que necesita la tobera y las **pérdidas de carga** (la energía que se disipa por rozamiento en tuberías y accesorios).
3. **Curva Q-H.** Cada bomba da más altura cuanto menos caudal impulsa. El punto donde trabaja de verdad es el cruce de su curva con la curva de la red. Por eso una bomba más pequeña no «da menos caudal a cada tobogán por igual»: algunos ramales se quedan sin agua antes que otros.

# 4. Pregunta, objetivos y criterios de éxito

**Pregunta principal.** ¿Cómo podemos anticipar fallos del sistema de agua de la zona de toboganes, mantener el mayor servicio técnicamente admisible y escoger mejoras que reduzcan pérdidas, energía y tiempo de interrupción, con simulaciones reproducibles y datos fiables?

**Objetivos (medibles en este prototipo).**
1. Modelo EPANET 2.2 ejecutable sin errores ni avisos en el caso base, con el 100 % de los parámetros con procedencia (conseguido: 0 avisos; test de procedencia).
2. Al menos diez escenarios reproducibles con KPI, series y explicación causal (conseguido: S00-S09).
3. Comparar al menos tres métodos de detección con división por episodio y métricas estándar (conseguido: M0, M1, M2 y Isolation Forest).
4. Motor de decisión que nunca elija una opción inviable y recomiende parar si no hay ninguna admisible (probado).
5. Escena 3D interactiva sincronizada con EPANET (conseguido; capturas en `assets/capturas/`).
6. Decisión empresarial con condiciones verificables y análisis económico con supuestos declarados (§14 y §16).

**Alcance.** Escala A: parque 3D completo como **contexto no simulado**. Escala B: zona de tres toboganes calculada en detalle. No hemos ampliado la red a todo el parque: no tendríamos datos para defenderla.

# 5. Fuentes y clases de datos

Hemos consultado {{n_fuentes}} fuentes (legislación, fichas de fabricante, manual de EPANET, estadísticas oficiales y documentos docentes), todas con URL, fecha real de consulta y huella SHA-256 en `research/FUENTES.csv`. Cada parámetro del modelo tiene una fila en `research/MATRIZ_EQUIPOS.csv`.

| Dato | Valor | Clase | Fuente |
|---|---|---|---|
| Caudal recomendado AquaTube (TBG-A, mínimo del caso) | 25 L/s, 11 m | A | WhiteWater, *Water Slide Guide 301*, pág. PDF 29 |
| Caudal recomendado Speed Slide (TBG-B, mínimo) | 19 L/s | A | WhiteWater, pág. PDF 28 |
| Caudal Pool Sider (TBG-C, diseño) | 50 L/s, 6 m | A | WhiteWater, pág. PDF 30 |
| Rango de caudal bodyslide/TurboSlide (máximos 33,3 L/s) | 90-120 m³/h | A → B | AQUARENA, fichas web |
| Curvas Q-H de P1 y P2 | tabla de 9-10 puntos | A | Lowara e-NSC, catálogo 2015, pág. 43 |
| Rendimiento máximo y caudal de mejor rendimiento | 84,2 % a 102,5 L/s (P1) | A / B | Catálogo, pág. 43 y curva pág. 109 |
| Rendimiento mínimo de motor IE3 | 93,6 % (30 kW), 92,1 % (15 kW) | A | Reglamento (UE) 2019/1781, cuadro 2 |
| Rugosidad de tubería de plástico nueva | 0,0015 mm | A | Manual EPANET 2.2, tabla 3.2 |
| Coeficientes de pérdidas singulares | 0,2-10 | A | Manual EPANET 2.2, tabla 3.3 |
| Precio de la electricidad (no doméstico, 20-499 MWh, sin IVA, 2026-S1) | {{precio_e}} €/kWh | A | Eurostat nrg_pc_205 |
| Coste unitario del agua, Galicia 2024 | {{precio_a}} €/m³ | A (no es una tarifa) | INE |
| Presión en tobera, cotas, longitudes, diámetros, pérdidas de agua, CAPEX | ver `parametros.yaml` | C | Hipótesis del equipo con sensibilidad |

Cuando faltó un dato seguimos la secuencia fuente primaria → misma familia → cálculo físico → hipótesis con rango (`research/DATOS_FALTANTES.md`). Por ejemplo, la ventana de TBG-C es ±15 % porque solo encontramos un valor publicado.

# 6. Normativa y matriz de aplicabilidad

Situamos el caso en Galicia a fecha 26/11/2026. El resumen está en `legal/INFORME_NORMATIVO.md` y la matriz de 33 requisitos en `legal/MATRIZ_NORMATIVA.csv`.

- **RD 742/2013** (criterios técnico-sanitarios de piscinas): aplica, porque un parque acuático es piscina de uso público tipo 1 (art. 2.2.a). La actualización del BOE de 06/11/2026 **solo deroga la disposición adicional tercera** (formación del personal), por el RD 952/2026 con efectos desde el 7/11/2026; el resto sigue vigente. Usamos sus umbrales del anexo I (pH 7,2-8,0, cierre < 6 o > 9; cloro libre 0,5-2,0 mg/L, cierre por ausencia o > 5; turbidez ≤ 5 UNF, cierre > 20) en el módulo de **alarmas** de calidad, con datos sintéticos.
- **RD 952/2026** (biocidas): entra en vigor el 1/7/2027; condicionado en el tiempo.
- **Decreto 119/2019 de Galicia**: aplica a todas las piscinas de Galicia; relevantes la dosificación independiente por vaso (art. 12.4), la calibración de medidores (art. 13.4) y los toboganes en zona acotada con normas técnicas (art. 16.4).
- **RD 487/2022** (legionelosis, modificado por RD 614/2024): **condicionado** a agua ≥ 24 ºC con aerosolización; requiere datos reales.
- **EN 1069-1:2026, DIN EN 1069-2:2026-09, UNE-EN 15288-1:2019+A1:2025, UNE-EN 13451-3:2023+A1:2026**: hemos verificado su existencia, edición y estado en la tienda de AENOR, **pero no su contenido**. El estándar existe, pero no hemos verificado el requisito detallado: requeriríamos acceso a la norma y revisión profesional. Por eso **ningún umbral del modelo se atribuye a una norma**.

**Consecuencia de diseño:** el sistema nunca muestra «apto» ni «aprobado», solo «cumple criterios del caso», y recuerda que el control de rutina del agua (RD 742/2013, anexo III) es previo a cualquier apertura.

# 7. Arquitectura del gemelo y nivel de madurez

<figure><img src="../engineering/P_ID/pid_zona_toboganes.png"><figcaption>Figura 1. P&amp;ID simplificado generado desde el mismo código que el .inp (IDs idénticos). Fuente: engineering/P_ID.</figcaption></figure>

El núcleo de cálculo es: parámetros con procedencia → generador del `.inp` → EPANET 2.2 → resultados → evaluación, sensores virtuales, IA, decisión y AquaBot → API FastAPI → dashboard 3D. **Un único origen de la verdad:** el frontend no contiene cifras de simulación (hay un test que lo comprueba).

**Gemelo en vivo.** Sobre ese núcleo funciona un flujo de datos automático:
1. Un **activo simulado** (con parámetros ocultos al gemelo) publica 27 señales cada 2 s por MQTT, con valor, calidad y marca temporal.
2. Un conector único las guarda en bruto en un lago de datos y las procesa.
3. El modelo EPANET calibrado calcula el valor esperado de cada señal.
4. Los residuos alimentan el diagnóstico y el motor de decisión.
5. Un operador puede aplicar la recomendación, que vuelve al activo como comando y está sujeta a sus enclavamientos.

Diseño completo en la documentación técnica (documentos 3 y 4).

**Madurez, con evidencia:** **nivel 4 de 5 (prescriptivo con lazo de retorno supervisado) sobre un activo simulado.** La escala es nuestra de trabajo: la de la guía no estaba disponible. Frente a una instalación real **no** es un gemelo: no recibe datos de campo y su modelo hidráulico solo está validado frente al simulador. El único modelo validado con datos reales es el de la bomba (catálogo del fabricante).

# 8. Modelo hidráulico en EPANET 2.2

**Topología.** Vaso R0 (embalse de carga constante, lámina 100,00 m) → aspiración DN350 y prefiltro → bombas P1 (Lowara e-NSC 150-315/300, 30 kW) y P2 (e-NSC 125-250/150, 15 kW) con retención → colector DN300 → tres ramales con válvula de seccionamiento, zanja, válvula de equilibrado (TCV), montante con retención, válvula de aislamiento y tobera. Las toberas están a 112,0 (TBG-A), 115,0 (TBG-B) y 107,0 m (TBG-C).

**Decisiones de modelado clave** (detalle en `docs/DECISIONES.md`):
- **Toberas como emisores** (q = C·p^0,5, descarga a la atmósfera): una bomba incapaz entrega menos caudal. Con demandas fijas (DDA) y solo P2, EPANET «serviría» 103 L/s con {{dda_p}} m de presión en las toberas, un resultado imposible; con emisores da {{emi_tot}} L/s.
- **Retenciones en los montantes:** en la primera prueba, con las bombas paradas, el emisor de EPANET 2.2 dejaba entrar agua por las toberas altas y salir por la baja. Lo detectamos con un test de «agua mágica» y lo corregimos con un componente real.
- **By-pass de caudal mínimo** (DN20): sin él, la bolsa de agua entre retenciones quedaba desconectada y EPANET le asignaba una carga arbitraria que impedía arrancar P2. Con él, **ningún escenario produce avisos del solver**.
- **Equilibrado de ramales:** simulamos la puesta en marcha ajustando las TCV hasta el caudal de diseño (error < 0,05 L/s).

**Selección de la bomba (calculando antes la altura).** El ramal crítico (TBG-B) necesita ~19,9 m de altura de bomba con su válvula abierta. Comparamos tres modelos con EPANET, nuevos y envejecidos (ε = 0,05 mm y −5 % de altura):

| Candidata | P eléctrica nueva [kW] | Margen en TBG-B nueva [m] | Margen envejecida [m] | Decisión |
|---|---|---|---|---|
| e-NSC 150-250/300 | {{sel250_p}} | {{sel250_m}} | {{sel250_mo}} | Descartada: sin margen al envejecer |
| **e-NSC 150-315/300** | {{sel315_p}} | {{sel315_m}} | {{sel315_mo}} | **Elegida (P1)** |
| e-NSC 150-315/370 | {{sel370_p}} | {{sel370_m}} | — | Descartada: +{{sel_diff}} kW que se queman en válvulas |

**Cálculo independiente.** Recalculamos a mano velocidades y pérdidas (Darcy-Weisbach con Swamee-Jain) y la ecuación de energía en el ramal B. La máxima diferencia con EPANET en un tramo es {{v_dif}} m; el error de continuidad en los nudos {{v_cont}} L/s; el residuo de la ecuación de energía {{v_res}} m; la altura de P1 por la curva del catálogo {{v_hcurva}} m frente a {{v_hepa}} m en EPANET. La energía de la jornada es {{eaq}} kWh con nuestro cálculo y {{eepa}} kWh según el informe de energía de EPANET (rendimiento combinado medio {{effepa}} %). Detalle en `engineering/MEMORIA_CALCULO.md`.

<figure><img src="../results/S00/S00_caudales.png"><figcaption>Figura 2. S00: caudal por tobogán en la jornada (EPS de 24 h, paso de 5 min). Bandas: ventana del caso. Fuente: results/S00/timeseries.csv.</figcaption></figure>

**Instante frente a periodo extendido.** A las 13:00, la foto fija y la EPS dan exactamente el mismo caudal porque el vaso es de carga constante y los toboganes no cambian de demanda: aquí la EPS aporta los arranques, paradas y eventos, no la evolución de un depósito como en la práctica de Outeiro.

# 9. Software desarrollado

- **Motor y escenarios** (`backend/app/aquatwin/`): parámetros con validación de procedencia, generador `.inp`, ejecución de EPANET, evaluación, escenarios S00-S09, balance del vaso, análisis.
- **Sensores virtuales:** lecturas cada minuto a partir de EPANET con ruido según una clase de precisión supuesta, y fallos inyectados (sesgo, congelado, deriva, pérdida de paquetes, latencia). Cada lectura está etiquetada `SINTETICO_CON_RUIDO` o `FALLO_INYECTADO`.
- **IA:** M0 (umbrales), M1 (residuos físicos con EWMA y diagnóstico por firmas), M2 (bosque aleatorio) e Isolation Forest (§11).
- **Motor prescriptivo:** enumera bombas × combinaciones de toboganes × reequilibrado × velocidad, ejecuta EPANET en cada una y ordena por seguridad → servicio → energía → intervención. Si nada cumple, recomienda «PARADA / REVISIÓN POR PERSONAL COMPETENTE».
- **AquaBot:** modo offline determinista (plantillas sobre resultados, con citas); reformulación opcional con un LLM solo si se activa por variable de entorno y descartada si introduce cifras nuevas.
- **API y dashboard 3D** (FastAPI + Three.js): ocho pestañas; laboratorio que ejecuta EPANET en vivo; la escena refleja estados y caudales.

<figure><img src="../assets/capturas/02_S03_respaldo_toboganes_3D.png"><figcaption>Figura 3. Captura auténtica del dashboard: S03 a las 15:00 (P1 averiada, P2 en marcha, TBG-C fuera de servicio). El parque fuera de la zona modelada aparece como «entorno contextual no simulado».</figcaption></figure>

# 10. Diseño experimental y trazabilidad

Todos los escenarios parten del **mismo modelo base**; cada cálculo crea una configuración nueva, así que ningún fallo queda «puesto» para el siguiente (hay un test). Cada carpeta `results/<ID>/` contiene ficha (pregunta, configuración, fecha, motor, huella de parámetros, semilla), `.inp`, `.rpt`, serie temporal, KPI, figuras y explicación; `results/manifest.json` los indexa.

| ID | Pregunta | Qué cambia | Evento |
|---|---|---|---|
| S00 | ¿Cumple el caso de referencia? | Nada | — |
| S01 | ¿Detectamos la degradación antes del fallo? | Altura de P1 −0,4 %/día (C) | 45 días |
| S02 | ¿Qué queda si cae P1 sin respuesta? | P1 cerrada | 14:00 |
| S03 | ¿Qué es admisible con P2? | P1 cae; P2 arranca; cierres | 14:00 / {{s3_hora}} |
| S04 | ¿Qué zona pierde capacidad con una rotura y cómo se aísla? | Orificio 20 cm² en el ramal A (C) | 13:00 / 13:15 |
| S05 | ¿Se distinguen fallos encadenados? | P1 −8 %, fuga 6 cm², sesgo +10 % en FT-B | 12:00 / 13:00 |
| S06 | ¿Cómo es el balance de agua? | Pérdidas y reposición (C) | — |
| S07 | ¿Qué margen tienen otras combinaciones? | Combinaciones y variador | — |
| S08 | ¿Cuándo deja de ser fiable la recomendación? | Sensores congelados, pérdidas, latencia | 12:30 / 13:00 |
| S09 | ¿Qué mejora aporta más? | Reserva igual, DN200, variador, sensores | — |

# 11. Resultados y explicación causal

## 11.1 Avería de P1 sin respuesta (S02)
A las 14:00 la presión del colector pasa de {{s2_pre_p}} a {{s2_post_p}} m y el caudal a cero en los tres ramales. **Causa:** sin bomba no hay energía para elevar el agua 7-15 m hasta las toberas; las retenciones evitan que la red se vacíe hacia el vaso por la bomba, pero no generan caudal. La disponibilidad cae a {{s2_disp}} %.

## 11.2 Respaldo con P2 (S03): la decisión central
Con todo abierto, P2 trabaja a la derecha de su curva y da {{emi_A}}, {{emi_B}} y {{emi_C}} L/s: **los tres por debajo de su mínimo**. TBG-B, la tobera más alta, es la más perjudicada porque necesita más altura: cuando P2 da poca presión, el agua se va por los ramales «fáciles». El motor evaluó estas opciones con EPANET:

| Abiertos | Reequilibrado | Q A [L/s] | Q B [L/s] | Q C [L/s] | P [kW] | Admisible | Motivo (primer motivo de rechazo) |
|---|---|---|---|---|---|---|---|
{{tabla_s03}}

Hay {{s3_nadm2}} combinaciones admisibles de dos toboganes. Gana **{{s3_best}}** con reequilibrado porque, a igual servicio (dos toboganes), consume menos ({{s3_kw}} kW). Sin reequilibrar, A+B se queda a {{s3_ab_A}} L/s en TBG-A, dentro de la ventana pero sin el margen del 5 % que exigimos para cubrir la incertidumbre del modelo. En la jornada, aplicando la recomendación a las {{s3_hora}}, la disponibilidad es {{s3_disp}} % frente a {{s3_nv_disp}} % de la política ingenua, que además mantiene {{s3_nv_fuera}} horas·tobogán con caudal insuficiente.

<figure><img src="../results/S03/S03_opciones.png"><figcaption>Figura 4. S03: potencia de P2 por combinación sin reequilibrar; verde = admisible. Fuente: results/S03/kpis.json.</figcaption></figure>

## 11.3 Rotura en el ramal A (S04)
El orificio descarga {{s4_qf}} L/s. P1 pasa de {{s4_qtot0}} a {{s4_qtot}} L/s entregados (incluida la fuga) y su altura baja: la presión del colector cae de {{s4_p0}} a {{s4_p}} m y **todos** los ramales pierden caudal (A {{s4_qA}}, B {{s4_qB}}, C {{s4_qC}} L/s). TBG-A, aguas abajo de la fuga, sale de su ventana. **La fuga no es un problema solo del ramal A.** Al cerrar VS-A (13:15) la fuga se anula; B y C reciben {{s4_qB2}} y {{s4_qC2}} L/s porque el colector sube a {{s4_p2}} m. La disponibilidad es la misma con y sin aislar ({{s4_disp}} % y {{s4_disp_n}} %) porque TBG-A queda inservible en ambos casos; lo que cambia es el agua (sin aislar se pierden {{s4_vol}} m³, aislando {{s4_vol_iso}} m³) y el riesgo: sin aislar, TBG-A funciona {{s4_fuera}} horas con caudal insuficiente. Tras aislar, el motor recomienda {{s4_rec}} con {{s4_rec_p}} reequilibrada ({{s4_rec_kw}} kW): con P1 sin reequilibrar, TBG-C quedaría a {{s7_BC_C}} L/s, sin margen respecto a su máximo.

<figure><img src="../results/S04/S04_caudales.png"><figcaption>Figura 5. S04: caudales con la fuga (13:00) y tras aislar VS-A (13:15). Fuente: results/S04/timeseries.csv.</figcaption></figure>

## 11.4 Degradación progresiva (S01)
Con una pérdida hipotética de 0,4 % de altura al día, el primer tobogán que sale de su ventana es **{{s1_first}}**, el día {{d_func}}. No es el más alto, sino el de ventana relativa más estrecha (−10,7 % entre diseño y mínimo). M1 declara alarma sostenida el día {{d_m1}} ({{ant_m1}} días de anticipación) y M0 el día {{d_m0}} ({{ant_m0}} días). Con PT-HDR, PT-ASP y FT-TOT estimamos el factor de altura de la bomba con un error máximo de {{s1_err}}. No podemos prometer el día real de rotura.

<figure><img src="../results/S01/S01_alarmas.png"><figcaption>Figura 6. S01: fracción de la jornada en alarma por día de desgaste. Datos sintéticos (semillas 7000 + día).</figcaption></figure>

## 11.5 Fallos encadenados (S05)
El desgaste solo baja TBG-B de {{s5_base}} a {{s5_deg}} L/s; la fuga sola a {{s5_lk}}; juntos a {{s5_both}} L/s (la suma de efectos aislados daría {{s5_sum}}): casi aditivos, con una pequeña interacción por la curva de la bomba. M1, comparando cada fase con la anterior, diagnostica «{{s5_d1}}» al inicio, «{{s5_d2}}» a las 12:00 y «{{s5_d3}}» a las 13:00: distingue las tres causas aunque se superpongan.

## 11.6 Agua y nivel del vaso (S06)
Pérdidas netas diarias {{perd}} m³ (evaporación {{evap}}, arrastre {{arr}}, lavado {{lav}}) frente a {{recirc}} m³ recirculados. El nivel baja {{nmin}} cm al arrancar (agua en tránsito por los canales). Bajar el vaso 20 cm cambia los caudales como máximo {{dq20}} L/s: la hipótesis de carga constante vale en operación normal. Con la fuga sin aislar y sin reposición, el descenso admisible supuesto (15 cm) se supera a las {{s6_hora}} y al cierre el nivel habría bajado {{s6_drop}} cm: ahí habría que modelar el vaso como depósito.

## 11.7 Otras combinaciones y variador (S07)
Cerrar un tobogán **no** es neutro: con P1 a velocidad fija y solo A+B abiertos, TBG-A recibe {{s7_AB_A}} L/s, por encima de su máximo, porque P1 sube su altura al bajar el caudal y las válvulas, ajustadas para tres ramales, ya no frenan bastante. Con variador, P1 a {{s7_AB_v}} de su velocidad lo resuelve con {{s7_AB_kw}} kW. Con los tres abiertos, el variador a {{s7_all_v}} reduce la potencia de {{s7_all_fix}} a {{s7_all_kw}} kW manteniendo el caudal de diseño.

## 11.8 Sensores averiados (S08)
Si FT-A se congela a las 12:30, a las 13:30 sigue leyendo {{s8_ftA}} L/s cuando TBG-A recibe en realidad {{s8_real}} L/s (por debajo de su mínimo). M1 avisa a las {{s8_t1}} («indeterminado») y a las {{s8_t2}} identifica «sensor congelado» en FT-A, antes de que aparezca la fuga. La latencia de 5 min retrasa {{s8_lat}} min la detección. Con un sensor esencial no fiable, la salida del motor pasa a «{{s8_dec}}».

# 12. Calibración sintética, verificación, incertidumbre y sensibilidad

**Verificación del código.** §8 y `tests/` ({{n_tests}} pruebas): conversiones, continuidad, energía, bomba sobre su curva, ley del orificio, «agua mágica», reinicio de escenarios, regresión con versión de solver fijada.

**Calibración (demostración metodológica, no de campo).** No tenemos medidas reales. Creamos una «verdad virtual» con rugosidad 0,035 mm, factor de altura 0,962, presión de tobera 1,7 m y un prefiltro 1,5 veces más sucio que el modelo no conoce, y ajustamos por rejilla con medidas sintéticas en tres configuraciones. Resultado: factor de altura {{cal_hf}} (bien identificado), presión de tobera {{cal_pn}} m (cerca), rugosidad {{cal_eps}} mm (intervalo compatible {{cal_eps_i}} mm: **no identificable** con estos sensores). El RMSE de FT-TOT baja de {{cal_rmse0}} a {{cal_rmse1}} L/s. Lo más importante: **sin calibrar, M1 estaría en alarma el {{cal_al0}} % de una jornada sin fallos**; calibrado, el {{cal_al1}} %; con una corrección de sesgo de una jornada de puesta en marcha, el {{cal_al2}} %. La decisión con P2 no cambia ({{cal_n0}} → {{cal_n1}} opciones admisibles).

**Sensibilidad.** Variamos un parámetro cada vez:

| Parámetro | Valor | Q A base | Q B base | Q C base | Mejor opción con P2 | Nº admisibles con P2 |
|---|---|---|---|---|---|---|
{{tabla_sens}}

Ninguna variación probada cambia la opción recomendada con P2; sí cambian el margen y el número de opciones admisibles (sobre todo la presión de tobera y la altura real de P2). **Datos que más merecería medir:** presión necesaria en las toberas, curva real de P2 y caudal por ramal.

# 13. Seguridad, AMFE y decisiones que no autorizamos

El AMFE (`engineering/AMFE_RIESGOS.md`) cubre diez modos de fallo con causa, variable observable, efecto físico con evidencia, detección, mitigación y límite. Su escala de prioridad es **académica**. Interlocks conceptuales: sin caudal por ramal o presión de colector fiables → parada/revisión; ninguna opción admisible → parada; avería de bomba → estudio de contingencia automático; calidad del agua → solo alerta y decisión humana.

**Lo que el sistema no decide nunca:** abrir una atracción, declarar apta el agua, aprobar una instalación o actuar sobre equipos. Tampoco calcula transitorios, succión en rejillas ni el comportamiento del usuario en el canal.

# 14. Impacto empresarial y análisis económico

**Base de la temporada** ({{dias}} días, supuesto): {{e_temp}} kWh de bombeo ({{c_temp}} € a {{precio_e}} €/kWh) y {{a_temp}} m³ de agua neta repuesta (~{{ca_temp}} € a {{precio_a}} €/m³). Los CAPEX son **hipótesis de orden de magnitud** sin ofertas reales.

| Alternativa | CAPEX supuesto [€] | Efecto medido | Valoración |
|---|---|---|---|
| A · Actual + plan de parada | 0 | Día de fallo de P1: disponibilidad {{s9_dispA}} % (2 de 3 toboganes) | Base |
| B · Reserva igual a P1 | {{capB}} | Día de fallo: {{s9_dispB}} % | {{cB1}}-{{cB2}} € por hora·tobogán recuperada con 3 días de fallo por temporada y 10 años |
| C · Ramal B en DN200 | {{capC}} | P2 sigue sin poder abrir los tres toboganes | **Descartada**: el cuello de botella es la curva de P2, no la tubería |
| D · Variador en P1 | {{capD}} | −{{s9_kwh}} kWh/temporada ({{s9_eur}} €); resuelve el exceso de caudal al cerrar ramales | VAN 10 años al 6 %: {{vanD1}} a {{vanD2}} €; retorno simple {{pbD1}}-{{pbD2}} años |
| E · Sensores de ramal | {{capE}} | F1 de M1 {{m1_min}} → {{m1_f1}}; diagnóstico {{m1_diag_min}} % → {{m1_diag}} % | Beneficio en diagnóstico, no cuantificado en euros |

La seguridad es una **restricción**, no una moneda: ninguna alternativa se valora por ahorrar a costa de abrir fuera de ventana. No convertimos horas de tobogán en ingresos porque no tenemos un modelo de demanda.

# 15. Discusión: qué aprendimos y qué falló

**Qué funciona.** El modelo es trazable y verificable; los escenarios explican causas con cifras; el motor de decisión rechaza opciones inviables y razona; M1 supera claramente a los umbrales; la escena 3D muestra lo mismo que EPANET.

**Qué falló durante el trabajo y lo corregimos** (registro completo en `docs/REGISTRO_EJECUCION.md`): agua entrando por toberas con bombas paradas; controles a las 00:00 que no se disparaban en cálculos instantáneos (las fugas no aparecían y M1 «no detectaba» fugas); la orden `OPEN` restablecía la velocidad del variador; una calibración «perfecta» por usar el mismo modelo; textos que afirmaban qué tobogán fallaba sin comprobarlo. La lección: **cada fallo inyectado debe comprobarse contra su efecto físico esperado**.

**Qué no sabemos.** La presión real de las toberas, la curva actual de las bombas, las pérdidas de agua reales, los precios, y el contenido de las normas EN/UNE.

**Del modelo al gemelo: tres datos a medir para la decisión de respaldo.**
1. *Caudal por ramal* (caudalímetro electromagnético en cada montante, cada segundo agregado a 1 min). Si falta o llega mal, no se puede comprobar la ventana: el sistema ya recomienda parar.
2. *Presión de aspiración y de colector* (transmisores en J-ASP y J-HDR, cada segundo). Sin ellas, no se estima el desgaste de la bomba ni la colmatación.
3. *Potencia eléctrica de P1 y P2* (analizador de red, cada minuto). Si se equivoca, el ahorro del variador y el rendimiento quedan sin base.

**La cifra en la que menos confiamos:** la presión de 1,5 m en la tobera (hipótesis C sin ficha), de la que dependen los caudales exactos y el margen de cada opción.

# 16. Conclusión y decisión

**Respuesta: «sí, con condiciones».** El sistema sirve para anticipar fallos y decidir el respaldo de la zona de toboganes, siempre que:

1. **Antes de usarlo en una instalación real**, se mida la presión necesaria en las toberas y la curva de P2, se instalen caudalímetros por ramal y transmisores de presión, y se calibre con tres configuraciones estables; el umbral de M1 se fija con una semana de funcionamiento normal (sin ello, M1 daría falsas alarmas el {{cal_al0}} % del tiempo).
2. **Si P1 falla:** arrancar P2 en ≤ 15 min, abrir solo {{s3_best}} con las consignas de reequilibrado calculadas (o la combinación que el motor recomiende con los datos medidos) y cerrar TBG-C; nunca mantener los tres abiertos.
3. **Si aparece una fuga en un ramal:** cerrar su válvula de seccionamiento en ≤ 15 min; con el ramal A aislado, operar B+C solo con reequilibrado o variador (sin ello TBG-C queda sin margen respecto a su máximo).
4. **Si un sensor esencial falla o está congelado:** parada y revisión.
5. **Nunca** abrir una atracción sin el control de rutina del agua (RD 742/2013, anexo III) y la verificación de personal competente.

**Qué haríamos primero si solo pudiéramos hacer una cosa:** instalar los caudalímetros por ramal (alternativa E): sin ellos no se puede verificar ninguna recomendación y el diagnóstico cae del {{m1_diag}} % al {{m1_diag_min}} %. En segundo lugar, una reserva igual a P1 (B), si su coste real confirma el orden de magnitud supuesto. El variador (D) no se justifica solo por energía con nuestros supuestos, pero sí si se quiere operar con menos toboganes sin reequilibrar.

# 17. Referencias (APA 7) y reproducibilidad

{{referencias}}

**Reproducibilidad.** `python -m venv .venv && .venv/bin/pip install -r requirements.lock && .venv/bin/pip install -e .`; `python scripts/run_validation.py` regenera modelo, escenarios, IA y análisis; `python -m pytest` ejecuta {{n_tests}} pruebas; `python reports/build_reports.py` regenera estos PDF; `./scripts/run_local.sh` abre el dashboard en http://127.0.0.1:8765.

# 18. Declaración de uso de IA y reparto de tareas

Hemos utilizado **Claude Code (Anthropic, Claude Opus 5.5)** como asistente durante todo el proyecto. Siguiendo nuestras instrucciones, generó la mayor parte del código, la documentación y la presentación, y ejecutó las simulaciones y las pruebas.

Nosotros:
- definimos el problema, los usuarios y el encargo;
- tomamos las decisiones del proyecto;
- revisamos los resultados;
- usamos la herramienta para entender el código, la interfaz y los conceptos;
- comprobamos el funcionamiento en nuestro equipo.

Todas las cifras proceden de simulaciones reproducibles del repositorio. La IA no ha sustituido la medición en campo, la lectura de normas de pago ni la revisión profesional. Detalle en `docs/PROCEDENCIA_IA.md`; la declaración oficial se presenta firmada con la plantilla del campus.

**Reparto de tareas** (detalle en `docs/REPARTO_TAREAS.md`): trabajamos casi todo de forma conjunta, con un responsable principal por bloque.
- **Alejandro Varela García:** concepto de operación, modelo EPANET, calibración y validación de los modelos, motor de decisión, AquaBot y documentación técnica.
- **Nicolás Bentosinos Bouchot:** requisitos, normativa, escenarios, gemelo en vivo (activo simulado, MQTT, calidad del dato), detección e IA, interfaz, despliegue y pruebas, y economía.
- Cada bloque lo revisó y validó el otro integrante.
