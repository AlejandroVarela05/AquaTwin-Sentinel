# 1. Identificación y alcance de este documento

**Autores:** Alejandro Varela García y Nicolás Bentosinos Bouchot. **Asignatura:** Empresa Inteligente y Gemelos Digitales. **Proyecto:** AquaTwin Sentinel. **Motor de cálculo:** {{motor}}. **Huella de parámetros:** `{{hash}}`. Es un código que identifica de forma única el conjunto de datos con el que se calcularon todas las cifras: si alguien cambia un solo parámetro, el código cambia.

## Repositorio del proyecto en GitHub

Todo el trabajo está publicado en un único repositorio de GitHub:

<p class="repo-url" style="text-align:center;font-size:13pt"><a href="{{repo_url}}">{{repo_url}}</a></p>

Un **repositorio** es la carpeta del proyecto guardada con su **historial de versiones**: cada cambio queda registrado con su fecha, su autor y su motivo, de modo que se puede seguir cómo ha evolucionado el trabajo. Por eso no es un simple adjunto, sino el lugar donde vive la evidencia de esta memoria: el código que calcula cada cifra, los resultados de cada escenario y los registros de todas las pruebas. El enlace figura también en la portada, junto con un código QR para abrirlo desde el móvil, y en el pie de todas las páginas.

Además, el repositorio tiene configurada la **integración continua**: cada vez que se sube un cambio, un servidor de GitHub instala el sistema desde cero y ejecuta automáticamente todas las pruebas (apartado 12). Así, cualquiera puede comprobar en la pestaña *Actions* del repositorio que el proyecto funciona en una máquina distinta de la nuestra.

Para orientarse rápidamente, esta tabla indica dónde está cada parte:

| Qué buscar | Dónde está en el repositorio |
|---|---|
| Esta memoria, el resumen ejecutivo y el informe de decisiones (PDF) | `reports/` |
| Documentación técnica del gemelo (capítulo 7) | `docs/cap7/` y `reports/DOCUMENTACION_TECNICA.pdf` |
| Código del gemelo: modelo, escenarios, IA, decisión, API | `backend/app/aquatwin/` |
| Planta simulada y bróker MQTT del gemelo en vivo | `simulador/` y `broker/` |
| Modelo EPANET y parámetros con su procedencia | `model/` |
| Resultados de los escenarios S00-S09 | `results/` |
| Pruebas automáticas y sus evidencias | `tests/` y `docs/evidencias/` |
| Fuentes, normativa y cálculos de ingeniería | `research/`, `legal/` y `engineering/` |
| Presentación, guion y vídeo de la demostración | `presentation/` |
| Instrucciones de instalación y arranque | `README.md` y `QUICKSTART.md` |

## Contenido y alcance de esta memoria

Esta memoria analiza **el caso**: qué ocurre en la zona de toboganes cuando algo falla, qué decisiones conviene tomar y cuánto cuestan las mejoras. Por su parte, el funcionamiento interno del gemelo digital se describe en un documento aparte, la **Documentación técnica**. Allí están el concepto de operación, los requisitos, el diseño, las interfaces, la maqueta, las fichas de los modelos, el despliegue y el plan de verificación. Ambos documentos se complementan y comparten las mismas cifras, porque las dos salen de los mismos resultados.

A lo largo de la memoria distinguimos siempre el **origen de cada dato** mediante tres clases:

- **A · Real documentado:** dato publicado por una fuente identificable (una ley, el catálogo de un fabricante, una estadística oficial), con su página.
- **B · Derivado:** dato que calculamos a partir de datos de clase A con un procedimiento que cualquiera puede repetir.
- **C · Hipótesis o sintético:** dato que hemos supuesto nosotros, justificándolo, o que procede de una simulación.

Ningún dato de clase C se presenta como si fuera una medida real. Esta distinción es importante, ya que el parque es ficticio y, por tanto, no disponemos de mediciones de una instalación concreta.

# 2. Resumen ejecutivo

**El problema.** En la zona de tres toboganes de un parque acuático (ficticio, situado en Galicia) una única bomba principal, llamada P1, alimenta las tres atracciones. Existe una bomba de reserva, P2, pero es más pequeña. Por consiguiente, si P1 falla en plena temporada surge una pregunta muy concreta: ¿qué toboganes se pueden mantener abiertos de forma segura? Asimismo, queríamos saber cómo detectar el deterioro antes de que se produzca la avería y qué mejora compensa realmente su coste.

**Lo que hemos construido.** Para responder, hemos desarrollado un **gemelo digital** académico, es decir, una réplica digital de la instalación que se alimenta de sus datos, calcula cómo debería comportarse y avisa cuando algo no cuadra. Sus piezas son las siguientes:

- un modelo hidráulico en **EPANET 2.2**, el programa de referencia de la Agencia de Protección Ambiental de EE. UU. para calcular redes de agua a presión. Es trazable, porque cada dato tiene su origen: curvas reales de las bombas Lowara, caudales de los toboganes tomados de fichas de WhiteWater y AQUARENA, e hipótesis declaradas;
- diez escenarios reproducibles, que simulan desde el funcionamiento normal hasta averías combinadas;
- sensores virtuales que generan medidas con errores realistas y fallos provocados a propósito;
- tres métodos de detección de fallos, comparados entre sí con métricas estándar;
- un motor de decisión que propone qué hacer respetando restricciones de seguridad que no se pueden saltar;
- un asistente conversacional (AquaBot) que solo responde con resultados del propio sistema;
- un panel de control con el parque en 3D sincronizado con las simulaciones;
- un flujo de datos en vivo con una planta simulada, que permite ver el gemelo funcionando en tiempo real.

**Cifras principales** (todas proceden de la carpeta `results/` del proyecto):

