# AquaTwin Sentinel · Resumen ejecutivo {: .nobreak }

**Pregunta.** ¿Puede un gemelo digital, es decir, una réplica digital que vigila la instalación y simula qué pasaría ante cada problema, anticipar los fallos del sistema de agua de la zona de tres toboganes, mantener el máximo servicio seguro y ayudar a elegir mejoras con cifras? **Respuesta: sí, con condiciones.**

Se trata de un prototipo académico sobre un parque ficticio en Galicia, desarrollado por Alejandro Varela García y Nicolás Bentosinos Bouchot y calculado con EPANET 2.2.0 (libepanet de WNTR 1.5.0). Fecha de realización: diciembre de 2026.

**Repositorio en GitHub** (código, documentación, resultados y evidencias de las pruebas): [https://github.com/AlejandroVarela05/AquaTwin-Sentinel](https://github.com/AlejandroVarela05/AquaTwin-Sentinel)

| Escenario (results/) | Cifra principal | Criterios del caso |
|---|---|---|
| S00 caso base | P1 104,4 L/s · 23,16 m · 30,1 kW; toboganes 28,0 / 25,0 / 50,0 L/s; 286,0 kWh/día | Cumple |
| S02 avería de P1 sin respuesta | Caudal 0 en los tres toboganes; disponibilidad 38,9 % | No cumple (parar) |
| S03 respaldo con P2 | Mejor opción A+B reequilibrada, 14,1 kW; disponibilidad 77,8 % (política ingenua 38,9 %, con 15,75 h·tobogán de caudal insuficiente) | Cumple con dos toboganes |
| S04 rotura de 20 cm² en el ramal A | Fuga 23,0 L/s; aislando VS-A: B 29,9 y C 54,7 L/s; sin aislar se pierden 542 m³ | Cumple B y C tras aislar |
| S01 desgaste de P1 | Fallo funcional el día 38; aviso de M1 el día 2 y de M0 el día 30 | — |
| IA (datos sintéticos, 3 réplicas) | Puntuación F1 (0-1): M1 0,975, M2 0,893, M0 0,414; acierto de diagnóstico de M1 94,5 % | — |
| S06 agua | Recirculado 3.570 m³/día; pérdidas netas 11,85 m³/día | — |
| S09 mejoras | Reserva igual: disponibilidad del día de fallo 77,8 % → 97,2 %; variador: −2.771 kWh/temporada, VAN -173 a -3.673 € | — |

**¿Por qué estas cifras importan?** La bomba de reserva no puede alimentar los tres toboganes. Por tanto, la reacción intuitiva, arrancarla y dejarlo todo abierto, deja a los tres sin un caudal seguro. El gemelo lo detecta, calcula en menos de un segundo la mejor alternativa segura y la propone al operador. Asimismo, comparar cada medida con lo que predice el modelo físico permite detectar el desgaste de la bomba semanas antes de que falle.

**Condiciones:**

- antes de usarlo en una instalación real, medir la presión de las toberas y la curva de P2, y calibrar el modelo;
- si falla P1, abrir solo A+B con P2 y las válvulas reequilibradas;
- ante una fuga, aislar el ramal en 15 minutos como máximo;
- con un sensor esencial averiado, parar y revisar;
- nunca abrir sin el control de rutina del agua (RD 742/2013) y sin la verificación de personal competente.

**Primera inversión recomendada:** caudalímetros por ramal. Después, una reserva igual a P1, si las ofertas confirman el coste supuesto (9.000-16.000 €).

**Límites:**

- los datos de los sensores y de la calibración son sintéticos;
- los toboganes son de tipo genérico, con fichas de dos fabricantes;
- las normas EN/UNE de pago no se han leído;
- los costes de inversión son hipótesis.

Por todo ello, «cumple los criterios del caso» no equivale a una autorización.
