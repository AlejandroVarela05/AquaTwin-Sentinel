# Matriz de requisitos académicos

Fuentes leídas íntegramente (texto extraído en `research/_textos_fuentes_docentes/`): contrato 2026-2027 (37 págs.), caso naval y su rúbrica, práctica ciudad y su rúbrica, propuesta previa (7 diapositivas) y, desde el 30/11/2026, la **rúbrica oficial del proyecto** (*Rúbrica de evaluación del proyecto de gemelo digital*, UIE, 5 págs.). La rúbrica remite a la *Guía para la construcción de un gemelo digital* (capítulo 7; anexos 10.1, 10.2 y 10.4), **que no tenemos**. No inventamos su contenido.

## Rúbrica oficial (pesos) y dónde se cubre

| Criterio | Peso | Entregable | Estado (ver `docs/CHECKLIST_FINAL.md`) |
|---|---|---|---|
| Condición 1 · flujo de datos real y automático con calidad y marca temporal | mínima | `simulador/`, `broker/`, `live/`; doc. 4 | CUMPLE |
| Condición 2 · un modelo validado con datos reales y métrica declarada | mínima | M-BOMBA (catálogo); doc. 6 | CUMPLE (datos del fabricante) |
| Condición 3 · servicio con valor para un usuario identificado | mínima | SRV-3, SRV-4; doc. 1 | CUMPLE |
| Condición 4 · despliegue reproducible en otra máquina | mínima | Compose + scripts; doc. 7 | CUMPLE (criterio del profesor del 02/12/2026; además, contenedores Linux) |
| Condición 5 · decisiones documentadas y trazadas | mínima | DECISIONES + doc. 2 | CUMPLE |
| A1 CONOPS | 7 % | `docs/cap7/01_CONOPS.md` | CUMPLE (falta contraste externo) |
| A2 Requisitos y trazabilidad | 7 % | `docs/cap7/02*`, `requisitos.yaml` | CUMPLE |
| A3 Arquitectura y diseño | 10 % | `docs/cap7/03_DOCUMENTO_DISENO.md` | CUMPLE |
| A4 Interfaces y calidad del dato | 8 % | `docs/cap7/04*` | CUMPLE |
| A5 Maqueta digital | 5 % | `maqueta/`, `docs/cap7/05*` | CUMPLE |
| A6 Modelos | 12 % | `docs/cap7/06*`, `results/validacion_modelos/` | CUMPLE (M-HID frente a simulador) |
| A7 Código y despliegue | 5 % | `Dockerfile`, `docker-compose*.yml`, `scripts/` | CUMPLE en la misma máquina (Docker Linux probado, Git con historial desde el 01/12, CI escrita); falta otro ordenador |
| A8 V&V y sostenimiento | 3 % | `docs/cap7/08*` | CUMPLE |
| A9 Calidad formal | 3 % | `reports/DOCUMENTACION_TECNICA.pdf` | CUMPLE (plantilla 10.4 desconocida) |
| B1-B5 Exposición y demo (5-7 min según el profesor; la rúbrica dice 15) | 40 % | `presentation/` | PREPARADO (requiere ensayo) |

## Requisitos del contrato y criterios históricos