- **Caso base (S00).** P1 bombea {{qP1}} L/s a una altura de {{hP1}} m, con un rendimiento del {{etaP1}} % y una potencia eléctrica de {{pelP1}} kW. Los tres toboganes reciben {{qA}}, {{qB}} y {{qC}} L/s, todos dentro de su rango seguro. La jornada consume {{e0}} kWh ({{c0}} €).
- **Avería sin respuesta (S02).** Si P1 falla a las 14:00 y no se hace nada, los tres toboganes se quedan sin agua y la disponibilidad del servicio cae al {{s2_disp}} %.
- **Respaldo con la reserva (S03).** P2 no es capaz de alimentar los tres toboganes a la vez. El motor de decisión evaluó {{s3_nopt}} opciones con EPANET y recomienda abrir **{{s3_best}}**, reajustando las válvulas, con {{s3_kw}} kW. Así, la disponibilidad sube al {{s3_disp}} %. En cambio, mantener los tres abiertos (la «política ingenua») deja {{s3_nv_fuera}} horas·tobogán funcionando con agua insuficiente.
- **Fuga (S04).** Una rotura de 20 cm² en el ramal A pierde {{s4_qf}} L/s y, además, baja el caudal de **todos** los ramales, no solo el del A. Si se aísla en 15 minutos, B y C siguen funcionando; si no, se pierden {{s4_vol}} m³ ese día.
- **Detección (S01 e IA).** Comparar las medidas con lo que predice el modelo físico obtiene una puntuación F1 de {{m1_f1}}, frente a {{m0_f1}} de las reglas de umbral fijo; la F1 es una nota de 0 a 1 que combina aciertos y falsas alarmas. Además, avisa del desgaste de P1 el día {{d_m1}}, frente al día {{d_m0}}, cuando el fallo funcional llega el día {{d_func}}. Es un resultado optimista, ya que los datos son sintéticos.
- **Inversiones (S09).** Una reserva igual a P1 elevaría la disponibilidad del día del fallo del {{s9_dispA}} % al {{s9_dispB}} %. Por otro lado, un variador de velocidad en P1 ahorraría {{s9_kwh}} kWh por temporada ({{s9_eur}} €), pero con nuestros supuestos no se amortiza en 10 años.

**Decisión: «sí, con condiciones»** (apartado 16). El sistema puede apoyar la operación de la zona y la decisión de respaldo, siempre que se cumplan unas condiciones medibles y nunca como autorización para abrir una atracción.

# 3. Introducción: cómo funciona el agua de un tobogán

Antes de modelar nada, conviene entender el fenómeno físico, puesto que de él dependen todas las decisiones posteriores.

Un tobogán acuático necesita un **caudal** continuo de agua: el volumen que pasa por un punto en cada segundo, que medimos en litros por segundo (L/s). Ese agua cumple dos funciones: lubrica el canal y controla la velocidad del usuario. Sin embargo, **no se consume**. Una bomba la aspira del vaso de llegada (la piscina donde termina el tobogán), la eleva por una tubería a presión hasta la plataforma de salida, se vierte en el canal y regresa al vaso por gravedad en uno o dos minutos. Lo que realmente se pierde es poco: la evaporación, el agua que sacan los bañistas al salir, las salpicaduras, el lavado de los filtros y las posibles fugas. La explicación completa está en `research/ESTADO_DEL_ARTE.md`. Para seguir esta memoria basta con tres ideas:

1. **Caudal de circulación no es lo mismo que consumo.** En nuestro caso base recirculamos {{recirc}} m³ al día, mientras que las pérdidas netas estimadas son de solo {{perd}} m³ (escenario S06), es decir, unas {{ratio}} veces menos. Confundir ambos conceptos llevaría a sobreestimar enormemente el gasto de agua.
2. **Altura manométrica.** Es la energía que la bomba comunica a cada unidad de peso de agua, y se expresa en metros de columna de agua (m). Dicho de forma sencilla: «hasta qué altura sería capaz de subir el agua». Esa altura tiene que cubrir tres cosas: el desnivel hasta la tobera (la boquilla de salida en lo alto del tobogán), la presión que necesita la propia tobera y las **pérdidas de carga**, que son la energía que se disipa por rozamiento en tuberías, codos y válvulas.
3. **Curva Q-H de una bomba.** Cada bomba da más altura cuanto menos caudal impulsa, y viceversa. Su punto de trabajo real es el cruce entre su curva y la curva de la red (la altura que la red exige para cada caudal). Por esta razón, una bomba más pequeña no reparte «un poco menos de agua a cada tobogán por igual». Al contrario, algunos ramales se quedan sin agua antes que otros, en concreto los que necesitan más altura.

# 4. Pregunta, objetivos y criterios de éxito

**Pregunta principal.** ¿Cómo podemos anticipar fallos del sistema de agua de la zona de toboganes, mantener el mayor servicio técnicamente admisible y escoger mejoras que reduzcan las pérdidas, la energía y el tiempo de interrupción, apoyándonos en simulaciones reproducibles y en datos fiables?

**Objetivos medibles del prototipo** (entre paréntesis, si se han alcanzado):

1. Un modelo EPANET 2.2 que se ejecute sin errores ni avisos en el caso base y con el 100 % de los parámetros acompañados de su origen. *(Conseguido: 0 avisos del programa y una prueba automática que comprueba la procedencia de cada parámetro.)*
2. Al menos diez escenarios reproducibles, cada uno con sus indicadores clave (KPI), series temporales y una explicación de las causas. *(Conseguido: S00 a S09.)*
3. Comparar al menos tres métodos de detección, separando los datos por episodios completos para que el método no «haga trampa» viendo datos de prueba, y con métricas estándar. *(Conseguido: M0, M1, M2 e Isolation Forest.)*
4. Un motor de decisión que nunca elija una opción insegura y que recomiende parar si no existe ninguna admisible. *(Probado con pruebas automáticas.)*
5. Una escena 3D interactiva sincronizada con EPANET. *(Conseguido; capturas en `assets/capturas/`.)*
6. Una decisión empresarial con condiciones verificables y un análisis económico con los supuestos declarados. *(Apartados 14 y 16.)*

**Alcance.** Trabajamos a dos escalas. Por un lado, el parque completo aparece en 3D como **contexto no simulado**, solo para situar la zona. Por otro lado, la zona de los tres toboganes se calcula en detalle. Deliberadamente no hemos ampliado el cálculo a todo el parque, ya que no tendríamos datos con los que defenderlo.

# 5. Fuentes y clases de datos

Hemos consultado {{n_fuentes}} fuentes: legislación, fichas de fabricantes, el manual de EPANET, estadísticas oficiales y los documentos de la asignatura. Todas están registradas en `research/FUENTES.csv` con su dirección web, la fecha real de consulta y una huella SHA-256 del documento descargado. Esa huella es una especie de «DNI» del fichero, que demuestra que el documento es exactamente el que se leyó. Además, cada parámetro del modelo tiene su fila en `research/MATRIZ_EQUIPOS.csv`.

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
| Presión en tobera, cotas, longitudes, diámetros, pérdidas de agua, inversión | ver `parametros.yaml` | C | Hipótesis del equipo, con análisis de sensibilidad |

