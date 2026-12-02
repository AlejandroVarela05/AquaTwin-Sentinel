# AquaTwin Sentinel · Resumen ejecutivo {: .nobreak }

**Pregunta.** ¿Puede un gemelo digital anticipar fallos del agua de la zona de tres toboganes, mantener el máximo servicio admisible y elegir mejoras con cifras? **Respuesta: sí, con condiciones.** Prototipo académico de un parque ficticio en Galicia; Alejandro Varela García y Nicolás Bentosinos Bouchot; {{motor}}; generado el {{fecha}}.

| Escenario (results/) | Cifra principal | Criterios del caso |
|---|---|---|
| S00 caso base | P1 {{qP1}} L/s · {{hP1}} m · {{pelP1}} kW; toboganes {{qA}} / {{qB}} / {{qC}} L/s; {{e0}} kWh/día | Cumple |
| S02 avería de P1 sin respuesta | Caudal 0 en los tres toboganes; disponibilidad {{s2_disp}} % | No cumple (parar) |
| S03 respaldo con P2 | Mejor opción {{s3_best}} reequilibrada, {{s3_kw}} kW; disponibilidad {{s3_disp}} % (ingenua {{s3_nv_disp}} %, {{s3_nv_fuera}} h·tobogán con caudal insuficiente) | Cumple con dos toboganes |
| S04 rotura de 20 cm² en el ramal A | Fuga {{s4_qf}} L/s; aislando VS-A: B {{s4_qB2}} y C {{s4_qC2}} L/s; sin aislar {{s4_vol}} m³ perdidos | Cumple B y C tras aislar |
| S01 degradación de P1 | Fallo funcional día {{d_func}}; detección M1 día {{d_m1}}, M0 día {{d_m0}} | — |
| IA (sintético, 3 réplicas) | F1: M1 {{m1_f1}}, M2 {{m2_f1}}, M0 {{m0_f1}}; diagnóstico M1 {{m1_diag}} % | — |
| S06 agua | Recirculado {{recirc}} m³/día; pérdidas netas {{perd}} m³/día | — |
| S09 mejoras | Reserva igual: disponibilidad del día de fallo {{s9_dispA}} % → {{s9_dispB}} %; variador: −{{s9_kwh}} kWh/temporada, VAN {{vanD1}} a {{vanD2}} € | — |

**Condiciones:** medir presión de toberas y curva de P2 y calibrar antes de usarlo en una instalación real; ante fallo de P1 abrir solo {{s3_best}} con P2 reequilibrada; ante fuga, aislar el ramal en ≤ 15 min; con un sensor esencial averiado, parar y revisar; nunca abrir sin control de rutina del agua (RD 742/2013) y verificación de personal competente. **Primera inversión:** caudalímetros por ramal; después, reserva igual a P1 si las ofertas confirman {{capB}} €.

**Límites:** datos de sensores y calibración sintéticos; toboganes «tipo» con fichas de dos fabricantes; normas EN/UNE no leídas; CAPEX hipotético. «Cumple criterios del caso» no es una autorización.
