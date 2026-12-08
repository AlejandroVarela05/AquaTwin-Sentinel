# Calibración con datos de una instalación real

El modelo hidráulico M-HID ya está **calibrado y validado frente al activo simulado**, a través de la cadena real de datos (API → MQTT → planta → histórico), como se explica en la ficha M-HID del documento 6 (`docs/cap7/06_FICHAS_MODELOS.md`). Lo que no existe, ya que la instalación es ficticia, es una calibración con medidas de una instalación física. Este documento recoge lo que aprendimos de la calibración y qué campaña de medida haría falta para repetirla en una instalación real.

Como paso previo, también hicimos una **demostración metodológica** con «verdad virtual» (`results/analisis/calibracion_sintetica.json` y `model/demo_calibracion_sintetica.inp`, cuyo título lo advierte), que no debe presentarse como validación externa.

## Qué aprendimos de la demostración
- Con medidas en tres configuraciones (A+B+C, A+C, B+C) se identifica bien el **factor de altura de la bomba** (0,960 frente a 0,962 real) y razonablemente la **presión de tobera** (1,8 frente a 1,7 m); la **rugosidad no es identificable** (intervalo 0,0015-0,02 mm frente a 0,035 real): en tuberías de plástico cortas pesa poco y queda enmascarada por otros errores (aquí, un prefiltro 1,5 veces más sucio que no estaba en el modelo).
- El error RMSE de FT-TOT baja de 3,15 a 0,10 L/s al calibrar.
- **Sin calibrar, M1 estaría en alarma el 99,7 % de la jornada**; calibrado, el 52,6 % (error estructural); con una corrección de sesgo de una jornada de puesta en marcha, el 0 %.
- La decisión con P2 (A+B) no cambia; el número de opciones admisibles pasa de 9 a 8.

## Campaña de medida mínima para una instalación real
| Dato | Sensor y punto | Frecuencia | Para qué | Si llega tarde o mal |
|---|---|---|---|---|
| Caudal por ramal | Caudalímetro electromagnético en cada montante (FT-A/B/C) | 1 s, agregado a 1 min | Comprobar la ventana de cada tobogán y calibrar presión de tobera | Sin él no se puede recomendar abrir: PARADA/REVISIÓN |
| Presión antes/después del colector | PT-ASP y PT-HDR | 1 s | Estimar el factor de altura de la bomba y detectar colmatación | El diagnóstico de bomba queda ciego |
| Potencia eléctrica de cada bomba | Analizador de red en el cuadro | 1 min | Rendimiento real y energía | Error en el ahorro del variador |
| Nivel del vaso | Sonda de nivel en R0 | 1 min | Balance y fugas | No se detectan pérdidas lentas |
| Reposición de red | Contador con emisor de pulsos | 15 min | Consumo neto real | Economía del agua sin base |

Protocolo propuesto: registrar 3 configuraciones estables (10 min cada una) a comienzo de temporada, ajustar factor de altura y presión de tobera, corregir sesgos de cada sensor y fijar los umbrales de M1 con una semana de funcionamiento normal.
