# Declaración de uso de inteligencia artificial

**Equipo:** Alejandro Varela García y Nicolás Bentosinos Bouchot · **Asignatura:** Gemelos Digitales (UIE), proyecto · **Fecha:** 02/12/2026

> Pasad este texto a la **plantilla oficial del campus** y firmadla. Si algo no es exacto, corregidlo antes de firmar: la declaración debe describir con fidelidad cómo se ha hecho el trabajo.

## Texto propuesto para la plantilla

*Hemos utilizado Claude Code (Anthropic, modelo Claude Opus 5.5) como asistente durante todo el proyecto, entre el 26/11/2026 y el 02/12/2026.*

*La herramienta generó, siguiendo nuestras instrucciones, la mayor parte del código:*
- *el modelo EPANET, los escenarios, el activo simulado y el gemelo en vivo por MQTT;*
- *la detección de fallos, el motor de decisión y AquaBot;*
- *la interfaz y la escena 3D, y las pruebas.*

*También generó la documentación técnica, la memoria y la presentación, buscó y registró las fuentes públicas, y ejecutó las simulaciones y las pruebas.*

*Nosotros:*
- *definimos el problema, los usuarios y el encargo;*
- *tomamos las decisiones del proyecto (alcance, lazo de retorno supervisado, criterios de aceptación, estilo de la presentación);*
- *revisamos los resultados;*
- *usamos la herramienta para entender el código, la interfaz y los conceptos, y para resolver las dudas que nos iban surgiendo;*
- *ejecutamos el sistema en nuestro equipo y comprobamos su funcionamiento.*

*Todas las cifras proceden de simulaciones reproducibles incluidas en el repositorio. Los datos de la instalación son sintéticos (parque ficticio). La herramienta no sustituye la medición en campo ni la lectura de normas de pago, ni ha validado el trabajo un profesional. Asumimos el contenido entregado y podemos explicarlo.*

## Detalle (verificable en el repositorio)

| Parte | Papel de la IA | Papel del equipo |
|---|---|---|
| Código (modelo, gemelo en vivo, IA, decisión, API, pruebas) | Lo escribió y lo ejecutó; corrigió los errores que encontraban las pruebas (`docs/REGISTRO_EJECUCION.md`) | Encargo, decisiones, revisión, preguntas para entenderlo, ejecución en nuestro equipo |
| Interfaz y parte visual (panel, 3D, maqueta, figuras) | La diseñó y la programó | Indicaciones de estilo y revisión |
| Fuentes y normativa | Buscó, descargó y registró URL, fecha y SHA-256 | Revisión |
| Documentación, memoria y presentación | Las redactó y generó desde los resultados | Indicaciones (duración, estilo), revisión y ensayo |
| Reparto de tareas | Redactó una propuesta a partir de nuestra indicación de que trabajamos juntos | Revisión y firma |

Los commits de Git llevan la línea `Co-Authored-By: Claude`, coherente con esta declaración.

## Comprobaciones antes de firmar (marcad solo lo realizado)

- [ ] Hemos ejecutado `./scripts/arrancar_todo.sh` y `.venv/bin/python -m pytest` en nuestro ordenador.
- [ ] Hemos hecho la demo en vivo nosotros mismos (`presentation/DEMO_EN_DIRECTO.md`).
- [ ] Hemos leído la documentación técnica y la presentación.
- [ ] Podemos explicar sin ayuda:
  - qué hace el gemelo;
  - qué es un residuo frente al modelo;
  - por qué P2 solo puede alimentar dos toboganes;
  - qué pasa si se corta la red;
  - qué modelo se validó con datos reales.
