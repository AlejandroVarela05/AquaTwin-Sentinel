# Procedencia del trabajo con IA y borrador de declaración responsable

> **BORRADOR.** La declaración oficial debe hacerse con la **plantilla del campus** (contrato, págs. 23 y 34), que no tenemos. Este texto sirve para rellenarla. Debe completarse y firmarse por [Integrante 1] y [Integrante 2] solo con lo que sea verdad.

## Herramienta usada
- **Claude Code** (Anthropic), modelo Claude Opus 5.5, en la aplicación de escritorio, el 26/11/2026, a partir del encargo `AquaTwin_Prompt_Maestro_Claude_Code.md` redactado por el equipo.

## Qué hizo la IA (verificable en el repositorio)
- Leyó los documentos docentes y el encargo; descargó fuentes públicas (BOE, DOG, AENOR, EPA, fabricantes, Eurostat, INE) y registró URL, fecha y hash.
- Escribió el código (generador EPANET, escenarios, sensores, IA, motor de decisión, AquaBot, API, frontend 3D, tests, scripts) y lo ejecutó.
- Generó resultados, figuras, capturas, la memoria, el PDF, la presentación y los documentos de `docs/`, `research/`, `legal/` y `engineering/`.
- Detectó y corrigió errores propios durante la ejecución (registrados en `docs/REGISTRO_EJECUCION.md`).

## Qué NO hizo la IA
- No midió nada en un parque real; no hay datos de campo.
- No leyó el texto de ninguna norma UNE/EN de pago.
- No revisó el trabajo un profesional ni lo validó el profesor.
- No sabe qué ha hecho cada integrante: eso lo declaráis vosotros.

## Lo que el equipo debe hacer y declarar (marcar solo lo realizado)
- [ ] Hemos leído la memoria completa y entendemos cada capítulo.
- [ ] Hemos ejecutado `python scripts/run_validation.py` y `pytest` en nuestro ordenador y obtenido los mismos resultados.
- [ ] Hemos abierto el dashboard 3D y probado el laboratorio de escenarios.
- [ ] Hemos revisado las fuentes citadas (al menos BOE, DOG y las fichas de fabricante).
- [ ] Podemos explicar sin ayuda: la curva Q-H y el punto de funcionamiento, por qué se usan emisores, por qué P2 no alimenta tres toboganes, qué es un residuo físico y por qué la calibración es sintética.
- [ ] Hemos modificado o reescrito estas partes: ________________________________________

Texto propuesto para la plantilla: *«Hemos utilizado Claude Code (Anthropic) como asistente de programación, búsqueda documental y redacción. Todas las cifras proceden de simulaciones reproducibles incluidas en el repositorio. Hemos revisado, ejecutado y comprobado el trabajo, y asumimos su contenido. La IA no ha sustituido la medición en campo, la lectura de normas de pago ni la revisión profesional, que el proyecto no incluye.»*

### Ampliación del 30/11/2026
Tras recibir la rúbrica oficial, el asistente (Claude Code) desarrolló:
- el activo simulado, el bróker MQTT, el conector, el lago de datos y el gemelo en vivo;
- la validación de M-BOMBA y la campaña de calibración de M-HID;
- la maqueta glTF, los contenedores y los procedimientos;
- la documentación del capítulo 7 (`docs/cap7/`), las pruebas nuevas y la nueva versión de la presentación.

Las personas del equipo deben revisarlo y poder explicarlo (ver la casilla «Podemos explicar sin ayuda»). Añadid: el conector MQTT y la calidad del dato, el lazo de retorno supervisado y cómo se validó cada modelo.
