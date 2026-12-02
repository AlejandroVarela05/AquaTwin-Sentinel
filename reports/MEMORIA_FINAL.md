# 1. Identificación y alcance de este documento {: .nobreak }

**Autores:** Alejandro Varela García y Nicolás Bentosinos Bouchot. **Asignatura:** Empresa Inteligente y Gemelos Digitales (G26GXX4.08A), actividad AE03. **Repositorio:** `AquaTwin-Sentinel/`. **Motor de cálculo:** EPANET 2.2.0 (libepanet de WNTR 1.5.0). **Huella de parámetros:** `a2069e118f390066`.

Esta memoria analiza el **caso** (escenarios, economía, normativa). La **documentación técnica del gemelo** que pide la rúbrica del proyecto (CONOPS, requisitos, diseño, interfaces, maqueta, fichas de modelo, despliegue, verificación y sostenimiento) está en `reports/DOCUMENTACION_TECNICA.pdf` (fuente: `docs/cap7/`). La correspondencia criterio a criterio está en `docs/MATRIZ_REQUISITOS_ACADEMICOS.md`. En las tablas usamos tres clases de dato: **A** (real documentado, con fuente y página), **B** (derivado con un cálculo reproducible) y **C** (hipótesis o dato sintético creado por nosotros). Ningún dato C se presenta como medida.

# 2. Resumen ejecutivo

**El problema.** En la zona de tres toboganes de un parque acuático (ficticio, en Galicia) una sola bomba principal, P1, alimenta las tres atracciones. Si falla, la reserva P2 es más pequeña. Queríamos saber, con cifras, qué se puede mantener abierto, cómo detectar antes el deterioro y qué mejora merece la pena.

**Lo que hemos construido.** Un gemelo digital académico que ejecuta EPANET 2.2 sobre un modelo trazable (curvas reales de bombas Lowara, caudales de toboganes de fichas de WhiteWater y AQUARENA, hipótesis declaradas), diez escenarios reproducibles, sensores virtuales con fallos inyectados, tres métodos de detección comparados, un motor de decisión con restricciones duras, un asistente (AquaBot) que responde solo con resultados, y un dashboard con el parque en 3D sincronizado con las simulaciones.

**Cifras principales (todas de `results/`).**

- Caso base (S00): P1 trabaja a 104,4 L/s y 23,16 m, rendimiento 84,2 %, 30,1 kW; los tres toboganes reciben 28,0, 25,0 y 50,0 L/s, dentro de sus ventanas. Energía de la jornada: 286,0 kWh (46,6 €).
- Si P1 falla a las 14:00 y no se hace nada (S02), los tres toboganes se quedan sin agua: disponibilidad del servicio 38,9 %.
- Con la reserva P2 (S03) no se pueden alimentar los tres toboganes. El motor evaluó 14 opciones con EPANET y recomienda abrir **A+B** reequilibrando válvulas (14,1 kW): disponibilidad 77,8 %. Mantener los tres abiertos («política ingenua») deja 15,75 horas·tobogán funcionando con caudal insuficiente.
- Una fuga de 20 cm² en el ramal A (S04) pierde 23,0 L/s y baja el caudal de **todos** los ramales; aislando VS-A en 15 minutos, B y C siguen funcionando. Sin aislar se perderían 542 m³ ese día.
- La detección por residuos físicos (M1) obtiene F1 = 0,975 frente a 0,414 de las reglas de umbral, y detecta la degradación de P1 el día 2 frente al día 30 (fallo funcional el día 38). Es un resultado optimista: los datos son sintéticos.
- Una reserva igual a P1 elevaría la disponibilidad del día del fallo del 77,8 % al 97,2 %; un variador en P1 ahorraría 2.771 kWh por temporada (452 €), pero con nuestros supuestos no se amortiza en 10 años.

**Decisión: «sí, con condiciones»** (ver §16): el sistema puede apoyar la operación de la zona y la decisión de respaldo, siempre que se cumplan condiciones medibles y nunca como autorización de apertura.

# 3. Introducción: cómo funciona el agua de un tobogán

