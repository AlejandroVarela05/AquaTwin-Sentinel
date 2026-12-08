# Declaración de uso de inteligencia artificial

**Equipo:** Alejandro Varela García y Nicolás Bentosinos Bouchot · **Asignatura:** Gemelos Digitales (UIE), proyecto final · **Fecha de realización:** diciembre de 2026

## Declaración

Hemos utilizado Claude Code (Anthropic, modelo Claude Opus 5.5) como asistente durante todo el proyecto, entre el 26/11/2026 y el 08/12/2026.

Siguiendo nuestras instrucciones, la herramienta generó la mayor parte del código:
- el modelo EPANET, los escenarios, el activo simulado y el gemelo en vivo por MQTT;
- la detección de fallos, el motor de decisión y AquaBot;
- la interfaz y la escena 3D, así como las pruebas automáticas.

Asimismo, redactó la documentación técnica, la memoria y la presentación a partir de los resultados, buscó y registró las fuentes públicas, y ejecutó las simulaciones y las pruebas.

Por nuestra parte:
- definimos el problema, los usuarios y el encargo;
- tomamos las decisiones del proyecto, como el alcance, que el lazo de retorno fuera supervisado, los criterios de aceptación o el estilo de la presentación;
- revisamos los resultados;
- utilizamos la herramienta para entender el código, la interfaz y los conceptos, y para resolver las dudas que nos iban surgiendo;
- ejecutamos el sistema en nuestro equipo y comprobamos su funcionamiento.

Todas las cifras proceden de simulaciones reproducibles incluidas en el repositorio. Los datos de la instalación son sintéticos, ya que el parque es ficticio. La herramienta no sustituye la medición en campo ni la lectura de normas de pago, y el trabajo no ha sido validado por un profesional colegiado. Asumimos el contenido entregado y podemos explicarlo.

## Detalle por partes (verificable en el repositorio)

| Parte | Papel de la IA | Papel del equipo |
|---|---|---|
| Código (modelo, gemelo en vivo, IA, decisión, API y pruebas) | Lo escribió y lo ejecutó, y corrigió los errores que encontraban las pruebas (`docs/REGISTRO_EJECUCION.md`) | Encargo, decisiones, revisión, preguntas para entenderlo y ejecución en nuestro equipo |
| Interfaz y parte visual (panel, 3D, maqueta y figuras) | La diseñó y la programó | Indicaciones de estilo y revisión |
| Fuentes y normativa | Buscó, descargó y registró la dirección, la fecha y la huella SHA-256 de cada fuente | Revisión |
| Documentación, memoria y presentación | Las redactó y las generó a partir de los resultados | Indicaciones (duración, estilo, tono), revisión y ensayo |
| Reparto de tareas | Redactó una propuesta a partir de nuestra indicación de que trabajamos de forma conjunta | Revisión y conformidad |

Los *commits* de Git llevan la línea `Co-Authored-By: Claude`, lo que es coherente con esta declaración.

## Firma

Alejandro Varela García: ____________________

Nicolás Bentosinos Bouchot: ____________________