Cuando faltaba un dato, seguimos siempre el mismo orden, documentado en `research/DATOS_FALTANTES.md`: primero, la fuente primaria; si no existía, un producto de la misma familia; después, un cálculo físico; y, solo en último lugar, una hipótesis con su rango. Por ejemplo, la ventana de caudal de TBG-C es de ±15 % porque únicamente encontramos un valor publicado para ese tipo de tobogán.

# 6. Normativa y matriz de aplicabilidad

Situamos el caso en Galicia, con la legislación consultada el 26/11/2026. El resumen está en `legal/INFORME_NORMATIVO.md` y la matriz completa, con 33 requisitos, en `legal/MATRIZ_NORMATIVA.csv`. Para cada norma analizamos si aplica, por qué y con qué límites:

- **RD 742/2013** (criterios técnico-sanitarios de las piscinas). **Aplica**, ya que un parque acuático es una piscina de uso público de tipo 1 (art. 2.2.a). La actualización del BOE del 06/11/2026 **solo deroga la disposición adicional tercera** (la formación del personal), a través del RD 952/2026, con efectos desde el 7/11/2026; el resto sigue vigente. Utilizamos sus umbrales del anexo I en el módulo de **alarmas** de calidad del agua, con datos sintéticos:
  - pH entre 7,2 y 8,0, con cierre si baja de 6 o supera 9;
  - cloro libre entre 0,5 y 2,0 mg/L, con cierre por ausencia o si supera 5;
  - turbidez de hasta 5 UNF, con cierre por encima de 20.
- **RD 952/2026** (biocidas). Entra en vigor el 1/7/2027, por lo que su aplicación está **condicionada en el tiempo**.
- **Decreto 119/2019 de Galicia.** Aplica a todas las piscinas de Galicia. Para nuestro caso resultan relevantes la dosificación independiente por vaso (art. 12.4), la calibración de los medidores (art. 13.4) y que los toboganes estén en una zona acotada y cumplan sus normas técnicas (art. 16.4).
- **RD 487/2022** (prevención de la legionelosis, modificado por el RD 614/2024). Está **condicionado**: solo aplicaría si el agua estuviera a 24 ºC o más y se generaran aerosoles, algo que requeriría datos reales de temperatura.
- **Normas técnicas de toboganes y equipamiento** (EN 1069-1:2026, DIN EN 1069-2:2026-09, UNE-EN 15288-1:2019+A1:2025, UNE-EN 13451-3:2023+A1:2026). Hemos verificado su existencia, edición y estado en la tienda de AENOR, **pero no su contenido**, ya que son normas de pago. En consecuencia, **ningún umbral del modelo se atribuye a una de estas normas**: atribuirles un valor sin haberlas leído sería inventarlo.

**Consecuencia para el diseño.** El sistema nunca muestra «apto» ni «aprobado». Como mucho, indica «cumple los criterios del caso» y recuerda que el control de rutina del agua (RD 742/2013, anexo III) debe hacerse antes de cualquier apertura.

# 7. Arquitectura del gemelo y nivel de madurez

<figure><img src="../engineering/P_ID/pid_zona_toboganes.png"><figcaption>Figura 1. Esquema P&amp;ID simplificado de la zona (P&amp;ID: diagrama de tuberías e instrumentación). Se genera desde el mismo código que el modelo de EPANET, de modo que los identificadores coinciden. Fuente: engineering/P_ID.</figcaption></figure>

El núcleo de cálculo sigue una cadena sencilla:

1. Los parámetros, cada uno con su procedencia, se cargan en el sistema.
2. Un generador construye con ellos el fichero del modelo (`.inp`).
3. EPANET 2.2 lo calcula.
4. Sobre sus resultados trabajan la evaluación, los sensores virtuales, la inteligencia artificial, el motor de decisión y AquaBot.
5. Una API (la interfaz de programación que comunica el cálculo con la pantalla) se lo entrega al panel 3D.

Aplicamos un principio importante: **un único origen de la verdad**. El panel no contiene ninguna cifra escrita a mano, sino que todo lo que muestra procede del cálculo; hay una prueba automática que lo comprueba.

**El gemelo en vivo.** Sobre este núcleo funciona, además, un flujo de datos automático y continuo:

1. Una **planta simulada**, que hace las veces de instalación real y cuyos parámetros internos el gemelo desconoce, publica 27 señales cada 2 segundos. Cada señal lleva su valor, su calidad y la hora a la que se midió. Lo hace mediante MQTT, un protocolo de mensajería ligero muy usado en la industria y en el Internet de las cosas.
2. Un conector único recibe esas señales, las guarda tal cual en un **lago de datos** (un almacén de todo lo recibido, antes de procesarlo) y después las procesa.
3. El modelo EPANET, previamente calibrado, calcula qué valor debería tener cada señal.
4. La diferencia entre lo medido y lo esperado, llamada **residuo**, alimenta el diagnóstico y el motor de decisión.
5. Un operador puede aplicar la recomendación. Esta vuelve a la planta en forma de orden, aunque la planta comprueba sus propias protecciones (enclavamientos) antes de ejecutarla.

El diseño completo está en la Documentación técnica (documentos 3 y 4).

**Nivel de madurez.** Situamos el sistema en el **nivel 4 de 5**: es prescriptivo, porque no solo describe y predice, sino que recomienda qué hacer, y tiene un lazo de retorno supervisado. No obstante, hay que matizarlo, ya que ese nivel se alcanza **sobre una planta simulada**. Frente a una instalación real **no** sería todavía un gemelo, puesto que no recibe datos de campo y su modelo hidráulico solo está validado frente al simulador. El único modelo validado con datos reales es el de la bomba, contrastado con el catálogo del fabricante.

# 8. Modelo hidráulico en EPANET 2.2

**Topología, es decir, cómo está conectada la red.** El agua sale del vaso R0, que EPANET trata como un embalse de nivel constante (lámina en la cota 100,00 m). A continuación:

1. pasa por la tubería de aspiración (DN350) y por un prefiltro;
2. entra en las bombas P1 (Lowara e-NSC 150-315/300, 30 kW) y P2 (e-NSC 125-250/150, 15 kW), cada una con su válvula de retención;
3. se reúne en un colector (DN300);
4. se reparte en tres ramales, cada uno con válvula de seccionamiento, tubería enterrada, válvula de equilibrado (TCV), tubería vertical con retención, válvula de aislamiento y tobera.

