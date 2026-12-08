# Informe de decisiones operativas y de inversión {: .nobreak }

> Recomendaciones de un prototipo académico calculadas con {{motor}}. El sistema propone, pero no actúa por su cuenta sobre los equipos ni autoriza la apertura de atracciones: esa decisión corresponde siempre a personal competente.

**Repositorio en GitHub:** [{{repo_url}}]({{repo_url}})

Este informe recoge, de forma breve, qué hacer en cada situación y por qué. Cada decisión se apoya en un escenario simulado con EPANET, el programa de cálculo de redes de agua que utilizamos como motor físico.

## 1. Contingencia: avería de la bomba principal P1 (S03)
Cuando falla P1 solo queda la bomba de reserva P2, que es más pequeña. Para saber qué se puede mantener abierto, el motor de decisión evaluó {{s3_nopt}} opciones con EPANET, de las que {{s3_nadm2}} combinaciones de dos toboganes son admisibles, es decir, dejan cada tobogán dentro de su rango de caudal seguro y con margen. En cambio, ningún reparto con P2 permite abrir los tres.

| Abiertos | Reequilibrado | Q A [L/s] | Q B [L/s] | Q C [L/s] | P [kW] | Admisible | Motivo |
|---|---|---|---|---|---|---|---|
{{tabla_s03}}

**Decisión:** arrancar P2 y abrir {{s3_best}} con los ajustes de válvulas calculados (reequilibrado), y cerrar TBG-C. Así, la disponibilidad de la jornada es del {{s3_disp}} %, frente al {{s3_nv_disp}} % de mantener los tres abiertos, una opción que además deja los toboganes con agua insuficiente.

## 2. Fuga en el ramal A (S04)
Una fuga no solo afecta a su ramal. Al contrario, baja la presión de todo el sistema y, en consecuencia, el caudal de los tres toboganes. Por eso hay que actuar rápido.

**Decisión:** cerrar la válvula de seccionamiento VS-A en 15 minutos como máximo. Con ello, B y C quedan en {{s4_qB2}} y {{s4_qC2}} L/s. Después, operar con {{s4_rec}} y {{s4_rec_p}} reequilibrada ({{s4_rec_kw}} kW). Si no se aísla, se pierden {{s4_vol}} m³ de agua y se acumulan {{s4_fuera}} horas·tobogán fuera del rango seguro.

## 3. Sensor esencial averiado (S08)
Un sensor que falla puede engañar más que no tener sensor. En la simulación, un caudalímetro congelado ocultó que TBG-A recibía {{s8_real}} L/s, mientras seguía marcando {{s8_ftA}} L/s.

**Decisión:** el motor de decisión responde «{{s8_dec}}». Sin datos fiables no se puede comprobar que los toboganes estén dentro de su rango, y por tanto no se recomienda operar.

## 4. Inversiones (costes de inversión supuestos)

| Alternativa | Inversión [€] | Resultado | Recomendación |
|---|---|---|---|
| E · Caudalímetros y transmisores por ramal | {{capE}} | Acierto de diagnóstico de M1 del {{m1_diag_min}} % al {{m1_diag}} % | **1.ª** |
| B · Reserva igual a P1 | {{capB}} | Disponibilidad del día de fallo del {{s9_dispA}} % al {{s9_dispB}} % | 2.ª, si las ofertas lo confirman |
| D · Variador en P1 | {{capD}} | −{{s9_kwh}} kWh/temporada; VAN de {{vanD1}} a {{vanD2}} € | Solo si se quiere operar con menos toboganes sin reajustar válvulas |
| C · Ramal B en DN200 | {{capC}} | No permite a P2 abrir los tres toboganes | Descartada |

La primera inversión son los sensores por ramal, ya que sin ellos no se puede verificar ninguna recomendación. Por otro lado, el variador ahorra energía, pero su VAN (valor actual neto: ahorros futuros descontados menos la inversión) es negativo con nuestros supuestos, de modo que no se justifica solo por el ahorro.

## 5. Sensibilidad: ¿son robustas estas decisiones?
Para comprobarlo, variamos una a una las hipótesis más inciertas dentro de rangos amplios:
- la rugosidad de las tuberías, entre 0,0015 y 0,10 mm;
- la altura de P1 y la de P2, ±5 % cada una;
- la presión de las toberas, entre 0,5 y 3 m;
- el rango de TBG-C, de ±10 % a ±20 %.

La opción recomendada con P2 no cambia en ningún caso; lo que sí cambia es el margen de seguridad. Precisamente por eso exigimos siempre un 5 % de margen dentro del rango de cada tobogán.
