# Informe de decisiones operativas y de inversión {: .nobreak }

> Recomendaciones de un prototipo académico ({{motor}}). El sistema no actúa sobre equipos y no autoriza la apertura de atracciones.

## 1. Contingencia: avería de P1 (S03)
El motor evaluó {{s3_nopt}} opciones con EPANET, de las que {{s3_nadm2}} combinaciones de dos toboganes son admisibles. Ningún reparto con P2 permite abrir los tres toboganes.

| Abiertos | Reequilibrado | Q A [L/s] | Q B [L/s] | Q C [L/s] | P [kW] | Admisible | Motivo |
|---|---|---|---|---|---|---|---|
{{tabla_s03}}

**Decisión:** arrancar P2 y abrir {{s3_best}} con las consignas de reequilibrado calculadas; cerrar TBG-C. Disponibilidad de la jornada {{s3_disp}} %, frente a {{s3_nv_disp}} % de mantener los tres abiertos.

## 2. Fuga en el ramal A (S04)
Aislar VS-A en ≤ 15 min: B y C quedan en {{s4_qB2}} y {{s4_qC2}} L/s; después, operar con {{s4_rec}} y {{s4_rec_p}} reequilibrada ({{s4_rec_kw}} kW). Sin aislar: {{s4_vol}} m³ perdidos y {{s4_fuera}} h·tobogán fuera de ventana.

## 3. Sensor esencial averiado (S08)
Salida del motor: «{{s8_dec}}». Un caudalímetro congelado ocultó que TBG-A recibía {{s8_real}} L/s (leía {{s8_ftA}}).

## 4. Inversiones (CAPEX hipotético)

| Alternativa | CAPEX [€] | Resultado | Recomendación |
|---|---|---|---|
| E · Caudalímetros y transmisores por ramal | {{capE}} | Diagnóstico M1 {{m1_diag_min}} % → {{m1_diag}} % | **1.ª** |
| B · Reserva igual a P1 | {{capB}} | Disponibilidad del día de fallo {{s9_dispA}} % → {{s9_dispB}} % | 2.ª, si las ofertas lo confirman |
| D · Variador en P1 | {{capD}} | −{{s9_kwh}} kWh/temporada; VAN {{vanD1}} a {{vanD2}} € | Solo si se quiere operar con menos toboganes sin reequilibrar |
| C · Ramal B en DN200 | {{capC}} | No permite a P2 abrir los tres | Descartada |

## 5. Sensibilidad
La opción recomendada con P2 no cambia con rugosidad (0,0015-0,10 mm), altura de P1 (±5 %), altura de P2 (±5 %), presión de tobera (0,5-3 m) ni ventana de TBG-C (±10-20 %). Lo que cambia es el margen: por eso exigimos un 5 % de margen dentro de cada ventana.