Las toberas están a 112,0 m (TBG-A), 115,0 m (TBG-B) y 107,0 m (TBG-C). DN es el diámetro nominal en milímetros. Las válvulas de retención solo dejan pasar el agua en un sentido. Las TCV (*throttle control valves*) son válvulas que se cierran parcialmente para frenar el agua y repartir el caudal entre ramales.

**Decisiones de modelado clave** (detalle en `docs/DECISIONES.md`):

- **Toberas como emisores.** Un emisor es un orificio cuyo caudal depende de la presión: más presión, más caudal (q = C·p^0,5). Así, si la bomba no tiene fuerza suficiente, el modelo entrega menos agua, como pasaría en la realidad. La alternativa, fijar una demanda constante (en inglés, *demand driven analysis*, DDA), da resultados imposibles: con solo P2, EPANET «serviría» 103 L/s con una presión de {{dda_p}} m en las toberas, es decir, negativa. Con emisores, en cambio, da {{emi_tot}} L/s.
- **Válvulas de retención en las tuberías verticales.** En la primera prueba, con las bombas paradas, EPANET dejaba entrar agua por las toberas altas y salir por la baja: un «agua mágica» que no puede existir. Lo detectamos con una prueba automática y lo corregimos añadiendo un componente que también existiría en la realidad.
- **Bypass de caudal mínimo (DN20).** Es una pequeña tubería de derivación. Sin él, el agua atrapada entre dos retenciones quedaba aislada y EPANET le asignaba una presión arbitraria que impedía arrancar P2. Con él, **ningún escenario produce avisos del programa**.
- **Equilibrado de ramales.** Simulamos la puesta en marcha real, en la que un técnico ajusta las TCV hasta que cada tobogán recibe su caudal de diseño. Nuestro ajuste deja un error inferior a 0,05 L/s.

**Selección de la bomba, calculando primero lo que pide la red.** Antes de elegir la bomba, calculamos que el ramal más exigente (TBG-B, el de la tobera más alta) necesita unos 19,9 m de altura con su válvula abierta. Después comparamos tres modelos con EPANET, tanto nuevos como envejecidos. Simulamos el envejecimiento con tuberías algo más rugosas (rugosidad ε = 0,05 mm) y un 5 % menos de altura en la bomba:

| Candidata | P eléctrica nueva [kW] | Margen en TBG-B nueva [m] | Margen envejecida [m] | Decisión |
|---|---|---|---|---|
| e-NSC 150-250/300 | {{sel250_p}} | {{sel250_m}} | {{sel250_mo}} | Descartada: se queda sin margen al envejecer |
| **e-NSC 150-315/300** | {{sel315_p}} | {{sel315_m}} | {{sel315_mo}} | **Elegida (P1)** |
| e-NSC 150-315/370 | {{sel370_p}} | {{sel370_m}} | — | Descartada: +{{sel_diff}} kW que se pierden frenando el agua en las válvulas |

**Comprobación independiente, a mano.** Para no fiarnos ciegamente del programa, recalculamos por nuestra cuenta las velocidades y las pérdidas, con la ecuación de Darcy-Weisbach y el factor de rozamiento de Swamee-Jain, y comprobamos la ecuación de la energía en el ramal B. Los resultados coinciden:

| Comprobación | Resultado |
|---|---|
| Máxima diferencia con EPANET en un tramo | {{v_dif}} m |
| Error de continuidad en los nudos (el agua que entra en cada nudo es la que sale) | {{v_cont}} L/s |
| Residuo de la ecuación de la energía | {{v_res}} m |
| Altura de P1: según la curva del catálogo / según EPANET | {{v_hcurva}} m / {{v_hepa}} m |
| Energía de la jornada: nuestro cálculo / informe de EPANET | {{eaq}} kWh / {{eepa}} kWh |
| Rendimiento combinado medio | {{effepa}} % |

El detalle está en `engineering/MEMORIA_CALCULO.md`.

<figure><img src="../results/S00/S00_caudales.png"><figcaption>Figura 2. S00: caudal por tobogán a lo largo de la jornada (simulación de 24 h con pasos de 5 minutos). Las bandas indican el rango seguro de cada tobogán. Fuente: results/S00/timeseries.csv.</figcaption></figure>

**Una foto fija frente a toda la jornada.** EPANET puede calcular un instante concreto o un periodo extendido (EPS, *extended period simulation*), que encadena instantes a lo largo del día. A las 13:00, ambos cálculos dan exactamente el mismo caudal, puesto que el vaso tiene nivel constante y los toboganes no cambian su demanda. Por tanto, en este caso la simulación de la jornada aporta sobre todo los arranques, las paradas y los eventos (averías, fugas), y no la evolución del nivel de un depósito.

# 9. Software desarrollado

El software se organiza en varios bloques, cada uno con una función clara:

- **Motor y escenarios** (`backend/app/aquatwin/`). Valida la procedencia de los parámetros, genera el modelo, ejecuta EPANET, evalúa los resultados, simula los escenarios S00 a S09, calcula el balance de agua del vaso y realiza los análisis.
- **Sensores virtuales.** Generan lecturas cada minuto a partir de EPANET. Les añaden el error aleatorio propio de un instrumento real, según una clase de precisión supuesta, y les inyectan fallos a propósito: desviación sistemática (sesgo), lectura congelada, deriva lenta, pérdida de datos y retraso. Cada lectura queda etiquetada como `SINTETICO_CON_RUIDO` o `FALLO_INYECTADO`, de modo que nunca se confunde con una medida real.
- **Inteligencia artificial.** Incluye tres detectores más uno de referencia, que comparamos en el apartado 11:
  - M0, reglas de umbral;
  - M1, residuos frente al modelo físico;
  - M2, un bosque aleatorio, un método de aprendizaje automático que combina muchos árboles de decisión;
  - Isolation Forest, un método que busca datos «raros» sin saber qué es un fallo.
- **Motor de decisión.** Prueba todas las combinaciones de bombas, toboganes abiertos, reajuste de válvulas y velocidad, y ejecuta EPANET en cada una. Después las ordena por este criterio: primero la seguridad, después el servicio, luego la energía y, por último, la menor intervención. Si ninguna cumple, recomienda «PARADA / REVISIÓN POR PERSONAL COMPETENTE».
- **AquaBot.** Funciona sin conexión y de forma determinista: siempre da la misma respuesta a la misma pregunta, construida con los resultados y citando su origen. Opcionalmente puede reformular el texto con un modelo de lenguaje, pero esa versión se descarta si introduce alguna cifra que no esté en los resultados.
- **API y panel 3D.** Usan FastAPI para el servidor y Three.js para los gráficos 3D. El panel tiene una pestaña en vivo y ocho de análisis, entre ellas un laboratorio que ejecuta EPANET al momento; la escena 3D refleja los estados y los caudales.

