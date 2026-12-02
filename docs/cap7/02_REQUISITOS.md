# 2. Especificación de requisitos y trazabilidad

**Fuente única:** `docs/cap7/requisitos.yaml` (32 requisitos). `scripts/generar_matrices.py` genera a partir de ella las fichas REQ, la matriz de trazabilidad en ambos sentidos (`02b_FICHAS_REQ_Y_TRAZABILIDAD.md`) y la matriz de verificación con resultados (`08b_MATRIZ_VERIFICACION.md`). La prueba `tests/test_trazabilidad.py` impide que un requisito apunte a una prueba que no existe y que quede una capacidad o un componente sin requisitos.

## 2.1 Reglas de redacción

- Cada requisito tiene identificador `REQ-nn`, prioridad (**I** imprescindible / **D** deseable), un criterio de aceptación **medible** y un método de verificación: prueba automática (P), prueba de extremo a extremo con el sistema desplegado (E), análisis (A) o inspección (N).
- Cada requisito deriva de una capacidad del CONOPS (CAP-01..07) y se asigna a uno o varios componentes del documento de diseño (ACT, BRK, CON, LAG, CAL, HID, BOM, DIA, DEC, API, UI, MAQ, ESC, BOT, DEP).
- Prohibimos los deseos no verificables («rápido», «robusto»): cada adjetivo lleva su número.

## 2.2 Resumen

| Capacidad | Imprescindibles | Deseables |
|---|---|---|
| CAP-01 Supervisión en vivo | REQ-01, 02, 03, 04, 05, 06 | REQ-28 |
| CAP-02 Diagnóstico | REQ-08, 09, 10, 11 | REQ-12 |
| CAP-03 Recomendación y lazo de retorno | REQ-13, 14, 15, 16, 17 | — |
| CAP-04 Calidad del agua | REQ-18 | — |
| CAP-05 Qué pasaría si / inversión | REQ-07, 19, 20 | REQ-21 |
| CAP-06 Dato, seguridad y trazabilidad | REQ-22, 23, 24, 25, 26, 27 | — |
| CAP-07 Despliegue y sostenimiento | REQ-29, 30 | REQ-31, 32 |

Total: 32 requisitos (27 imprescindibles, 5 deseables). Las fichas completas, con enunciado, usuario beneficiario, componente, criterio y pruebas, están en `02b_FICHAS_REQ_Y_TRAZABILIDAD.md`. **Plantilla:** la ficha sigue una estructura propia, porque el anexo 10.1 de la guía no estaba disponible; si su plantilla tiene otros campos, basta con añadirlos a `requisitos.yaml` y regenerar.

## 2.3 Requisitos con riesgo de no cumplirse

- **REQ-32** (despliegue en otra máquina): el profesor nos indicó (02/12/2026) que basta con que funcione en nuestro equipo. Además lo hemos probado en una instalación limpia y en contenedores Linux.
- **REQ-06** se cumple frente al **activo simulado**, no frente a una instalación real (documento 6, ficha M-HID).
