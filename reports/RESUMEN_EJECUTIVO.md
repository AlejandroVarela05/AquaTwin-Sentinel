# AquaTwin Sentinel · Resumen ejecutivo {: .nobreak }

**Pregunta.** ¿Puede un gemelo digital anticipar fallos del agua de la zona de tres toboganes, mantener el máximo servicio admisible y elegir mejoras con cifras? **Respuesta: sí, con condiciones.** Prototipo académico de un parque ficticio en Galicia; Alejandro Varela García y Nicolás Bentosinos Bouchot; EPANET 2.2.0 (libepanet de WNTR 1.5.0); generado el 02/12/2026.

| Escenario (results/) | Cifra principal | Criterios del caso |
|---|---|---|
| S00 caso base | P1 104,4 L/s · 23,16 m · 30,1 kW; toboganes 28,0 / 25,0 / 50,0 L/s; 286,0 kWh/día | Cumple |
| S02 avería de P1 sin respuesta | Caudal 0 en los tres toboganes; disponibilidad 38,9 % | No cumple (parar) |
| S03 respaldo con P2 | Mejor opción A+B reequilibrada, 14,1 kW; disponibilidad 77,8 % (ingenua 38,9 %, 15,75 h·tobogán con caudal insuficiente) | Cumple con dos toboganes |
| S04 rotura de 20 cm² en el ramal A | Fuga 23,0 L/s; aislando VS-A: B 29,9 y C 54,7 L/s; sin aislar 542 m³ perdidos | Cumple B y C tras aislar |
| S01 degradación de P1 | Fallo funcional día 38; detección M1 día 2, M0 día 30 | — |
| IA (sintético, 3 réplicas) | F1: M1 0,975, M2 0,893, M0 0,414; diagnóstico M1 94,5 % | — |
| S06 agua | Recirculado 3.570 m³/día; pérdidas netas 11,85 m³/día | — |
| S09 mejoras | Reserva igual: disponibilidad del día de fallo 77,8 % → 97,2 %; variador: −2.771 kWh/temporada, VAN -173 a -3.673 € | — |

**Condiciones:** medir presión de toberas y curva de P2 y calibrar antes de usarlo en una instalación real; ante fallo de P1 abrir solo A+B con P2 reequilibrada; ante fuga, aislar el ramal en ≤ 15 min; con un sensor esencial averiado, parar y revisar; nunca abrir sin control de rutina del agua (RD 742/2013) y verificación de personal competente. **Primera inversión:** caudalímetros por ramal; después, reserva igual a P1 si las ofertas confirman 9.000-16.000 €.

**Límites:** datos de sensores y calibración sintéticos; toboganes «tipo» con fichas de dos fabricantes; normas EN/UNE no leídas; CAPEX hipotético. «Cumple criterios del caso» no es una autorización.