Un tobogán acuático necesita un caudal de agua continuo que lubrica el canal y controla la velocidad del usuario. Ese agua **no se consume**: una bomba la aspira del vaso de llegada, la eleva por una tubería a presión hasta la plataforma de salida, se vierte al canal y vuelve al vaso por gravedad en uno o dos minutos. Lo que sí se pierde es poco: evaporación, agua que sacan los bañistas, salpicaduras, lavado de filtros y fugas. Lo explicamos con detalle en `research/ESTADO_DEL_ARTE.md`; aquí basta con tres ideas:

1. **Caudal de circulación ≠ consumo.** En nuestro caso base recirculamos 3.570 m³ al día y las pérdidas netas estimadas son 11,85 m³ (S06): unas 301 veces menos.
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

Hemos consultado 30 fuentes (legislación, fichas de fabricante, manual de EPANET, estadísticas oficiales y documentos docentes), todas con URL, fecha real de consulta y huella SHA-256 en `research/FUENTES.csv`. Cada parámetro del modelo tiene una fila en `research/MATRIZ_EQUIPOS.csv`.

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
| Precio de la electricidad (no doméstico, 20-499 MWh, sin IVA, 2026-S1) | 0,1631 €/kWh | A | Eurostat nrg_pc_205 |
| Coste unitario del agua, Galicia 2024 | 1,29 €/m³ | A (no es una tarifa) | INE |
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

- **Toberas como emisores** (q = C·p^0,5, descarga a la atmósfera): una bomba incapaz entrega menos caudal. Con demandas fijas (DDA) y solo P2, EPANET «serviría» 103 L/s con -11,7 m de presión en las toberas, un resultado imposible; con emisores da 72,8 L/s.
- **Retenciones en los montantes:** en la primera prueba, con las bombas paradas, el emisor de EPANET 2.2 dejaba entrar agua por las toberas altas y salir por la baja. Lo detectamos con un test de «agua mágica» y lo corregimos con un componente real.
- **By-pass de caudal mínimo** (DN20): sin él, la bolsa de agua entre retenciones quedaba desconectada y EPANET le asignaba una carga arbitraria que impedía arrancar P2. Con él, **ningún escenario produce avisos del solver**.
- **Equilibrado de ramales:** simulamos la puesta en marcha ajustando las TCV hasta el caudal de diseño (error < 0,05 L/s).

**Selección de la bomba (calculando antes la altura).** El ramal crítico (TBG-B) necesita ~19,9 m de altura de bomba con su válvula abierta. Comparamos tres modelos con EPANET, nuevos y envejecidos (ε = 0,05 mm y −5 % de altura):

| Candidata | P eléctrica nueva [kW] | Margen en TBG-B nueva [m] | Margen envejecida [m] | Decisión |
|---|---|---|---|---|
| e-NSC 150-250/300 | 27,47 | 1,38 | 0,12 | Descartada: sin margen al envejecer |
| **e-NSC 150-315/300** | 30,10 | 3,23 | 1,89 | **Elegida (P1)** |
| e-NSC 150-315/370 | 35,76 | 7,85 | — | Descartada: +5,7 kW que se queman en válvulas |

**Cálculo independiente.** Recalculamos a mano velocidades y pérdidas (Darcy-Weisbach con Swamee-Jain) y la ecuación de energía en el ramal B. La máxima diferencia con EPANET en un tramo es 0,042 m; el error de continuidad en los nudos 2,3e-05 L/s; el residuo de la ecuación de energía 2e-06 m; la altura de P1 por la curva del catálogo 23,158 m frente a 23,158 m en EPANET. La energía de la jornada es 285,99 kWh con nuestro cálculo y 286,12 kWh según el informe de energía de EPANET (rendimiento combinado medio 78,67 %). Detalle en `engineering/MEMORIA_CALCULO.md`.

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
| S03 | ¿Qué es admisible con P2? | P1 cae; P2 arranca; cierres | 14:00 / 14:15 |
| S04 | ¿Qué zona pierde capacidad con una rotura y cómo se aísla? | Orificio 20 cm² en el ramal A (C) | 13:00 / 13:15 |
| S05 | ¿Se distinguen fallos encadenados? | P1 −8 %, fuga 6 cm², sesgo +10 % en FT-B | 12:00 / 13:00 |
| S06 | ¿Cómo es el balance de agua? | Pérdidas y reposición (C) | — |
| S07 | ¿Qué margen tienen otras combinaciones? | Combinaciones y variador | — |
| S08 | ¿Cuándo deja de ser fiable la recomendación? | Sensores congelados, pérdidas, latencia | 12:30 / 13:00 |
| S09 | ¿Qué mejora aporta más? | Reserva igual, DN200, variador, sensores | — |

