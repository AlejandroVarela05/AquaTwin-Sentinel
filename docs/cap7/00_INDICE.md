# Documentación técnica de AquaTwin Sentinel (capítulo 7)

**Gemelo digital de la zona de tres toboganes de un parque acuático ficticio en Galicia.** Prototipo académico de la asignatura de Gemelos Digitales (UIE). Equipo: Alejandro Varela García y Nicolás Bentosinos Bouchot. Versión 1.1. Fecha de realización: diciembre de 2026.

> Este documento no es un proyecto visado ni una autorización. El activo es un **simulador** y, por tanto, todos sus datos son sintéticos. Los únicos datos reales que usamos para validar son los del catálogo del fabricante de las bombas.

## Estructura

La documentación se divide en nueve documentos, cada uno dedicado a un aspecto del gemelo. Siguen un orden lógico: primero se explica para qué sirve el sistema, después qué debe cumplir, cómo está diseñado y, por último, cómo se comprueba y se mantiene.

| Nº | Documento | Fichero |
|---|---|---|
| 1 | Propósito y concepto de operación (CONOPS, vista general OV-1, capacidades y madurez) | `01_CONOPS.md` |
| 2 | Especificación de requisitos (32) y trazabilidad | `02_REQUISITOS.md`, `02b_FICHAS_REQ_Y_TRAZABILIDAD.md` (generado), `requisitos.yaml` (fuente) |
| 3 | Arquitectura y documento de diseño | `03_DOCUMENTO_DISENO.md` |
| 4 | Especificación de interfaces y calidad del dato | `04_ESPECIFICACION_INTERFACES.md`, `04b_CATALOGO_TAGS.md` (generado) |
| 5 | Maqueta digital | `05_MAQUETA_DIGITAL.md` + `maqueta/` |
| 6 | Modelos: fichas, calibración y validación | `06_FICHAS_MODELOS.md` |
| 7 | Código, infraestructura y despliegue | `07_DESPLIEGUE_Y_OPERACION.md` |
| 8 | Verificación, validación y sostenimiento | `08_VERIFICACION_Y_SOSTENIMIENTO.md`, `08b_MATRIZ_VERIFICACION.md` (generado) |
| 9 | Glosario | `09_GLOSARIO.md` |

La versión en PDF reúne todo en un único documento, con figuras y tablas numeradas: `reports/DOCUMENTACION_TECNICA.pdf`. Por otro lado, el análisis del caso (escenarios S00-S09, economía y normativa) se encuentra en `reports/MEMORIA_FINAL.pdf`.

Los documentos marcados como «generados» los produce automáticamente un programa a partir de los datos y de los resultados reales de las pruebas. De esta manera, nunca pueden contradecir lo que el sistema hace realmente.

## Correspondencia con la rúbrica

Para facilitar la evaluación, esta tabla indica dónde está la evidencia principal de cada criterio de la rúbrica:

| Criterio | Evidencia principal |
|---|---|
| Condición 1: flujo de datos real y automático, con calidad y marca temporal | Activo simulado → MQTT → conector (doc. 4); prueba E2E-01 |
| Condición 2: al menos un modelo validado contra datos reales, con su métrica declarada | M-BOMBA frente al catálogo del fabricante: RMSE 0,12 m y error máximo del 0,93 % (doc. 6, § 6.1) |
| Condición 3: un servicio entrega valor a un usuario identificado | SRV-3 al operador (E2E-02) y SRV-4 al responsable de calidad del agua (E2E-07) |
| Condición 4: despliegue reproducible | Scripts de instalación y arranque, contenedores Docker Compose, instalación limpia e integración continua de GitHub, que lo instala y lo prueba en otra máquina en cada push (doc. 7, § 7.5) |
| Condición 5: decisiones documentadas y trazadas | `docs/DECISIONES.md` y la trazabilidad generada (doc. 2) |
| A1-A9 | Documentos 1-9 |
| B1-B5 | Exposición del equipo y demostración de la aplicación; material visual en `assets/capturas/` y `assets/demo_S03.gif` |
