# Informe de decisiones operativas y de inversión {: .nobreak }

> Recomendaciones de un prototipo académico calculadas con EPANET 2.2.0 (libepanet de WNTR 1.5.0). El sistema propone, pero no actúa por su cuenta sobre los equipos ni autoriza la apertura de atracciones: esa decisión corresponde siempre a personal competente.

**Repositorio en GitHub:** [https://github.com/AlejandroVarela05/AquaTwin-Sentinel](https://github.com/AlejandroVarela05/AquaTwin-Sentinel)

Este informe recoge, de forma breve, qué hacer en cada situación y por qué. Cada decisión se apoya en un escenario simulado con EPANET, el programa de cálculo de redes de agua que utilizamos como motor físico.

## 1. Contingencia: avería de la bomba principal P1 (S03)
Cuando falla P1 solo queda la bomba de reserva P2, que es más pequeña. Para saber qué se puede mantener abierto, el motor de decisión evaluó 14 opciones con EPANET, de las que 3 combinaciones de dos toboganes son admisibles, es decir, dejan cada tobogán dentro de su rango de caudal seguro y con margen. En cambio, ningún reparto con P2 permite abrir los tres.

| Abiertos | Reequilibrado | Q A [L/s] | Q B [L/s] | Q C [L/s] | P [kW] | Admisible | Motivo |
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

**Decisión:** arrancar P2 y abrir A+B con los ajustes de válvulas calculados (reequilibrado), y cerrar TBG-C. Así, la disponibilidad de la jornada es del 77,8 %, frente al 38,9 % de mantener los tres abiertos, una opción que además deja los toboganes con agua insuficiente.

## 2. Fuga en el ramal A (S04)
Una fuga no solo afecta a su ramal. Al contrario, baja la presión de todo el sistema y, en consecuencia, el caudal de los tres toboganes. Por eso hay que actuar rápido.

**Decisión:** cerrar la válvula de seccionamiento VS-A en 15 minutos como máximo. Con ello, B y C quedan en 29,9 y 54,7 L/s. Después, operar con B+C y P2 reequilibrada (15,5 kW). Si no se aísla, se pierden 542 m³ de agua y se acumulan 6,50 horas·tobogán fuera del rango seguro.

## 3. Sensor esencial averiado (S08)
Un sensor que falla puede engañar más que no tener sensor. En la simulación, un caudalímetro congelado ocultó que TBG-A recibía 22,28 L/s, mientras seguía marcando 28,42 L/s.

**Decisión:** el motor de decisión responde «PARADA / REVISIÓN POR PERSONAL COMPETENTE». Sin datos fiables no se puede comprobar que los toboganes estén dentro de su rango, y por tanto no se recomienda operar.

## 4. Inversiones (costes de inversión supuestos)

| Alternativa | Inversión [€] | Resultado | Recomendación |
|---|---|---|---|
| E · Caudalímetros y transmisores por ramal | 9.000-18.000 | Acierto de diagnóstico de M1 del 72,4 % al 94,5 % | **1.ª** |
| B · Reserva igual a P1 | 9.000-16.000 | Disponibilidad del día de fallo del 77,8 % al 97,2 % | 2.ª, si las ofertas lo confirman |
| D · Variador en P1 | 3.500-7.000 | −2.771 kWh/temporada; VAN de -173 a -3.673 € | Solo si se quiere operar con menos toboganes sin reajustar válvulas |
| C · Ramal B en DN200 | 14.000-26.000 | No permite a P2 abrir los tres toboganes | Descartada |

La primera inversión son los sensores por ramal, ya que sin ellos no se puede verificar ninguna recomendación. Por otro lado, el variador ahorra energía, pero su VAN (valor actual neto: ahorros futuros descontados menos la inversión) es negativo con nuestros supuestos, de modo que no se justifica solo por el ahorro.

## 5. Sensibilidad: ¿son robustas estas decisiones?
Para comprobarlo, variamos una a una las hipótesis más inciertas dentro de rangos amplios:

- la rugosidad de las tuberías, entre 0,0015 y 0,10 mm;
- la altura de P1 y la de P2, ±5 % cada una;
- la presión de las toberas, entre 0,5 y 3 m;
- el rango de TBG-C, de ±10 % a ±20 %.

La opción recomendada con P2 no cambia en ningún caso; lo que sí cambia es el margen de seguridad. Precisamente por eso exigimos siempre un 5 % de margen dentro del rango de cada tobogán.