<figure><img src="../assets/capturas/02_S03_respaldo_toboganes_3D.png"><figcaption>Figura 3. Captura real del panel: escenario S03 a las 15:00 (P1 averiada, P2 en marcha, TBG-C fuera de servicio). El parque fuera de la zona modelada aparece como «entorno contextual no simulado».</figcaption></figure>

# 10. Diseño experimental y trazabilidad

Todos los escenarios parten del **mismo modelo base**, y cada cálculo crea una configuración nueva. De este modo, ningún fallo se queda «puesto» por error para el escenario siguiente; existe además una prueba automática que lo garantiza.

Cada carpeta `results/<ID>/` contiene lo necesario para que cualquiera repita y entienda el resultado:
- una ficha con la pregunta, la configuración, la fecha, el motor, la huella de parámetros y la semilla aleatoria;
- el modelo (`.inp`) y el informe de EPANET (`.rpt`);
- la serie temporal, los indicadores, las figuras y la explicación.

El fichero `results/manifest.json` los indexa todos.

| ID | Pregunta | Qué cambia | Evento |
|---|---|---|---|
| S00 | ¿Cumple el caso de referencia? | Nada | — |
| S01 | ¿Detectamos la degradación antes del fallo? | Altura de P1 −0,4 %/día (C) | 45 días |
| S02 | ¿Qué queda si cae P1 sin respuesta? | P1 cerrada | 14:00 |
| S03 | ¿Qué es admisible con P2? | P1 cae; P2 arranca; cierres | 14:00 / {{s3_hora}} |
| S04 | ¿Qué zona pierde capacidad con una rotura y cómo se aísla? | Orificio de 20 cm² en el ramal A (C) | 13:00 / 13:15 |
| S05 | ¿Se distinguen fallos encadenados? | P1 −8 %, fuga de 6 cm², sesgo +10 % en FT-B | 12:00 / 13:00 |
| S06 | ¿Cómo es el balance de agua? | Pérdidas y reposición (C) | — |
| S07 | ¿Qué margen tienen otras combinaciones? | Combinaciones y variador | — |
| S08 | ¿Cuándo deja de ser fiable la recomendación? | Sensores congelados, pérdidas, retraso | 12:30 / 13:00 |
| S09 | ¿Qué mejora aporta más? | Reserva igual, DN200, variador, sensores | — |

# 11. Resultados y explicación causal

En este apartado no nos limitamos a dar cifras, sino que explicamos **por qué** ocurre cada cosa, ya que entender la causa es lo que permite decidir bien.

## 11.1 Avería de P1 sin respuesta (S02)
A las 14:00 la presión del colector pasa de {{s2_pre_p}} a {{s2_post_p}} m y el caudal cae a cero en los tres ramales. **Causa:** sin bomba no hay energía para elevar el agua entre 7 y 15 m hasta las toberas. Las válvulas de retención evitan que la red se vacíe hacia el vaso a través de la bomba, pero no pueden generar caudal. En consecuencia, la disponibilidad del servicio cae al {{s2_disp}} %.

## 11.2 Respaldo con P2 (S03): la decisión central
Si, tras la avería, se arranca P2 y se dejan los tres toboganes abiertos, P2 trabaja en la zona derecha de su curva (mucho caudal y poca altura) y da {{emi_A}}, {{emi_B}} y {{emi_C}} L/s: **los tres por debajo de su mínimo seguro**. TBG-B, la tobera más alta, es la más perjudicada. La razón es que, cuando la bomba da poca presión, el agua se escapa por los ramales «fáciles», los que exigen menos altura.

Por este motivo, el motor de decisión evaluó con EPANET las siguientes opciones:

| Abiertos | Reequilibrado | Q A [L/s] | Q B [L/s] | Q C [L/s] | P [kW] | Admisible | Motivo (primer motivo de rechazo) |
|---|---|---|---|---|---|---|---|
{{tabla_s03}}

Hay {{s3_nadm2}} combinaciones admisibles de dos toboganes. Gana **{{s3_best}}** con reequilibrado porque, ofreciendo el mismo servicio (dos toboganes), consume menos ({{s3_kw}} kW). Conviene fijarse en un detalle: sin reequilibrar, A+B deja TBG-A en {{s3_ab_A}} L/s. Ese valor está dentro de su rango, pero no tiene el margen del 5 % que exigimos para cubrir la incertidumbre del modelo, y por eso se descarta. A lo largo de la jornada, aplicando la recomendación a las {{s3_hora}}, la disponibilidad es del {{s3_disp}} %. En cambio, con la política ingenua es del {{s3_nv_disp}} % y, además, deja {{s3_nv_fuera}} horas·tobogán con caudal insuficiente, lo cual supone un riesgo para los usuarios.

<figure><img src="../results/S03/S03_opciones.png"><figcaption>Figura 4. S03: potencia de P2 en cada combinación sin reequilibrar; en verde, las admisibles. Fuente: results/S03/kpis.json.</figcaption></figure>

## 11.3 Rotura en el ramal A (S04)
El orificio de la rotura descarga {{s4_qf}} L/s. Como consecuencia, P1 pasa de entregar {{s4_qtot0}} a {{s4_qtot}} L/s (fuga incluida) y, al trabajar con más caudal, su altura baja. La presión del colector cae de {{s4_p0}} a {{s4_p}} m y, por tanto, **todos** los ramales pierden caudal: A {{s4_qA}}, B {{s4_qB}} y C {{s4_qC}} L/s. TBG-A, situado aguas abajo de la fuga, sale de su rango seguro. La conclusión es clara: **una fuga no es un problema solo del ramal donde ocurre**.

Al cerrar la válvula de seccionamiento VS-A (13:15), la fuga se anula. B y C reciben entonces {{s4_qB2}} y {{s4_qC2}} L/s, ya que la presión del colector sube a {{s4_p2}} m.