# 11. Resultados y explicación causal

## 11.1 Avería de P1 sin respuesta (S02)
A las 14:00 la presión del colector pasa de 24,53 a 2,50 m y el caudal a cero en los tres ramales. **Causa:** sin bomba no hay energía para elevar el agua 7-15 m hasta las toberas; las retenciones evitan que la red se vacíe hacia el vaso por la bomba, pero no generan caudal. La disponibilidad cae a 38,9 %.

## 11.2 Respaldo con P2 (S03): la decisión central
Con todo abierto, P2 trabaja a la derecha de su curva y da 19,5, 12,7 y 40,6 L/s: **los tres por debajo de su mínimo**. TBG-B, la tobera más alta, es la más perjudicada porque necesita más altura: cuando P2 da poca presión, el agua se va por los ramales «fáciles». El motor evaluó estas opciones con EPANET:

| Abiertos | Reequilibrado | Q A [L/s] | Q B [L/s] | Q C [L/s] | P [kW] | Admisible | Motivo (primer motivo de rechazo) |
|---|---|---|---|---|---|---|---|
| A+B | sí | 28,0 | 25,0 | 0,0 | 14,10 | **sí** | — |
| B+C | sí | 0,0 | 20,2 | 50,0 | 15,52 | **sí** | — |
| A+C | sí | 27,8 | 0,0 | 50,0 | 15,96 | **sí** | — |
| B | no | 0,0 | 24,4 | 0,0 | 11,07 | **sí** | — |
| B | sí | 0,0 | 25,0 | 0,0 | 11,13 | **sí** | — |
| A | no | 27,5 | 0,0 | 0,0 | 11,37 | **sí** | — |
| A | sí | 28,0 | 0,0 | 0,0 | 11,42 | **sí** | — |
| C | no | 0,0 | 0,0 | 48,0 | 13,62 | **sí** | — |
| C | sí | 0,0 | 0,0 | 50,0 | 13,82 | **sí** | — |
| A+B | no | 26,2 | 22,7 | 0,0 | 13,72 | no | TBG-A: 26.2 L/s dentro de la ventana pero sin el margen del 5% [26.2, 31.6] L/s |
| B+C | no | 0,0 | 18,4 | 44,5 | 14,98 | no | TBG-B: 18.4 L/s por debajo de su ventana [19.0, 33.3] L/s |
| A+C | no | 22,3 | 0,0 | 43,5 | 15,22 | no | TBG-A: 22.3 L/s por debajo de su ventana [25.0, 33.3] L/s |
| A+B+C | no | 19,5 | 12,7 | 40,6 | 15,66 | no | TBG-A: 19.5 L/s por debajo de su ventana [25.0, 33.3] L/s |
| A+B+C | sí | 25,4 | 4,5 | 50,0 | 16,01 | no | TBG-A: 25.4 L/s dentro de la ventana pero sin el margen del 5% [26.2, 31.6] L/s |

Hay 3 combinaciones admisibles de dos toboganes. Gana **A+B** con reequilibrado porque, a igual servicio (dos toboganes), consume menos (14,1 kW). Sin reequilibrar, A+B se queda a 26,2 L/s en TBG-A, dentro de la ventana pero sin el margen del 5 % que exigimos para cubrir la incertidumbre del modelo. En la jornada, aplicando la recomendación a las 14:15, la disponibilidad es 77,8 % frente a 38,9 % de la política ingenua, que además mantiene 15,75 horas·tobogán con caudal insuficiente.

<figure><img src="../results/S03/S03_opciones.png"><figcaption>Figura 4. S03: potencia de P2 por combinación sin reequilibrar; verde = admisible. Fuente: results/S03/kpis.json.</figcaption></figure>

