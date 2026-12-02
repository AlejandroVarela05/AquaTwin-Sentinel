# Documentación técnica de AquaTwin Sentinel (capítulo 7)

**Gemelo digital de la zona de tres toboganes de un parque acuático ficticio en Galicia.** Prototipo académico de la asignatura de Gemelos Digitales (UIE). Equipo: Alejandro Varela García, Nicolás Bentosinos Bouchot. Versión 1.1.

> No es un proyecto visado ni una autorización. El activo es un **simulador** y todos sus datos son sintéticos. Los únicos datos reales usados para validar son los del catálogo del fabricante de las bombas.

## Estructura

| Nº | Documento | Fichero |
|---|---|---|
| 1 | Propósito y concepto de operación (CONOPS, OV-1, capacidades, madurez) | `01_CONOPS.md` |
| 2 | Especificación de requisitos (32) y trazabilidad | `02_REQUISITOS.md`, `02b_FICHAS_REQ_Y_TRAZABILIDAD.md` (generado), `requisitos.yaml` (fuente) |
| 3 | Arquitectura y documento de diseño | `03_DOCUMENTO_DISENO.md` |
| 4 | Especificación de interfaces y calidad del dato | `04_ESPECIFICACION_INTERFACES.md`, `04b_CATALOGO_TAGS.md` (generado) |
| 5 | Maqueta digital | `05_MAQUETA_DIGITAL.md` + `maqueta/` |
| 6 | Modelos: fichas, calibración y validación | `06_FICHAS_MODELOS.md` |
| 7 | Código, infraestructura y despliegue | `07_DESPLIEGUE_Y_OPERACION.md` |
| 8 | Verificación, validación y sostenimiento | `08_VERIFICACION_Y_SOSTENIMIENTO.md`, `08b_MATRIZ_VERIFICACION.md` (generado) |
| 9 | Glosario | `09_GLOSARIO.md` |

Versión en PDF (todo en un documento, con figuras y tablas numeradas): `reports/DOCUMENTACION_TECNICA.pdf`. El análisis del caso (escenarios S00-S09, economía, normativa) está en `reports/MEMORIA_FINAL.pdf`.

**Sobre la plantilla:** no hemos tenido acceso a la *Guía para la construcción de un gemelo digital* (capítulo 7 y anexos 10.1, 10.2 y 10.4). Ordenamos los documentos según los criterios de la rúbrica. Si la guía fija otra estructura o fichas con otros campos, hay que adaptarlo (ver `docs/PENDIENTES.md`).

## Correspondencia con la rúbrica

| Criterio | Evidencia principal |
|---|---|
| Condición 1: flujo de datos real y automático con calidad y marca temporal | Activo simulado → MQTT → conector (doc. 4); E2E-01 |
| Condición 2: al menos un modelo validado contra datos reales con métrica declarada | M-BOMBA frente al catálogo del fabricante: RMSE 0,12 m, error máx. 0,93 % (doc. 6 § 6.1) |
| Condición 3: un servicio entrega valor a un usuario identificado | SRV-3 al operador (E2E-02); SRV-4 al responsable de calidad (E2E-07) |
| Condición 4: despliegue reproducible en otra máquina | Scripts + Compose (doc. 7). **Otra máquina física: pendiente** |
| Condición 5: decisiones documentadas y trazadas | `docs/DECISIONES.md` + trazabilidad generada (doc. 2) |
| A1-A9 | Documentos 1-9 |
| B1-B5 | `presentation/` (diapositivas, guion de 6 min 35 s, guion de la demo en vivo) |
