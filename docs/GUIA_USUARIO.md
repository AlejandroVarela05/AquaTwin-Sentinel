# Guía de usuario del dashboard

Arranque: `./scripts/run_local.sh` y abrir http://127.0.0.1:8765 (Chrome, Edge o Firefox recientes).

1. **Vista general.** Elige un escenario arriba. Las tarjetas muestran KPI con unidad y etiqueta de clase de dato. La escena 3D se mueve con el ratón (arrastrar = orbitar, rueda = zoom). Botones: *Vista general*, *Superior*, *Sala de bombas* (activa rayos X), *Toboganes*. *Rayos X* hace transparente el suelo para ver las zanjas; *Bajo rendimiento* quita partículas. La barra de tiempo recorre la jornada (play/pausa/reinicio). Haz clic en un elemento para ver su ficha y su fuente. Los estados se muestran con color **y** texto: normal, degradado/fuera de ventana, averiado, fuera de servicio, sin datos.
2. **Hidráulica.** Caudales de la jornada con el mínimo de cada tobogán, curvas Q-H del catálogo con el punto de EPANET, presión y potencia, vista 2D accesible y tabla de verificación manual frente a EPANET.
3. **Laboratorio.** Configura bombas, toboganes, fuga, colmatación, velocidad del variador y modo (instante o jornada con hora de fallo). «Calcular con EPANET» ejecuta el motor y actualiza la escena 3D. «Restablecer caso base» vuelve al punto de partida.
4. **Prevención (IA).** Métricas de M0/M1/M2 con media ± desviación de 3 réplicas, y las gráficas de S01.
5. **Decisiones.** Indica qué bombas hay y el estado; el motor evalúa todas las combinaciones con EPANET y explica por qué descarta cada una. También alternativas de inversión y sensibilidad.
6. **Normativa y calidad.** Matriz por requisito con su estado. Ningún «apto».
7. **Fuentes y limitaciones.** Cada parámetro con su clase y fuente; fuentes con enlace.
8. **AquaBot.** Preguntas sobre el escenario seleccionado; cita el fichero de donde sale cada cifra y dice «no sabemos» cuando no hay dato.

Exportación: JSON y CSV de cada escenario (vista general) y la memoria en PDF.