## 11.3 Rotura en el ramal A (S04)
El orificio descarga 23,0 L/s. P1 pasa de 103,1 a 112,9 L/s entregados (incluida la fuga) y su altura baja: la presión del colector cae de 24,53 a 22,55 m y **todos** los ramales pierden caudal (A 22,3, B 21,1, C 46,6 L/s). TBG-A, aguas abajo de la fuga, sale de su ventana. **La fuga no es un problema solo del ramal A.** Al cerrar VS-A (13:15) la fuga se anula; B y C reciben 29,9 y 54,7 L/s porque el colector sube a 27,36 m. La disponibilidad es la misma con y sin aislar (75,9 % y 75,9 %) porque TBG-A queda inservible en ambos casos; lo que cambia es el agua (sin aislar se pierden 542 m³, aislando 20,7 m³) y el riesgo: sin aislar, TBG-A funciona 6,50 horas con caudal insuficiente. Tras aislar, el motor recomienda B+C con P2 reequilibrada (15,5 kW): con P1 sin reequilibrar, TBG-C quedaría a 54,7 L/s, sin margen respecto a su máximo.

<figure><img src="../results/S04/S04_caudales.png"><figcaption>Figura 5. S04: caudales con la fuga (13:00) y tras aislar VS-A (13:15). Fuente: results/S04/timeseries.csv.</figcaption></figure>

## 11.4 Degradación progresiva (S01)
Con una pérdida hipotética de 0,4 % de altura al día, el primer tobogán que sale de su ventana es **TBG-A**, el día 38. No es el más alto, sino el de ventana relativa más estrecha (−10,7 % entre diseño y mínimo). M1 declara alarma sostenida el día 2 (36 días de anticipación) y M0 el día 30 (8 días). Con PT-HDR, PT-ASP y FT-TOT estimamos el factor de altura de la bomba con un error máximo de 0,037. No podemos prometer el día real de rotura.

<figure><img src="../results/S01/S01_alarmas.png"><figcaption>Figura 6. S01: fracción de la jornada en alarma por día de desgaste. Datos sintéticos (semillas 7000 + día).</figcaption></figure>

## 11.5 Fallos encadenados (S05)
El desgaste solo baja TBG-B de 25,04 a 23,08 L/s; la fuga sola a 23,79; juntos a 22,00 L/s (la suma de efectos aislados daría 21,83): casi aditivos, con una pequeña interacción por la curva de la bomba. M1, comparando cada fase con la anterior, diagnostica «degradacion_bomba» al inicio, «sesgo_sensor (FT-B)» a las 12:00 y «fuga_ramal_A» a las 13:00: distingue las tres causas aunque se superpongan.

## 11.6 Agua y nivel del vaso (S06)
Pérdidas netas diarias 11,85 m³ (evaporación 1,80, arrastre 4,05, lavado 6,0) frente a 3.570 m³ recirculados. El nivel baja -2,63 cm al arrancar (agua en tránsito por los canales). Bajar el vaso 20 cm cambia los caudales como máximo 0,18 L/s: la hipótesis de carga constante vale en operación normal. Con la fuga sin aislar y sin reposición, el descenso admisible supuesto (15 cm) se supera a las 13:43 y al cierre el nivel habría bajado 122 cm: ahí habría que modelar el vaso como depósito.

## 11.7 Otras combinaciones y variador (S07)
Cerrar un tobogán **no** es neutro: con P1 a velocidad fija y solo A+B abiertos, TBG-A recibe 33,9 L/s, por encima de su máximo, porque P1 sube su altura al bajar el caudal y las válvulas, ajustadas para tres ramales, ya no frenan bastante. Con variador, P1 a 0,84 de su velocidad lo resuelve con 15,4 kW. Con los tres abiertos, el variador a 0,95 reduce la potencia de 30,10 a 26,93 kW manteniendo el caudal de diseño.

## 11.8 Sensores averiados (S08)
Si FT-A se congela a las 12:30, a las 13:30 sigue leyendo 28,42 L/s cuando TBG-A recibe en realidad 22,28 L/s (por debajo de su mínimo). M1 avisa a las 12:39 («indeterminado») y a las 12:44 identifica «sensor congelado» en FT-A, antes de que aparezca la fuga. La latencia de 5 min retrasa 5 min la detección. Con un sensor esencial no fiable, la salida del motor pasa a «PARADA / REVISIÓN POR PERSONAL COMPETENTE».

# 12. Calibración sintética, verificación, incertidumbre y sensibilidad

