# Datos faltantes y cómo los hemos resuelto

Seguimos la secuencia del encargo: fuente primaria → fuente de la misma familia → cálculo físico (clase B) → hipótesis de ingeniería (clase C) con rango y sensibilidad.

| Dato | Búsquedas hechas | Resolución | Clase | Efecto en el resultado | Cómo cerrarlo |
|---|---|---|---|---|---|
| Presión necesaria en la tobera de alimentación | Fichas WhiteWater, AQUARENA, Polin (sin dato) | 1,5 m | C | 0,5-3 m cambia los caudales base ±1 L/s y el nº de opciones admisibles con P2 (6-10); no cambia la opción recomendada | Ficha de instalación del fabricante o medida en puesta en marcha |
| Ventana de TBG-C | Solo un valor publicado (50 l/s) | ±15 % | C | Sin efecto en la decisión de S03 (sensibilidad 10-20 %) | Manual de operación del producto |
| Altura de TBG-B | Rango 6-20 m (AQUARENA) | 14 m | C | Define el ramal crítico y la altura de bomba | Proyecto real |
| Longitudes y cotas | Parque ficticio | Geometría 3D propia; longitudes por recorrido Manhattan + 2 m | C | Pérdidas de carga del orden de 1-2 m por ramal | Levantamiento topográfico |
| Diámetros interiores | Sin proyecto | Criterio de velocidad 1-2 m/s (práctica de diseño, no norma) | C | Pérdidas; S09 prueba DN200 en el ramal B | Proyecto real |
| Rugosidad envejecida | Manual EPANET da solo tubería nueva | 0,0015-0,10 mm | C | ≤ 0,35 L/s en el caso base | Calibración con medidas |
| K del prefiltro | Sin ficha | 2,0 limpio; colmatación ×5-×80 en IA | C | Señal en PT-ASP | Ficha del filtro |
| Curvas actualizadas de bombas (2024) | Rev. J → 404 | Rev. C (2015) | A (fechada) | Desconocido | Descargar Rev. J o pedir ficha al fabricante |
| Precio de bombas, variador, obra | No hay precios públicos fiables | Rangos hipotéticos | C | Las conclusiones económicas son de orden de magnitud | Pedir ofertas |
| Pérdidas de agua (evaporación, arrastre, lavado) | Sin datos del caso | 4 mm/d, 1 L/usuario, 6 m³/d | C | 11,85 m³/d netos; sensibilidad pendiente de ampliar | Contadores de reposición |
| Datos de campo para calibrar | No encontramos datasets abiertos de parques | Calibración **sintética** (demostración) | — | No hay validación externa | Campaña de medida (ver docs/CALIBRACION_CON_DATOS_REALES.md) |
| Texto de EN 1069, UNE-EN 15288, UNE-EN 13451-3 | Solo fichas AENOR | NORMA_NO_ACCESIBLE | — | Ningún umbral atribuido | Adquirir las normas y revisión profesional |
| Tasa de desgaste de una bomba | Sin datos | 0,4 %/día de altura (S01) | C | El día de detección/fallo depende de ella | Histórico de mantenimiento |
| Precisión de sensores | Sin fichas concretas | 0,5 % (caudal), 0,05-0,08 m (presión), 1 % (potencia) | C | Métricas IA; sensibilidad ×2 y ×3 en el ruido | Fichas de los instrumentos elegidos |
