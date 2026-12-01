# Fichas de toboganes

Nuestros tres toboganes son **«atracciones tipo» ficticias**. No describen ningún producto instalado: los hemos dimensionado con datos publicados por dos fabricantes (WhiteWater West y AQUARENA) y, donde faltaba información, con hipótesis explícitas. Cada número está en `model/parametros.yaml` con su `data_id`.

## Fuentes de referencia (clase A)

| Fuente | Modelo | Caudal recomendado | Altura | Otros datos | Página |
|---|---|---|---|---|---|
| E03 WhiteWater, *Water Slide Guide 301* | AquaTube (body, 1 persona) | 25 l/s (400 USGPM) | 11 m (typical ride height) | canal 0,8 m, 180 usuarios/h, 30 km/h | PDF 29 (impresa 57) |
| E03 | Speed Slide | 19 l/s (300 USGPM) | 18 m | canal 0,825 m, 55 km/h | PDF 28 (impresa 55) |
| E03 | Pool Sider | 50 l/s (800 USGPM) | 6 m | canal 0,9 m, 25 km/h | PDF 30 (impresa 59) |
| E03 | Giant Slide | 76 l/s (1.200 USGPM) | 11 m | canal 1,1 m | PDF 30 |
| E07 AQUARENA, flumes | Bodyslide WR0900/WR1200 | 90-120 m³/h (25-33,3 L/s) | 4-10 m típica | 150 personas/h; certificación TÜV según DIN EN 1069 (tipo 3, 4) | ficha web |
| E06 AQUARENA | TurboSlide | 90-120 m³/h | 6-20 m | > 14 m/s; 150 personas/h | ficha web; folleto E04 pág. 14 |
| E05 AQUARENA | AquaRacer (multipista) | 360-500 m³/h | 6-15 m | hasta 1.400 personas/h | ficha web (descartado: caudal fuera de escala) |

## TBG-A · tobogán de tubo (tipo body slide cerrado)
- **Altura de salida:** 11 m (A, AquaTube). **Tobera:** cota 112,0 m (1 m sobre la plataforma, hipótesis).
- **Ventana de caudal del caso:** mínimo 25 L/s (A, valor WhiteWater) · diseño 28 L/s (B, punto medio entre 25 y 31,7 L/s) · máximo 33,3 L/s (B, techo 120 m³/h de AQUARENA).
- **Incertidumbre:** el mínimo real depende del producto concreto; la ventana es relativamente estrecha (−10,7 % sobre el diseño). Por eso es el primer tobogán que sale de ventana con desgaste (S01, día 38).
- **Uso:** una persona por bajada; no modelamos la dinámica del usuario ni el canal abierto.

## TBG-B · tobogán de velocidad (tipo speed slide)
- **Altura de salida:** 14 m (C, dentro de 6-20 m de AQUARENA TurboSlide). **Tobera:** cota 115,0 m: es el ramal más exigente en altura.
- **Ventana:** mínimo 19 L/s (A, WhiteWater) · diseño 25 L/s (B, 90 m³/h) · máximo 33,3 L/s (B, 120 m³/h). En un tobogán de velocidad el exceso de agua aumenta la velocidad: tratamos el máximo como límite duro del caso, **no** como requisito normativo.
- **Incertidumbre:** mezcla de dos fabricantes con criterios distintos; sensibilidad en `results/analisis/sensibilidad.json`.

## TBG-C · tobogán familiar ancho (tipo pool sider)
- **Altura de salida:** 6 m (A). **Tobera:** cota 107,0 m.
- **Ventana:** diseño 50 L/s (A) · mínimo 42,5 y máximo 57,5 L/s (C: ±15 %, porque solo hay un dato publicado).
- **Incertidumbre:** la ventana es hipótesis; la sensibilidad ±10/15/20 % no cambia la recomendación con P2 (S03).

## Lo que no sabemos
- La presión que necesita la tobera de alimentación de cada producto (hipótesis 1,5 m, sensibilidad 0,5-3 m).
- Si la certificación DIN EN 1069 citada por AQUARENA impone caudales: no hemos leído la norma.
- La capacidad real por tobogán (usamos 150 usuarios/h solo como orden de magnitud para el arrastre de agua).
