# Informe de decisiones operativas y de inversión {: .nobreak }

> Recomendaciones de un prototipo académico (EPANET 2.2.0 (libepanet de WNTR 1.5.0)). El sistema no actúa sobre equipos y no autoriza la apertura de atracciones.

## 1. Contingencia: avería de P1 (S03)
El motor evaluó 14 opciones con EPANET, de las que 3 combinaciones de dos toboganes son admisibles. Ningún reparto con P2 permite abrir los tres toboganes.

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

**Decisión:** arrancar P2 y abrir A+B con las consignas de reequilibrado calculadas; cerrar TBG-C. Disponibilidad de la jornada 77,8 %, frente a 38,9 % de mantener los tres abiertos.

## 2. Fuga en el ramal A (S04)
Aislar VS-A en ≤ 15 min: B y C quedan en 29,9 y 54,7 L/s; después, operar con B+C y P2 reequilibrada (15,5 kW). Sin aislar: 542 m³ perdidos y 6,50 h·tobogán fuera de ventana.

## 3. Sensor esencial averiado (S08)
Salida del motor: «PARADA / REVISIÓN POR PERSONAL COMPETENTE». Un caudalímetro congelado ocultó que TBG-A recibía 22,28 L/s (leía 28,42).

## 4. Inversiones (CAPEX hipotético)

| Alternativa | CAPEX [€] | Resultado | Recomendación |
|---|---|---|---|
| E · Caudalímetros y transmisores por ramal | 9.000-18.000 | Diagnóstico M1 72,4 % → 94,5 % | **1.ª** |
| B · Reserva igual a P1 | 9.000-16.000 | Disponibilidad del día de fallo 77,8 % → 97,2 % | 2.ª, si las ofertas lo confirman |
| D · Variador en P1 | 3.500-7.000 | −2.771 kWh/temporada; VAN -173 a -3.673 € | Solo si se quiere operar con menos toboganes sin reequilibrar |
| C · Ramal B en DN200 | 14.000-26.000 | No permite a P2 abrir los tres | Descartada |

## 5. Sensibilidad
La opción recomendada con P2 no cambia con rugosidad (0,0015-0,10 mm), altura de P1 (±5 %), altura de P2 (±5 %), presión de tobera (0,5-3 m) ni ventana de TBG-C (±10-20 %). Lo que cambia es el margen: por eso exigimos un 5 % de margen dentro de cada ventana.