Curiosamente, la disponibilidad es la misma con y sin aislar ({{s4_disp}} % y {{s4_disp_n}} %), puesto que TBG-A queda inservible en ambos casos. Sin embargo, lo que cambia es muy relevante:
- el agua: sin aislar se pierden {{s4_vol}} m³, y aislando, {{s4_vol_iso}} m³;
- el riesgo: sin aislar, TBG-A funciona {{s4_fuera}} horas con caudal insuficiente.

Tras aislar, el motor recomienda {{s4_rec}} con {{s4_rec_p}} reequilibrada ({{s4_rec_kw}} kW), ya que con P1 sin reequilibrar TBG-C quedaría en {{s7_BC_C}} L/s, sin margen respecto a su máximo.

<figure><img src="../results/S04/S04_caudales.png"><figcaption>Figura 5. S04: caudales con la fuga (13:00) y tras aislar VS-A (13:15). Fuente: results/S04/timeseries.csv.</figcaption></figure>

## 11.4 Degradación progresiva (S01)
Suponemos que P1 pierde un 0,4 % de altura al día por desgaste, una hipótesis de clase C. En ese caso, el primer tobogán que sale de su rango es **{{s1_first}}**, el día {{d_func}}. Llama la atención que no sea el más alto, sino el que tiene la ventana relativa más estrecha: solo un −10,7 % entre su caudal de diseño y su mínimo.

M1 declara una alarma sostenida el día {{d_m1}}, es decir, con {{ant_m1}} días de anticipación, mientras que M0 lo hace el día {{d_m0}} ({{ant_m0}} días). Además, con los sensores de presión (PT-HDR y PT-ASP) y el caudalímetro total (FT-TOT) estimamos el factor de altura de la bomba con un error máximo de {{s1_err}}. Aun así, no podemos prometer el día exacto en que se rompería.

<figure><img src="../results/S01/S01_alarmas.png"><figcaption>Figura 6. S01: fracción de la jornada en alarma según el día de desgaste. Datos sintéticos (semillas 7000 + día).</figcaption></figure>

## 11.5 Fallos encadenados (S05)
En la realidad, los fallos no siempre llegan de uno en uno, así que probamos tres a la vez:
- el desgaste solo baja TBG-B de {{s5_base}} a {{s5_deg}} L/s;
- la fuga sola lo baja a {{s5_lk}} L/s;
- juntos lo bajan a {{s5_both}} L/s, mientras que la suma de sus efectos por separado daría {{s5_sum}}.

Es decir, los efectos son casi aditivos, con una pequeña interacción debida a la curva de la bomba. Lo más interesante es que M1, comparando cada fase con la anterior, diagnostica «{{s5_d1}}» al inicio, «{{s5_d2}}» a las 12:00 y «{{s5_d3}}» a las 13:00. Por tanto, distingue las tres causas aunque se superpongan.

## 11.6 Agua y nivel del vaso (S06)
Las pérdidas netas diarias son de {{perd}} m³ (evaporación {{evap}}, arrastre {{arr}} y lavado de filtros {{lav}}), frente a {{recirc}} m³ recirculados. Al arrancar, el nivel del vaso baja {{nmin}} cm, ya que parte del agua está «en tránsito» por los canales. Si el vaso bajara 20 cm, los caudales cambiarían como mucho {{dq20}} L/s; por tanto, suponer el nivel constante es válido en operación normal.

Sin embargo, con la fuga sin aislar y sin reponer agua, el descenso admisible supuesto (15 cm) se supera a las {{s6_hora}}, y al cierre el nivel habría bajado {{s6_drop}} cm. En esa situación ya habría que modelar el vaso como un depósito de nivel variable.

## 11.7 Otras combinaciones y variador (S07)
Cerrar un tobogán **no** es neutro para los demás. Con P1 a velocidad fija y solo A+B abiertos, TBG-A recibe {{s7_AB_A}} L/s, por encima de su máximo. Esto se debe a que P1 sube su altura al bajar el caudal y las válvulas, ajustadas para tres ramales, ya no frenan lo suficiente.

En cambio, con un **variador** (un equipo que regula la velocidad de giro de la bomba) basta con que P1 funcione al {{s7_AB_v}} de su velocidad para resolverlo, con {{s7_AB_kw}} kW. Con los tres toboganes abiertos, el variador al {{s7_all_v}} reduce la potencia de {{s7_all_fix}} a {{s7_all_kw}} kW, manteniendo el caudal de diseño.

## 11.8 Sensores averiados (S08)
Un sensor averiado puede engañar más que no tener sensor. Si el caudalímetro FT-A se congela a las 12:30, a las 13:30 sigue marcando {{s8_ftA}} L/s cuando TBG-A recibe en realidad {{s8_real}} L/s, por debajo de su mínimo.

M1 avisa a las {{s8_t1}} con un diagnóstico «indeterminado» y, a las {{s8_t2}}, identifica «sensor congelado» en FT-A, antes de que aparezca la fuga. Un retraso de 5 minutos en la transmisión retrasa la detección {{s8_lat}} minutos. En consecuencia, cuando un sensor esencial deja de ser fiable, la salida del motor de decisión pasa a «{{s8_dec}}».

# 12. Calibración, verificación, incertidumbre y sensibilidad

**Verificación del código.** Verificar consiste en comprobar que el programa calcula lo que pretendemos que calcule. Además de la comprobación a mano del apartado 8, las {{n_tests}} pruebas automáticas de `tests/` verifican, entre otras cosas:
- las conversiones de unidades, la continuidad y la ecuación de la energía;
- que la bomba trabaja sobre su curva y que la fuga sigue la ley del orificio;
- que no aparece el «agua mágica»;
- que cada escenario empieza desde cero;
- que los resultados no cambian entre versiones del programa (prueba de regresión).

**Integración continua: el sistema probado en otra máquina.** Que un programa funcione en el ordenador de quien lo ha hecho no garantiza que funcione en otro, ya que puede depender, sin saberlo, de algo instalado solo allí. Para descartarlo, el repositorio incluye un flujo de **integración continua** (`.github/workflows/ci.yml`): cada vez que se sube un cambio a GitHub, un servidor de GitHub, con Ubuntu Linux y procesador x86-64 (es decir, otro ordenador, otro sistema operativo y otra arquitectura que nuestro Mac), descarga el proyecto y lo prueba desde cero en tres trabajos:
- **pruebas:** instala las dependencias con sus versiones exactas y ejecuta las {{n_tests}} pruebas automáticas;
- **sistema de extremo a extremo:** arranca la planta simulada, el bróker MQTT y el gemelo, comprueba la seguridad del bróker (7 de 7 comprobaciones), ejecuta los 7 casos de extremo a extremo (desde la avería en la planta hasta la orden del operador) y prueba la copia de seguridad y su restauración;
- **imagen Docker:** construye el contenedor y levanta el sistema completo con Docker Compose.