**Verificación del código.** §8 y `tests/` (105 pruebas): conversiones, continuidad, energía, bomba sobre su curva, ley del orificio, «agua mágica», reinicio de escenarios, regresión con versión de solver fijada.

**Calibración (demostración metodológica, no de campo).** No tenemos medidas reales. Creamos una «verdad virtual» con rugosidad 0,035 mm, factor de altura 0,962, presión de tobera 1,7 m y un prefiltro 1,5 veces más sucio que el modelo no conoce, y ajustamos por rejilla con medidas sintéticas en tres configuraciones. Resultado: factor de altura 0,960 (bien identificado), presión de tobera 1,8 m (cerca), rugosidad 0,010 mm (intervalo compatible 0,0015-0,02 mm: **no identificable** con estos sensores). El RMSE de FT-TOT baja de 3,15 a 0,10 L/s. Lo más importante: **sin calibrar, M1 estaría en alarma el 99,7 % de una jornada sin fallos**; calibrado, el 52,6 %; con una corrección de sesgo de una jornada de puesta en marcha, el 0,0 %. La decisión con P2 no cambia (9 → 8 opciones admisibles).

**Sensibilidad.** Variamos un parámetro cada vez:

| Parámetro | Valor | Q A base | Q B base | Q C base | Mejor opción con P2 | Nº admisibles con P2 |
|---|---|---|---|---|---|---|
| rugosidad_mm | 0.0015 | 28,03 | 25,04 | 50,03 | A+B | 9 |
| rugosidad_mm | 0.02 | 27,96 | 24,95 | 50,02 | A+B | 9 |
| rugosidad_mm | 0.05 | 27,88 | 24,84 | 50,00 | A+B | 9 |
| rugosidad_mm | 0.1 | 27,77 | 24,69 | 49,96 | A+B | 8 |
| factor_altura_P1 | 0.95 | 27,14 | 23,88 | 48,99 | A+B | 9 |
| factor_altura_P1 | 0.975 | 27,61 | 24,50 | 49,54 | A+B | 9 |
| factor_altura_P1 | 1.0 | 28,03 | 25,04 | 50,03 | A+B | 9 |
| factor_altura_P1 | 1.025 | 28,43 | 25,56 | 50,51 | A+B | 9 |
| factor_altura_P2 | 0.95 | 28,03 | 25,04 | 50,03 | A+B | 6 |
| factor_altura_P2 | 1.0 | 28,03 | 25,04 | 50,03 | A+B | 9 |
| factor_altura_P2 | 1.05 | 28,03 | 25,04 | 50,03 | A+B | 10 |
| presion_tobera_m | 0.5 | 28,77 | 26,04 | 50,88 | A+B | 10 |
| presion_tobera_m | 1.5 | 28,03 | 25,04 | 50,03 | A+B | 9 |
| presion_tobera_m | 3.0 | 26,96 | 23,72 | 48,72 | A+B | 6 |
| ventana_TBG-C_rel | 0.1 | 28,03 | 25,04 | 50,03 | A+B | 9 |
| ventana_TBG-C_rel | 0.15 | 28,03 | 25,04 | 50,03 | A+B | 9 |
| ventana_TBG-C_rel | 0.2 | 28,03 | 25,04 | 50,03 | A+B | 9 |

Ninguna variación probada cambia la opción recomendada con P2; sí cambian el margen y el número de opciones admisibles (sobre todo la presión de tobera y la altura real de P2). **Datos que más merecería medir:** presión necesaria en las toberas, curva real de P2 y caudal por ramal.

# 13. Seguridad, AMFE y decisiones que no autorizamos

El AMFE (`engineering/AMFE_RIESGOS.md`) cubre diez modos de fallo con causa, variable observable, efecto físico con evidencia, detección, mitigación y límite. Su escala de prioridad es **académica**. Interlocks conceptuales: sin caudal por ramal o presión de colector fiables → parada/revisión; ninguna opción admisible → parada; avería de bomba → estudio de contingencia automático; calidad del agua → solo alerta y decisión humana.

**Lo que el sistema no decide nunca:** abrir una atracción, declarar apta el agua, aprobar una instalación o actuar sobre equipos. Tampoco calcula transitorios, succión en rejillas ni el comportamiento del usuario en el canal.

# 14. Impacto empresarial y análisis económico

