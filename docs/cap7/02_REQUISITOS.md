# 2. Especificación de requisitos y trazabilidad

Un **requisito** es una condición concreta que el sistema debe cumplir y que, además, se puede comprobar. Mientras el concepto de operación (documento 1) explica *para qué* sirve el gemelo, los requisitos traducen esas intenciones a frases verificables. Por ejemplo, «el sistema avisa rápido» no es un requisito válido. En cambio, «la alerta aparece en menos de 5 segundos tras el disparo de la bomba» sí lo es, ya que se puede medir y comprobar.

Para evitar contradicciones, todos los requisitos están escritos en **un único fichero fuente**, `docs/cap7/requisitos.yaml`, que contiene 32 requisitos. A partir de él, un programa (`scripts/generar_matrices.py`) genera automáticamente tres cosas:
- las fichas de cada requisito;
- la matriz de trazabilidad (apartado 2b);
- la matriz de verificación con los resultados reales de las pruebas (apartado 8b).

Además, una prueba automática (`tests/test_trazabilidad.py`) impide dos errores típicos: que un requisito haga referencia a una prueba que no existe y que quede alguna capacidad o algún componente sin requisitos. De esta forma, la documentación no puede contradecir a lo que realmente se ha probado.

## 2.1 Reglas de redacción

Todos los requisitos siguen las mismas reglas:

- **Identificación y prioridad.** Cada requisito tiene un identificador (`REQ-nn`) y una prioridad: **I** (imprescindible), si el sistema no tendría sentido sin él, o **D** (deseable), si aporta valor pero no es esencial.
- **Criterio medible.** Cada requisito incluye un criterio de aceptación con una cifra o un resultado observable.
- **Método de verificación**, que puede ser de cuatro tipos:
  - **P**, prueba automática, un programa que comprueba el resultado;
  - **E**, prueba de extremo a extremo con el sistema completo en marcha, desde la planta hasta el usuario;
  - **A**, análisis, por ejemplo una validación estadística;
  - **N**, inspección, revisando una evidencia registrada.
- **Origen y destino.** Cada requisito nace de una capacidad del concepto de operación (CAP-01 a CAP-07) y se asigna a uno o varios **componentes** del diseño, es decir, las piezas de software que lo hacen posible (ACT, BRK, CON, LAG, CAL, HID, BOM, DIA, DEC, API, UI, MAQ, ESC, BOT y DEP, descritas en el documento 3).
- **Nada de adjetivos vacíos.** Prohibimos expresiones no verificables como «rápido» o «robusto», de modo que cada adjetivo va acompañado de su número.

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

En total hay **32 requisitos: 27 imprescindibles y 5 deseables**. Las fichas completas de cada uno (enunciado, usuario beneficiario, componente, criterio y pruebas) se recogen en el apartado 2b, junto con la trazabilidad en ambos sentidos.

## 2.3 Requisitos que conviene leer con matices

Todos los requisitos se cumplen, aunque dos de ellos conviene interpretarlos con cuidado:

- **REQ-32 (despliegue en otra máquina).** El profesor de la asignatura nos indicó (02/12/2026) que, para este proyecto, bastaba con que el sistema funcionara en nuestro equipo. Aun así, lo hemos probado en una instalación limpia desde cero, en contenedores Linux y, sobre todo, en otra máquina: la integración continua de GitHub lo instala y lo prueba completo en un servidor Ubuntu x86-64 cada vez que se sube un cambio (documento 7, § 7.5).
- **REQ-06 (validación del modelo hidráulico).** Se cumple frente a la **planta simulada**, no frente a una instalación real, ya que no disponemos de una (documento 6, ficha M-HID).