La primera ejecución, el 08/12/2026, superó los tres trabajos a la primera, y lo mismo ocurre en cada cambio posterior. Los resultados se pueden consultar en la pestaña *Actions* del repositorio, y su registro está en `docs/evidencias/ci_github.txt`.

**Calibración: demostración del método.** Calibrar consiste en ajustar los parámetros inciertos del modelo para que reproduzca las medidas. Como no tenemos medidas reales, hemos creado una «verdad virtual» con valores que el calibrador desconoce:
- una rugosidad de 0,035 mm;
- un factor de altura de 0,962;
- una presión de tobera de 1,7 m;
- un prefiltro 1,5 veces más sucio de lo que el modelo cree.

A partir de medidas sintéticas en tres configuraciones, probamos sistemáticamente combinaciones de valores (búsqueda por rejilla). El resultado es instructivo:
- el factor de altura ({{cal_hf}}) queda bien identificado;
- la presión de tobera ({{cal_pn}} m) queda cerca del valor verdadero;
- la rugosidad ({{cal_eps}} mm, con un intervalo compatible de {{cal_eps_i}} mm) **no se puede identificar** con estos sensores, porque apenas influye en lo que miden.

El error típico (RMSE, la raíz del error cuadrático medio) de FT-TOT baja de {{cal_rmse0}} a {{cal_rmse1}} L/s.

Lo más importante, sin embargo, es otra cifra: **sin calibrar, M1 estaría en alarma el {{cal_al0}} % de una jornada sin fallos**. Calibrado, ese porcentaje baja al {{cal_al1}} %, y con una corrección de sesgo basada en una jornada de puesta en marcha, al {{cal_al2}} %. La decisión con P2 no cambia ({{cal_n0}} → {{cal_n1}} opciones admisibles).

Además, en el gemelo en vivo repetimos la calibración con los datos que llegan de la planta simulada por MQTT, y la validamos en configuraciones que no se usaron para ajustarla; el detalle está en la ficha M-HID de la Documentación técnica.

**Análisis de sensibilidad.** Para saber qué hipótesis podrían cambiar las conclusiones, variamos un parámetro cada vez y observamos el efecto:

| Parámetro | Valor | Q A base | Q B base | Q C base | Mejor opción con P2 | Nº admisibles con P2 |
|---|---|---|---|---|---|---|
{{tabla_sens}}

Ninguna de las variaciones probadas cambia la opción recomendada con P2. Sí cambian, en cambio, el margen y el número de opciones admisibles, sobre todo con la presión de tobera y la altura real de P2. De ahí se deduce qué **datos merecería más la pena medir**: la presión que necesitan las toberas, la curva real de P2 y el caudal de cada ramal.

# 13. Seguridad, AMFE y decisiones que no autorizamos

Para analizar los riesgos utilizamos un **AMFE** (análisis modal de fallos y efectos), una técnica que recorre sistemáticamente cada forma en que algo puede fallar. Está en `engineering/AMFE_RIESGOS.md` y cubre diez modos de fallo. Para cada uno se indican la causa, la variable en la que se notaría, el efecto físico con su evidencia, cómo se detecta, cómo se mitiga y sus límites. Su escala de prioridad es **académica**: sirve para ordenar los riesgos, no para certificar nada.

A partir de él definimos unos **enclavamientos conceptuales**, es decir, reglas que bloquean decisiones peligrosas:
- si no hay medidas fiables de caudal por ramal o de presión de colector, se recomienda parar y revisar;
- si ninguna opción es admisible, se recomienda parar;
- ante una avería de bomba, se lanza automáticamente el estudio de contingencia;
- en la calidad del agua, el sistema solo alerta, y la decisión es siempre humana.

**Lo que el sistema no decide nunca:** abrir una atracción, declarar apta el agua, aprobar una instalación o actuar sobre los equipos sin la confirmación de una persona. Tampoco calcula fenómenos que quedan fuera de su alcance: los golpes de ariete (transitorios de presión), la succión en las rejillas o el comportamiento del usuario dentro del canal.

# 14. Impacto empresarial y análisis económico

**La temporada como referencia** ({{dias}} días, supuesto): el bombeo consume {{e_temp}} kWh ({{c_temp}} € a {{precio_e}} €/kWh) y hay que reponer {{a_temp}} m³ netos de agua (unos {{ca_temp}} € a {{precio_a}} €/m³). Los costes de inversión (CAPEX) son **hipótesis de orden de magnitud**, ya que no disponemos de ofertas reales.

| Alternativa | Inversión supuesta [€] | Efecto medido | Valoración |
|---|---|---|---|
| A · Situación actual + plan de parada | 0 | Día de fallo de P1: disponibilidad {{s9_dispA}} % (2 de 3 toboganes) | Referencia |
| B · Reserva igual a P1 | {{capB}} | Día de fallo: {{s9_dispB}} % | {{cB1}}-{{cB2}} € por hora·tobogán recuperada, con 3 días de fallo por temporada durante 10 años |
| C · Ramal B en DN200 | {{capC}} | P2 sigue sin poder abrir los tres toboganes | **Descartada**: el cuello de botella es la curva de P2, no la tubería |
| D · Variador en P1 | {{capD}} | −{{s9_kwh}} kWh/temporada ({{s9_eur}} €); además resuelve el exceso de caudal al cerrar ramales | VAN a 10 años al 6 %: {{vanD1}} a {{vanD2}} €; retorno simple de {{pbD1}}-{{pbD2}} años |
| E · Sensores por ramal | {{capE}} | F1 de M1 de {{m1_min}} a {{m1_f1}}; diagnóstico del {{m1_diag_min}} % al {{m1_diag}} % | Beneficio en diagnóstico, no cuantificado en euros |

El **VAN** (valor actual neto) suma los ahorros futuros descontados y les resta la inversión. Si es negativo, como ocurre con el variador, la inversión no se recupera con el ahorro energético en el plazo considerado.

Por último, insistimos en un principio: la seguridad es una **restricción**, no una moneda de cambio. Ninguna alternativa se valora por ahorrar a costa de abrir un tobogán fuera de su rango seguro. Asimismo, no convertimos las horas de tobogán en ingresos, ya que no tenemos un modelo de demanda de visitantes que lo justifique.