**Base de la temporada** (92 días, supuesto): 26.311 kWh de bombeo (4.291 € a 0,1631 €/kWh) y 1.090 m³ de agua neta repuesta (~1.406 € a 1,29 €/m³). Los CAPEX son **hipótesis de orden de magnitud** sin ofertas reales.

| Alternativa | CAPEX supuesto [€] | Efecto medido | Valoración |
|---|---|---|---|
| A · Actual + plan de parada | 0 | Día de fallo de P1: disponibilidad 77,8 % (2 de 3 toboganes) | Base |
| B · Reserva igual a P1 | 9.000-16.000 | Día de fallo: 97,2 % | 33,3-59,3 € por hora·tobogán recuperada con 3 días de fallo por temporada y 10 años |
| C · Ramal B en DN200 | 14.000-26.000 | P2 sigue sin poder abrir los tres toboganes | **Descartada**: el cuello de botella es la curva de P2, no la tubería |
| D · Variador en P1 | 3.500-7.000 | −2.771 kWh/temporada (452 €); resuelve el exceso de caudal al cerrar ramales | VAN 10 años al 6 %: -173 a -3.673 €; retorno simple 7,7-15,5 años |
| E · Sensores de ramal | 9.000-18.000 | F1 de M1 0,823 → 0,975; diagnóstico 72,4 % → 94,5 % | Beneficio en diagnóstico, no cuantificado en euros |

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

1. **Antes de usarlo en una instalación real**, se mida la presión necesaria en las toberas y la curva de P2, se instalen caudalímetros por ramal y transmisores de presión, y se calibre con tres configuraciones estables; el umbral de M1 se fija con una semana de funcionamiento normal (sin ello, M1 daría falsas alarmas el 99,7 % del tiempo).
2. **Si P1 falla:** arrancar P2 en ≤ 15 min, abrir solo A+B con las consignas de reequilibrado calculadas (o la combinación que el motor recomiende con los datos medidos) y cerrar TBG-C; nunca mantener los tres abiertos.
3. **Si aparece una fuga en un ramal:** cerrar su válvula de seccionamiento en ≤ 15 min; con el ramal A aislado, operar B+C solo con reequilibrado o variador (sin ello TBG-C queda sin margen respecto a su máximo).
4. **Si un sensor esencial falla o está congelado:** parada y revisión.
5. **Nunca** abrir una atracción sin el control de rutina del agua (RD 742/2013, anexo III) y la verificación de personal competente.

**Qué haríamos primero si solo pudiéramos hacer una cosa:** instalar los caudalímetros por ramal (alternativa E): sin ellos no se puede verificar ninguna recomendación y el diagnóstico cae del 94,5 % al 72,4 %. En segundo lugar, una reserva igual a P1 (B), si su coste real confirma el orden de magnitud supuesto. El variador (D) no se justifica solo por energía con nuestros supuestos, pero sí si se quiere operar con menos toboganes sin reequilibrar.

# 17. Referencias (APA 7) y reproducibilidad

