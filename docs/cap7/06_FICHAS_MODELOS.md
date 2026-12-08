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

| Modelo | Datos de calibración | Datos de validación | ¿Son reales? |
|---|---|---|---|
| M-BOMBA | Catálogo Lowara, rodetes /450 y /300 | Catálogo Lowara, rodete /370 (no usado en el ajuste) | **Sí: datos publicados por el fabricante** (clase A). No son medidas de nuestra instalación, que es ficticia |
| M-HID | 3 configuraciones medidas en la planta simulada a través de MQTT | 4 configuraciones distintas de la misma planta | **No:** planta simulada (sintética), con parámetros ocultos distintos de los del gemelo |
| M-DIAG / M1 | Episodios sintéticos de entrenamiento | Episodios generados con otras semillas aleatorias + fallos provocados en la planta | **No** (sintéticos) |

---

## 6.1 Ficha M-BOMBA · curva altura-caudal por semejanza

**Para qué sirve.** Representa matemáticamente la curva de una bomba, es decir, cuánta altura da según el caudal que impulsa. En una bomba centrífuga, la curva depende del diámetro del **rodete**, la rueda con álabes que impulsa el agua: un fabricante ofrece el mismo cuerpo de bomba con varios rodetes, y uno más grande da más altura. Por eso el modelo usa **leyes de semejanza**, reglas físicas que permiten estimar la curva de un rodete a partir de la de otro.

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

![Fig. 5](../../results/validacion_modelos/m_bomba_validacion.png)

*Fig. 5. Validación de M-BOMBA con datos del fabricante: los puntos son el catálogo y las líneas, el modelo. El rodete de validación no se usó para ajustar. Fuente: catálogo Lowara e-NSC, pág. 43; elaboración propia.*

---

## 6.2 Ficha M-HID · modelo hidráulico de la zona (EPANET 2.2)

**Para qué sirve.** Es el modelo central del gemelo. Dada una configuración (qué bombas funcionan y qué válvulas están abiertas), calcula los caudales y las presiones que *deberían* medirse. Si la realidad se separa de lo que calcula, algo está pasando.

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

![Fig. 6](../../results/validacion_modelos/m_hid_validacion.png)

*Fig. 6. Validación de M-HID en configuraciones que no se usaron para calibrar: cuanto más cerca de la diagonal, mejor. Fuente: campaña de calibración con datos de la planta simulada.*

---

## 6.3 Ficha M-DIAG · detección y diagnóstico en vivo (ligado al AMFE)

**Para qué sirve.** Decide, a partir de las medidas y del modelo, si hay un fallo y de qué tipo, y lo relaciona con los modos de fallo identificados en el análisis de riesgos (AMFE).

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
