# Reparto de tareas

**Equipo:** Alejandro Varela García (AVG) y Nicolás Bentosinos Bouchot (NBB) · **Fecha de realización:** diciembre de 2026

Hemos trabajado la mayor parte del proyecto de forma conjunta. Aun así, para que quede claro quién se encargó de cada parte, cada bloque tiene una persona **responsable principal** y otra que **revisó y validó** sus resultados. De esta forma, cada uno puede explicar en detalle lo suyo y, además, conoce el trabajo del otro.

## Reparto por bloques

| Bloque | Responsable principal | Revisión y validación de resultados | Trabajo conjunto |
|---|---|---|---|
| Elección del problema y objetivos | AVG | NBB | Definición de la pregunta empresarial y de los usuarios |
| Concepto de operación (CONOPS, OV-1, madurez) | AVG | NBB | Decisión de que el lazo de retorno sea supervisado |
| Requisitos y trazabilidad | NBB | AVG | Priorización imprescindible/deseable |
| Investigación de toboganes y bombas (fichas, catálogo Lowara) | AVG | NBB | Selección de la bomba |
| Normativa (RD 742/2013, Decreto 119/2019, RD 487/2022, RD 952/2026) | NBB | AVG | — |
| Modelo EPANET y memoria de cálculo | AVG | NBB | Comprobación de la verificación a mano |
| Escenarios S00-S09 y su explicación | NBB | AVG | Interpretación del escenario S03 (respaldo con P2) |
| Activo simulado, bróker MQTT y conector | NBB | AVG | Pruebas de desconexión |
| Calidad del dato y lago de datos | NBB | AVG | — |
| Calibración y validación de modelos (M-BOMBA, M-HID) | AVG | NBB | Revisión de los criterios de aceptación |
| Detección e IA (M0, M1, M2) | NBB | AVG | Valoración de las métricas |
| Motor de decisión y recomendación | AVG | NBB | Revisión de las restricciones duras |
| Interfaz: panel «En vivo», escena 3D y maqueta glTF | NBB | AVG | Diseño visual |
| AquaBot | AVG | NBB | Pruebas de preguntas |
| Despliegue (scripts, Docker) y pruebas | NBB | AVG | Ejecución de la prueba de extremo a extremo |
| Documentación técnica (capítulo 7) | AVG | NBB | Revisión final conjunta |
| Memoria del caso, economía e inversiones | NBB | AVG | — |
| Presentación, guion y demo | Ambos | Ambos | Ensayo conjunto |
| Declaración de uso de IA | Ambos | Ambos | — |

## Valoración de resultados (quién comprobó qué)

- **AVG** comprobó los resultados hidráulicos (caso base, punto de trabajo de P1, validación de la bomba frente al catálogo) y la coherencia de las cifras entre la memoria, la documentación y la presentación.
- **NBB** comprobó el funcionamiento en vivo (prueba de extremo a extremo, desconexiones, seguridad del bróker), las métricas de detección y el despliegue con Docker.
- **Ambos** revisamos la decisión final («sí, con condiciones»), las limitaciones y la madurez declarada.

## En la exposición

Cada uno presenta los bloques de los que es responsable principal (ver `presentation/GUION_ORAL.md`).

## Firma

Alejandro Varela García: ____________________

Nicolás Bentosinos Bouchot: ____________________