| ID | Requisito exacto (resumen fiel) | Fuente y página | Entregable | Prueba / evidencia | Estado | Riesgo |
|---|---|---|---|---|---|---|
| R-00 | Rúbrica oficial «disponible en el campus virtual desde la sesión 12» | Contrato, pág. 34 | Tabla anterior | Recibida el 30/11/2026 y contrastada | **CUMPLE** (falta la *Guía* a la que remite) | Medio: plantillas de los anexos desconocidas |
| R-01 | Proyecto de 2-3 alumnos que resuelve un problema empresarial/industrial elegido, definido y planteado por ellos | Contrato, pág. 34 (AE03) | Memoria §1-4 | Pregunta empresarial y respuesta «sí con condiciones» con cifras | CUMPLE (prototipo) | Bajo |
| R-02 | Definición del problema a resolver | Contrato, pág. 34 | Memoria §3-4 | — | CUMPLE | — |
| R-03 | Justificación del uso de gemelos digitales y/o sistemas inteligentes | Contrato, pág. 34 | Memoria §4, §7 | Comparación modelo vs reglas (M0/M1) | CUMPLE | — |
| R-04 | Análisis y desarrollo de la solución propuesta | Contrato, pág. 34 | Código + memoria §8-11 | 80 tests | CUMPLE | — |
| R-05 | Diseño del modelo digital | Contrato, pág. 34 | model/, engineering/, P&ID | .inp ejecutado sin avisos | CUMPLE | — |
| R-06 | Implementación de tecnologías inteligentes para la toma de decisiones, valorándose asistentes conversacionales o agentes de IA sobre el gemelo | Contrato, pág. 34 | ai/, decision.py, aquabot.py | Métricas IA; motor prescriptivo; AquaBot offline con pruebas de veracidad | CUMPLE (AquaBot es determinista, no LLM, salvo opción) | Medio: el profesor puede valorar más un LLM real |
| R-07 | Resolución detallada y rigurosa del caso planteado | Contrato, pág. 34 | results/, memoria §11-14 | Manifiesto + figuras | CUMPLE | — |
| R-08 | Adjuntar la declaración responsable de uso de IA conforme a la plantilla del campus | Contrato, pág. 34; S15 pág. 23 | docs/PROCEDENCIA_IA.md (borrador) | — | **PENDIENTE** de trasladar a la plantilla oficial y firmar | Alto si se olvida |
| R-09 | Entrega dentro del plazo, prevista antes de la sesión 15 (09/12/2026) | Contrato, págs. 22 y 34 | reports/ | — | PENDIENTE (acción humana) | Confirmar plazo en campus |
| R-10 | AE04: exposición presencial en S15 o vídeo ≤ 8 min si se indica; todos los miembros participan e indican sus aportaciones | Contrato, págs. 34-35 | presentation/ | Guion para dos personas; plan B offline | PREPARADO | Modalidad por confirmar |
| R-11 | Vídeo (si procede): problema, diseño de la solución, implementación del modelo y resolución; uso de herramientas de modelado/simulación/IA; alojado en Drive, enlace verificado | Contrato, págs. 34-35 | presentation/DEMO_EN_DIRECTO.md | GIF y capturas auténticas | PARCIAL (no grabamos vídeo: requiere a las personas) | — |
| R-12 | Proyecto integrador: arquitectura técnica completa y prototipo funcional con modelado físico, IA (incl. asistente si procede) e interfaces avanzadas | Contrato, pág. 4 (Unidad IV) | Todo el repositorio | App 3D + API + EPANET + IA | CUMPLE | — |
| R-13 | Contenidos de la asignatura aplicables: residuo modelo-medición como detector (umbrales, EWMA, CUSUM), ML (Isolation Forest…), métricas F1/retardo/falsas alarmas | Contrato, págs. 16-17 (S10) | ai/ | M1 EWMA, M2 RF + IF; F1, retardo, FAR | CUMPLE | — |
| R-14 | Visualización 2D → 3D (three.js) | Contrato, pág. 12 (S07) | frontend/ | Escena Three.js + vista 2D | CUMPLE | — |
| R-15 | Asistente conversacional con trazabilidad y prueba de resistencia a la alucinación | Contrato, pág. 18 (S12) | aquabot.py | `test_aquabot_veracidad` | CUMPLE | — |
| R-16 | Portafolio digital: carpeta Proyecto con documentos y programas | Contrato, pág. 36 (AE09) | Repositorio completo | — | PENDIENTE (subir) | — |
| H-01 | Criterio histórico: cifras con unidad y dónde se leen (20/100) | Rúbricas caso naval/ciudad, pág. 2 | Memoria, tablas con fichero | test de informe | Aplicado | No es la rúbrica de AE03 |
| H-02 | Explicación de causas (25/100) | Rúbricas | explicacion.md de cada escenario | — | Aplicado | Idem |
| H-03 | Decisión sí / sí con condiciones / no, con condiciones comprobables y alternativa cuantificada (25/100) | Rúbricas | Memoria §16 | — | Aplicado | Idem |
| H-04 | Límites del modelo y escalera de madurez con evidencia; tres datos a medir; qué no decidir con el modelo (20/100) | Rúbricas; enunciados (parte 7) | Memoria §7, §13, §15 | — | Aplicado | Idem |
| H-05 | Presentación y declaraciones (10/100); restan: presentar un «cumple» como aprobación, cifras sin unidad, afirmaciones sin evidencia | Rúbricas, págs. 3-4 | Toda la entrega | Tests de procedencia | Aplicado | Idem |
| H-06 | Práctica ciudad: foto fija vs día entero, avería de bomba y tubería, demanda extrema, calibración con varias rugosidades y error, alternativas descartadas | Enunciado ciudad, págs. 5-8 | S00 (instante vs EPS), S02-S04, calibración sintética | — | Aplicado al nuevo caso | La calibración aquí es sintética |
| H-07 | Caso naval: «la app no aprueba nada»; fallos encadenados | Enunciado naval, pág. 4 | S05, avisos de interfaz | — | Aplicado | — |
