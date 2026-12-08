# AquaTwin Sentinel · Resumen ejecutivo {: .nobreak }

**Pregunta.** ¿Puede un gemelo digital, es decir, una réplica digital que vigila la instalación y simula qué pasaría ante cada problema, anticipar los fallos del sistema de agua de la zona de tres toboganes, mantener el máximo servicio seguro y ayudar a elegir mejoras con cifras? **Respuesta: sí, con condiciones.**

Se trata de un prototipo académico sobre un parque ficticio en Galicia, desarrollado por Alejandro Varela García y Nicolás Bentosinos Bouchot y calculado con {{motor}}. Fecha de realización: diciembre de 2026.

**Repositorio en GitHub** (código, documentación, resultados y evidencias de las pruebas): [{{repo_url}}]({{repo_url}})

| Escenario (results/) | Cifra principal | Criterios del caso |
|---|---|---|
| S00 caso base | P1 {{qP1}} L/s · {{hP1}} m · {{pelP1}} kW; toboganes {{qA}} / {{qB}} / {{qC}} L/s; {{e0}} kWh/día | Cumple |
| S02 avería de P1 sin respuesta | Caudal 0 en los tres toboganes; disponibilidad {{s2_disp}} % | No cumple (parar) |
| S03 respaldo con P2 | Mejor opción {{s3_best}} reequilibrada, {{s3_kw}} kW; disponibilidad {{s3_disp}} % (política ingenua {{s3_nv_disp}} %, con {{s3_nv_fuera}} h·tobogán de caudal insuficiente) | Cumple con dos toboganes |
| S04 rotura de 20 cm² en el ramal A | Fuga {{s4_qf}} L/s; aislando VS-A: B {{s4_qB2}} y C {{s4_qC2}} L/s; sin aislar se pierden {{s4_vol}} m³ | Cumple B y C tras aislar |
| S01 desgaste de P1 | Fallo funcional el día {{d_func}}; aviso de M1 el día {{d_m1}} y de M0 el día {{d_m0}} | — |
| IA (datos sintéticos, 3 réplicas) | Puntuación F1 (0-1): M1 {{m1_f1}}, M2 {{m2_f1}}, M0 {{m0_f1}}; acierto de diagnóstico de M1 {{m1_diag}} % | — |
| S06 agua | Recirculado {{recirc}} m³/día; pérdidas netas {{perd}} m³/día | — |
| S09 mejoras | Reserva igual: disponibilidad del día de fallo {{s9_dispA}} % → {{s9_dispB}} %; variador: −{{s9_kwh}} kWh/temporada, VAN {{vanD1}} a {{vanD2}} € | — |

**¿Por qué estas cifras importan?** La bomba de reserva no puede alimentar los tres toboganes. Por tanto, la reacción intuitiva, arrancarla y dejarlo todo abierto, deja a los tres sin un caudal seguro. El gemelo lo detecta, calcula en menos de un segundo la mejor alternativa segura y la propone al operador. Asimismo, comparar cada medida con lo que predice el modelo físico permite detectar el desgaste de la bomba semanas antes de que falle.

**Condiciones:**
- antes de usarlo en una instalación real, medir la presión de las toberas y la curva de P2, y calibrar el modelo;
- si falla P1, abrir solo {{s3_best}} con P2 y las válvulas reequilibradas;
- ante una fuga, aislar el ramal en 15 minutos como máximo;
- con un sensor esencial averiado, parar y revisar;
- nunca abrir sin el control de rutina del agua (RD 742/2013) y sin la verificación de personal competente.

**Primera inversión recomendada:** caudalímetros por ramal. Después, una reserva igual a P1, si las ofertas confirman el coste supuesto ({{capB}} €).

**Límites:**
- los datos de los sensores y de la calibración son sintéticos;
- los toboganes son de tipo genérico, con fichas de dos fabricantes;
- las normas EN/UNE de pago no se han leído;
- los costes de inversión son hipótesis.

Por todo ello, «cumple los criterios del caso» no equivale a una autorización.
