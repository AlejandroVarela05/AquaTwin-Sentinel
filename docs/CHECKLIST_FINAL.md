# Checklist final frente a la rúbrica oficial

Fuente: *Rúbrica de evaluación del proyecto de gemelo digital* (UIE, 5 páginas), recibida el 30/11/2026. «Nivel esperado» es **nuestra** estimación honesta según los descriptores; la nota la pone el profesor. Revisado de nuevo el 01/12/2026.

## Condiciones mínimas de completitud (si falta una, los criterios relacionados no pasan de Suficiente)

| Condición | Estado | Evidencia | Riesgo |
|---|---|---|---|
| Flujo de datos real y automático del activo (o su simulador) al gemelo, con calidad del dato y marca temporal | **CUMPLE** | MQTT V/Q/K cada 2 s; calidad evaluada; E2E-01..05 | El activo es un simulador (la rúbrica lo admite) |
| Al menos un modelo validado contra datos reales con métrica declarada | **CUMPLE (con matiz)** | M-BOMBA frente al catálogo del fabricante (datos reales publicados): RMSE 0,12 m, máx. 0,93 %, rodete independiente | Los datos reales son del fabricante, no de la instalación. M-HID solo se valida frente al simulador |
| Un servicio entrega valor a un usuario identificado | **CUMPLE** | SRV-3 al operador (E2E-02); SRV-4 al responsable de calidad (E2E-07) | — |
| El sistema se despliega de forma reproducible en otra máquina | **CUMPLE** (criterio del profesor, 02/12/2026: basta con que funcione en el equipo de los estudiantes) | Funciona en local; instalación limpia; contenedores Linux con 105 pruebas, E2E 7/7 y producción con TLS | — |
| Decisiones documentadas y trazadas, del propósito a las pruebas | **CUMPLE** | `docs/DECISIONES.md`; trazabilidad generada y comprobada por prueba | — |

## Criterios

| Criterio (peso) | Evidencia | Nivel esperado | Qué falta para subir |
|---|---|---|---|
| A1 CONOPS (7 %) | `docs/cap7/01_CONOPS.md`: objetivos priorizados, 4 usuarios con servicio y valor, OV-1, capacidades, decisión explícita sobre el lazo, alcance acotado, madurez | Notable-Sobresaliente | Contraste con alguien ajeno (PENDIENTES nº 5) |
| A2 Requisitos (7 %) | 32 REQ medibles y priorizados, con método, componente y prueba; trazabilidad en ambos sentidos generada y verificada | Notable-Sobresaliente | Plantilla del anexo 10.1 (no disponible) |
| A3 Diseño (10 %) | Capas, HW/SW, interfaces internas y externas, flujos, pila justificada, principios de la guía, alternativas descartadas, correspondencia con el código | Notable-Sobresaliente | Extensión: verificar 8-15 pp. en la plantilla oficial |
| A4 Interfaces y calidad (8 %) | Catálogo de 27 tags (ID, unidad, rango, frecuencia), MQTT con ejemplos, V/Q/K + marca temporal, suscripción, histórico, TLS/credenciales/roles, desconexión probada | Notable-Sobresaliente | Anexo 10.2 (no disponible); confirmar el significado de «V/Q/K» |
| A5 Maqueta (5 %) | Jerarquía con IDs, glTF con tags en `extras`, uso en el diagnóstico y visor en vivo | Notable | As-built real imposible (activo ficticio) |
| A6 Modelos (12 %) | Fichas de M-BOMBA, M-HID, M-DIAG, M1/M0/M2 y M-DEC; calibración y validación independientes con métrica; jerarquía; modos de fallo; límites; servicio con API | Notable | M-HID no se ha validado con datos reales del sistema |
| A7 Código y despliegue (5 %) | Repositorio Git con historial desde el 01/12, Compose probado (Linux, desarrollo y producción), procedimientos de arranque, parada, copia y restauración probados, entornos separados, 105 pruebas + E2E + CI | Notable-Sobresaliente | El historial empieza el 01/12 (no «desde el inicio») |
| A8 V&V y sostenimiento (3 %) | Matriz generada (31/32 cumplen, 1 sin verificar), prueba de estabilidad, E2E en local y en contenedores, informe de pruebas, análisis de lo no cumplido con acciones, plan con responsables y periodicidades | Notable-Sobresaliente | — |
| A9 Calidad formal (3 %) | PDF de 43 pp. con tablas y figuras numeradas con fuente, bibliografía APA, glosario | Notable | Estructura del anexo 10.4; nombres reales |
| B1 Relato (8 %) | Guion de 6 min 35 s, dentro de los 5-7 min indicados por el profesor (problema → usuarios → arquitectura → modelos → resultados → valor y siguientes pasos); frase exacta en las notas | Depende del ensayo | Ensayar con cronómetro |
| B2 Demo E2E (14 %) | Demo en vivo activo→…→usuario, lazo de retorno, anomalía provocada, desconexión. Probada de forma automática (E2E 7/7) | Puede llegar a Sobresaliente | Ensayar; plan B preparado |
| B3 Dominio (10 %) | `docs/GUIA_DEFENSA.md`, alternativas descartadas, límites | Depende de las personas | Que ambos entiendan el sistema (ver PROCEDENCIA_IA) |
| B4 Madurez y reflexión (5 %) | Nivel 4/5 sobre activo simulado; sombra frente a gemelo; errores y lecciones | Notable-Sobresaliente | Contrastar con la escala de la guía |
| B5 Soporte visual (3 %) | 19 diapositivas de poco texto en tonos agua, cifras grandes y diagramas coherentes con la documentación; previsualización revisada (`presentation/previsualizacion/`) | Notable-Sobresaliente | Abrirla una vez en PowerPoint antes de la defensa |

**Lo más importante antes de entregar:** PENDIENTES nº 1-2 (otra máquina física o subir el repositorio para que la CI lo pruebe), nº 5 (contraste del CONOPS) y nº 6-9 (declaración de IA, reparto, nombres, ensayo).

**Sobre la nota:** ningún sistema puede garantizar un 10. La rúbrica valora también la exposición (40 %): relato, demo en vivo, dominio técnico al responder y comunicación. Eso depende de vosotros, y del profesor, que fija la puntuación. Lo que sí podemos asegurar es que cada afirmación de la documentación tiene una evidencia ejecutable y que los límites están declarados.