- AENOR (tienda en línea). (2025). *UNE-EN 15288-1:2019+A1:2025 Piscinas de uso público. Parte 1 (ficha de producto)* [ficha comercial de norma]. https://tienda.aenor.com/es/p/norma-une-en-15288-1-2019-a1-2025-n0074230 Consultado el 2026-11-26. `N03_UNE_EN15288_1`
- AENOR (tienda en línea). (2026). *DIN EN 1069-2:2026-09 Water slides - Part 2: Instructions (ficha de producto)* [ficha comercial de norma]. https://tienda.aenor.com/es/p/norma-din-en-1069-2-2026-09-404064857 Consultado el 2026-11-26. `N02_DIN_EN1069_2_2026`
- AENOR (tienda en línea). (2026). *EN 1069-1:2026 Water slides - Part 1 (ficha de producto)* [ficha comercial de norma]. https://tienda.aenor.com/es/p/norma-cen-en-1069-1-2026-80286 Consultado el 2026-11-26. `N01_EN1069_1_2026`
- AENOR (tienda en línea). (2026). *UNE-EN 13451-3:2023+A1:2026 Equipamiento para piscinas. Parte 3 (ficha de producto)* [ficha comercial de norma]. https://tienda.aenor.com/p/norma-une-en-13451-3-2023-a1-2026-n0075584 Consultado el 2026-11-26. `N04_UNE_EN13451_3`
- AQUARENA. (2017). *AQUARENA image brochure 2017 (EN)* [catálogo de fabricante]. https://www.aquarena.com/wp-content/uploads/2017/06/aquarena_image2017_E_web.pdf Consultado el 2026-11-26. `E04_AQUARENA_IMAGE2017`
- AQUARENA. (s. f.). *AquaRacer (ficha web)* [ficha de producto]. https://www.aquarena.com/en/waterslides/tubeslides/aquaracer/ Consultado el 2026-11-26. `E05_AQUARENA_AQUARACER`
- AQUARENA. (s. f.). *Bodyslide flumes / open water slides (ficha web)* [ficha de producto]. https://www.aquarena.com/en/waterslides/bodyslides/flumes/ Consultado el 2026-11-26. `E07_AQUARENA_FLUMES`
- AQUARENA. (s. f.). *TurboSlide (ficha web)* [ficha de producto]. https://www.aquarena.com/en/waterslides/adrenalinslides/turboslide/ Consultado el 2026-11-26. `E06_AQUARENA_TURBOSLIDE`
- Agencia Estatal Boletín Oficial del Estado. (2026). *Análisis jurídico del RD 487/2022 (modificación por RD 614/2024)* [ficha BOE]. https://www.boe.es/buscar/doc.php?id=BOE-A-2022-10297 Consultado el 2026-11-26. `L04b_RD487_analisis`
- Agencia Estatal Boletín Oficial del Estado. (2026). *Análisis jurídico del RD 742/2013 (referencias posteriores)* [ficha BOE]. https://www.boe.es/buscar/doc.php?id=BOE-A-2013-10580 Consultado el 2026-11-26. `L01b_RD742_analisis`
- Comisión Europea (DOUE L 272, copia BOE). (2019). *Reglamento (UE) 2019/1781 de la Comisión, de 1 de octubre de 2019, requisitos de diseño ecológico para motores eléctricos y variadores de velocidad* [legislación UE (DOUE)]. https://www.boe.es/doue/2019/272/L00075-00094.pdf Consultado el 2026-11-26. `R01_UE_2019_1781_DOUE`
- Equipo. (2026). *AquaTwin: propuesta al profesor (presentación previa)* [documento del equipo]. `D06_PROPUESTA_PREVIA`
- España. Ministerio de Sanidad, Servicios Sociales e Igualdad. (2013). *Real Decreto 742/2013, de 27 de septiembre, por el que se establecen los criterios técnico-sanitarios de las piscinas (texto consolidado)* [legislación (consolidación informativa)]. https://www.boe.es/eli/es/rd/2013/09/27/742/con Consultado el 2026-11-26. `L01_RD742_2013_con`
- España. Ministerio de Sanidad. (2022). *Real Decreto 487/2022, de 21 de junio, por el que se establecen los requisitos sanitarios para la prevención y el control de la legionelosis (consolidado)* [legislación (consolidación informativa)]. https://www.boe.es/eli/es/rd/2022/06/21/487/con Consultado el 2026-11-26. `L04_RD487_2022_con`
- España. Ministerio de la Presidencia, Justicia y Relaciones con las Cortes. (2026). *Real Decreto 952/2026, de 4 de noviembre, por el que se regula el registro y las condiciones de autorización, fabricación, comercialización y uso de biocidas* [legislación (texto original)]. https://www.boe.es/eli/es/rd/2026/11/04/952 Consultado el 2026-11-26. `L02_RD952_2026`
- Eurostat. (2026). *Electricity prices for non-household consumers - bi-annual data (nrg_pc_205), ES, 20-499 MWh* [dataset oficial]. https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/nrg_pc_205?format=JSON&lang=EN&geo=ES&nrg_cons=MWH20-499&tax=X_VAT&currency=EUR&unit=KWH&sinceTimePeriod=2023-S1 Consultado el 2026-11-26. `R02b_EUROSTAT_NRG_PC_205_ES_MWH20_499`
- Eurostat. (2026). *Electricity prices for non-household consumers - bi-annual data (nrg_pc_205), ES, 500-1999 MWh* [dataset oficial]. https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/nrg_pc_205?format=JSON&lang=EN&geo=ES&nrg_cons=MWH500-1999&tax=X_VAT&currency=EUR&unit=KWH&sinceTimePeriod=2023-S1 Consultado el 2026-11-26. `R02_EUROSTAT_NRG_PC_205_ES`
- Instituto Nacional de Estadística. (2026). *Estadística sobre el suministro y saneamiento del agua. Año 2024* [estadística oficial]. https://ine.es/dyngs/Prensa/es/ESSA2024.htm Consultado el 2026-11-26. `R03_INE_ESSA2024`
- U.S. Environmental Protection Agency. (2021). *EPANET 2.2 Manual del usuario (versión en español)* [manual técnico]. https://www.epa.gov/system/files/documents/2021-07/epanet_users_manual_2.2.0-1.pdf Consultado el 2026-11-26. `T02_EPANET_MANUAL_22`
- U.S. Environmental Protection Agency. (s. f.). *EPANET: Application for Modeling Drinking Water Distribution Systems* [web institucional]. https://www.epa.gov/water-research/epanet Consultado el 2026-11-26. `T01_EPANET_EPA`
- UIE. (2026). *Caso naval: informe al armador (enunciado)* [documento docente]. `D02_CASO_NAVAL`
- UIE. (2026). *Caso naval: rúbrica* [documento docente]. `D03_CASO_NAVAL_RUBRICA`
- UIE. (2026). *Contrato de Enseñanza-Aprendizaje «Empresa Inteligente y Gemelos Digitales» G26GXX4.08A, curso 2026-2027* [documento docente]. `D01_CONTRATO_2026_2027`
- UIE. (2026). *Práctica ciudad: la ampliación de Outeiro (enunciado)* [documento docente]. `D04_PRACTICA_CIUDAD`
- UIE. (2026). *Práctica ciudad: rúbrica* [documento docente]. `D05_PRACTICA_CIUDAD_RUBRICA`
- USEPA / Sandia National Laboratories. (s. f.). *WNTR: Water Network Tool for Resilience (repositorio)* [repositorio de software]. https://github.com/USEPA/WNTR Consultado el 2026-11-26. `T03_WNTR_GITHUB`
- WhiteWater West Industries. (2022). *Water Slide Guide 301* [catálogo de fabricante]. https://www.whitewaterwest.com/wp-content/uploads/2022/06/301-Water-Slide-Guide.pdf Consultado el 2026-11-26. `E03_WHITEWATER_301_GUIDE`
- Xunta de Galicia. (2019). *Ficha del Decreto 119/2019 en el Portal de Transparencia* [ficha administrativa]. https://transparencia.xunta.gal/tema/informacion-de-relevancia-xuridica/normativa-en-tramitacion/aprobada-e-publicada-no-dog/-/nt/0300/decreto-1192019-19-setembro-polo-que-regulan-criterios-hixienico-sanitarios-das Consultado el 2026-11-26. `L03_D119_2019_ficha`
- Xunta de Galicia. Consellería de Sanidade. (2019). *Decreto 119/2019, de 19 de septiembre, por el que se regulan los criterios higiénico-sanitarios de las piscinas de Galicia* [legislación autonómica (publicación original)]. https://www.xunta.gal/dog/Publicados/2019/20191008/AnuncioC3K1-300919-0001_es.html Consultado el 2026-11-26. `L03b_D119_2019_DOG_es`
- Xylem / Lowara. (2015). *e-NSC Baureihe 50 Hz - Technischer Katalog (cod. 191002953 Rev. C, 03/2015)* [catálogo técnico de fabricante]. https://www.xylem.com/siteassets/location-specific-content-for-country-sites/germany/aaa-technical-documents/191002953_c_03-2015_e-nsc-32-300_50hz--de-2015-03-25.pdf Consultado el 2026-11-26. `B02_LOWARA_ENSC_2015_DE`

**Reproducibilidad.** `python -m venv .venv && .venv/bin/pip install -r requirements.lock && .venv/bin/pip install -e .`; `python scripts/run_validation.py` regenera modelo, escenarios, IA y análisis; `python -m pytest` ejecuta 105 pruebas; `python reports/build_reports.py` regenera estos PDF; `./scripts/run_local.sh` abre el dashboard en http://127.0.0.1:8765.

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