# 15. Discusión: qué aprendimos y qué falló

**Qué funciona.** El modelo es trazable y verificable, y los escenarios explican las causas con cifras. El motor de decisión rechaza las opciones inviables y justifica sus elecciones. M1 supera claramente a los umbrales fijos y, además, la escena 3D muestra exactamente lo mismo que calcula EPANET.

**Qué falló durante el trabajo y cómo lo corregimos** (el registro completo está en `docs/REGISTRO_EJECUCION.md`):
- entraba agua por las toberas con las bombas paradas;
- los eventos programados a las 00:00 no se ejecutaban en los cálculos instantáneos, de modo que las fugas no aparecían y M1 parecía «no detectar» fugas;
- la orden de abrir la bomba restablecía la velocidad del variador;
- una primera calibración salía «perfecta» porque usaba el mismo modelo para generar los datos y para ajustarlos;
- algunos textos afirmaban qué tobogán fallaba sin comprobarlo.

La lección que extraemos es clara: **cada fallo provocado debe comprobarse contra su efecto físico esperado**, ya que un resultado demasiado bueno suele esconder un error.

**Qué no sabemos.** La presión real que necesitan las toberas, la curva actual de las bombas, las pérdidas de agua reales, los precios de las mejoras y el contenido de las normas EN/UNE de pago.

**Del modelo al gemelo: tres datos que habría que medir** para que la decisión de respaldo se apoyara en la instalación real:
1. **Caudal por ramal.** Un caudalímetro electromagnético en cada tubería vertical, leyendo cada segundo y agregado a 1 minuto. Si falta o llega mal, no se puede comprobar el rango seguro, y por eso el sistema ya recomienda parar.
2. **Presión de aspiración y de colector.** Transmisores en J-ASP y J-HDR, leyendo cada segundo. Sin ellos no se puede estimar el desgaste de la bomba ni la suciedad del filtro.
3. **Potencia eléctrica de P1 y P2.** Un analizador de red, cada minuto. Si se equivoca, el ahorro del variador y el rendimiento se quedan sin base.

**La cifra en la que menos confiamos** es la presión de 1,5 m en la tobera, una hipótesis de clase C sin ficha técnica que la respalde, ya que de ella dependen los caudales exactos y el margen de cada opción.

# 16. Conclusión y decisión

**Respuesta: «sí, con condiciones».** El sistema sirve para anticipar fallos y para decidir el respaldo de la zona de toboganes, siempre que se cumplan estas condiciones:

1. **Antes de usarlo en una instalación real:**
   - medir la presión necesaria en las toberas y la curva real de P2;
   - instalar caudalímetros por ramal y transmisores de presión;
   - calibrar el modelo con tres configuraciones estables;
   - fijar el umbral de M1 con una semana de funcionamiento normal, ya que sin ello M1 daría falsas alarmas el {{cal_al0}} % del tiempo.
2. **Si P1 falla:** arrancar P2 en 15 minutos como máximo, abrir solo {{s3_best}} con los ajustes de válvulas calculados (o la combinación que el motor recomiende con los datos medidos) y cerrar TBG-C. Nunca mantener los tres abiertos.
3. **Si aparece una fuga en un ramal:** cerrar su válvula de seccionamiento en 15 minutos como máximo. Con el ramal A aislado, operar B+C solo con reequilibrado o con variador, puesto que sin ello TBG-C se queda sin margen respecto a su máximo.
4. **Si un sensor esencial falla o se congela:** parar y revisar.
5. **Nunca** abrir una atracción sin el control de rutina del agua (RD 742/2013, anexo III) y sin la verificación de personal competente.

**Qué haríamos primero si solo pudiéramos hacer una cosa:** instalar los caudalímetros por ramal (alternativa E), ya que sin ellos no se puede verificar ninguna recomendación y el diagnóstico cae del {{m1_diag}} % al {{m1_diag_min}} %. En segundo lugar, una reserva igual a P1 (alternativa B), si su coste real confirma el orden de magnitud supuesto. Por último, el variador (alternativa D) no se justifica solo por el ahorro de energía con nuestros supuestos. Sin embargo, sí tendría sentido si se quisiera operar con menos toboganes sin necesidad de reajustar las válvulas.

# 17. Referencias (APA 7) y reproducibilidad

{{referencias}}

**Reproducibilidad.** Cualquier persona puede repetir todos los resultados de esta memoria con estos pasos, empezando por descargar el repositorio:

```bash
git clone {{repo_url}}.git && cd AquaTwin-Sentinel
python -m venv .venv && .venv/bin/pip install -r requirements.lock && .venv/bin/pip install -e .
python scripts/run_validation.py      # regenera el modelo, los escenarios, la IA y los análisis
python -m pytest                      # ejecuta las {{n_tests}} pruebas automáticas
python reports/build_reports.py       # regenera estos PDF
./scripts/arrancar_todo.sh            # pone en marcha el gemelo en vivo en http://127.0.0.1:8765
```

# 18. Declaración de uso de IA y reparto de tareas

Hemos utilizado **Claude Code (Anthropic, modelo Claude Opus 5.5)** como asistente durante todo el proyecto. Siguiendo nuestras instrucciones, la herramienta generó la mayor parte del código, de la documentación y de la presentación, y ejecutó las simulaciones y las pruebas.

Por nuestra parte:
- definimos el problema, los usuarios y el encargo;
- tomamos las decisiones del proyecto;
- revisamos los resultados;
- utilizamos la herramienta para entender el código, la interfaz y los conceptos, y para resolver las dudas que nos surgían;
- comprobamos el funcionamiento en nuestro equipo.

Todas las cifras proceden de simulaciones reproducibles del repositorio. Asimismo, la IA no ha sustituido la medición en campo, la lectura de normas de pago ni la revisión profesional. El detalle figura en la Declaración de uso de IA que acompaña a esta memoria.

**Reparto de tareas.** Hemos trabajado la mayor parte del proyecto de forma conjunta, aunque cada bloque tuvo un responsable principal y fue revisado y validado por el otro integrante:
- **Alejandro Varela García:** concepto de operación, modelo EPANET, calibración y validación de los modelos, motor de decisión, AquaBot y documentación técnica.
- **Nicolás Bentosinos Bouchot:** requisitos, normativa, escenarios, gemelo en vivo (planta simulada, MQTT y calidad del dato), detección e IA, interfaz, despliegue y pruebas, y economía.
