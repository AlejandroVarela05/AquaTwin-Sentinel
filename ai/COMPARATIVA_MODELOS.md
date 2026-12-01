# Comparativa de modelos de detección y diagnóstico

Fuente de todas las cifras: `ai/experiments/resultados_ia.json` (3 réplicas; por réplica 150 episodios de entrenamiento, 100 de prueba y 50 de prueba «fuera de rango»; una jornada por episodio, 540 muestras de 1 min). Datos **sintéticos**: estados de EPANET + modelo de error de sensores. La división es **por episodio** con semillas disjuntas (test `test_ia_division_por_episodio_sin_fuga_de_informacion`).

## Qué compara cada método
| Modelo | Qué hace | Por qué lo elegimos | Por qué no otra cosa |
|---|---|---|---|
| **M0 umbrales** | Ventana de caudal de cada tobogán + desviación > 10 % del caudal total o > 1,5 m de presión del colector respecto a la puesta en marcha; persistencia 3 min | Es lo que haría un SCADA sencillo: referencia honesta | — |
| **M1 residuos físicos** | r = (medida − EPANET)/σ por sensor; EWMA (λ = 0,1); umbral fijado con episodios normales de entrenamiento (cuantil 99,9 % × 1,05); test de sensor congelado; diagnóstico por similitud con firmas de fallo simuladas en EPANET o «sesgo de un sensor» si solo uno se desvía | Usa el conocimiento físico; es el «residuo como detector» de la sesión S10 | CUSUM daría resultados parecidos; no lo añadimos para no multiplicar variantes sin aportar evidencia |
| **M2 bosque aleatorio** | Clasificador supervisado (150 árboles) sobre medias y desviaciones móviles de 10 min y balance de masa FT-TOT − ΣFT-x; alarma si P(normal) < 0,2 durante 5 min (fijado a priori) | Interpretable (importancias), suficiente para ~100 episodios | Redes neuronales/LSTM: sin datos para justificarlas |
| **M2b Isolation Forest** | No supervisado, entrenado con jornadas normales | Referencia sin etiquetas | — |

## Resultados (prueba, sensores completos, media ± desviación entre 3 réplicas)
| Modelo | F1 | Precisión | Recall | Falsas alarmas /100 h | Fallos no detectados | Retardo mediano | Acierto de diagnóstico |
|---|---|---|---|---|---|---|---|
| M0 | 0,414 ± 0,050 | 1,000 | 0,262 | 0,00 | 61,1 % | 2,7 min | — |
| **M1** | **0,975 ± 0,004** | 1,000 | 0,951 | 0,07 | 1,4 % | 1,5 min | **94,5 %** |
| M2 | 0,893 ± 0,043 | 1,000 | 0,809 | 0,00 | 12,7 % | 7,6 min | 85,5 % |
| M2b | 0,025 ± 0,009 | 0,737 | 0,013 | 6,50 | 60,9 % | 3,1 min | — |

**Configuración mínima de sensores** (FT-TOT, PT-HDR, PT-ASP, JT-P1): M1 cae a F1 0,823 y diagnóstico 72,4 %; M2 a 0,765. Sin caudalímetros por ramal no se distingue bien un fallo de sensor (recall de sesgo de sensor 33 % y de sensor congelado 25 %, réplica 0) ni se localiza la fuga por balance de masa. **Esta es la prueba diferenciadora de sensores**: los caudalímetros de ramal valen su coste en diagnóstico, no tanto en detección de fallos de proceso.

**Ruido ×2 y ×3:** M1 F1 0,958 y 0,947 (falsas alarmas 0,20/100 h); M2 0,867 y 0,847. M0 apenas cambia (0,40) porque ya detecta poco.

**Prueba fuera de rango** (degradaciones más fuertes y fugas o sesgos más pequeños que en entrenamiento): M1 0,987 (diagnóstico 97,2 %), M2 0,824 (80,2 %), M0 0,416.

## Por qué gana M1, cuánto y qué pierde
- Gana porque conoce el estado esperado de **esa** configuración de bombas y válvulas: detecta desviaciones de décimas de metro que M0 deja pasar y no necesita haber visto el fallo.
- Pierde (y aquí está el riesgo): **depende de que el modelo esté calibrado**. En la calibración sintética, con el modelo sin calibrar M1 estaría en alarma el 99,7 % de una jornada sin fallos; tras calibrar y corregir sesgos con una jornada de puesta en marcha, el 0 %. En nuestros datos el generador y el detector comparten modelo, así que su ventaja es **optimista**.
- M2 no sabe física: aprende patrones de las lecturas brutas y depende de haber visto fallos parecidos. Sus variables más importantes son el balance de masa (0,18) y PT-ASP (0,14).
- Detectar deterioro no equivale a **predecir el día de rotura**: en S01 M1 avisa el día 2 de una degradación lineal hipotética; el día real dependería del mecanismo de desgaste.

## Qué falla todavía
- Sesgos de sensor pequeños (2-4 %) y sensores congelados con la configuración mínima.
- Episodios de dos toboganes: M2 los confunde más que M1 porque no recibe la configuración.
- ROC-AUC/PR-AUC no se reportan: las alarmas son decisiones con persistencia, no puntuaciones calibradas comparables.
