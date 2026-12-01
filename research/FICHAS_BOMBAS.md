# Fichas de bombas

Fuente única de curvas: **catálogo técnico Lowara e-NSC 50 Hz (Xylem), cód. 191002953 Rev. C, 03/2015** (`B02_LOWARA_ENSC_2015_DE`, SHA-256 en `research/FUENTES.csv`). Prestaciones según ISO 9906:2012 grado 3B, rodete de fundición, 4 polos (~1.450 rpm), agua a ρ = 1,0 kg/dm³ y ν = 1 mm²/s. La tabla de la página 43 se extrae con `scripts/extract_lowara_tables.py` a `data/processed/lowara_ensc_4p50_qh.csv` (54 puntos, 6 modelos). Las curvas gráficas de las páginas 104, 108 y 109 se usaron para contrastar la extracción y para leer el punto de mejor rendimiento (BEP) y el NPSH requerido.

> Elegimos la bomba **después** de calcular la altura que pide la red (engineering/MEMORIA_CALCULO.md, §4): con 103 L/s, el ramal crítico TBG-B necesita ~20 m de altura de bomba con las válvulas de equilibrado abiertas.

| Opción | P2 nominal | Ø rodete | η hidráulica máx. | Q_BEP | H a 102,5 L/s | Papel en el proyecto |
|---|---|---|---|---|---|---|
| e-NSC 150-250/300 | 30 kW | 282 mm | 86,2 % | ~120 L/s (pág. 108) | 21,5 m | **Descartada** para P1: margen de solo 0,12 m en TBG-B si envejece (ε = 0,05 mm y −5 % de altura) |
| **e-NSC 150-315/300** | 30 kW | 291 mm | 84,2 % | 102,5 L/s (pág. 109) | 23,5 m | **P1** (y P3, alternativa B): margen 3,23 m nueva y 1,89 m envejecida |
| e-NSC 150-315/370 | 37 kW | 310 mm | 85,1 % (pág. 109) | ~111 L/s | 28,1 m | **Descartada**: +5,7 kW para un margen (7,85 m) que se quema en las válvulas |
| **e-NSC 125-250/150** | 15 kW | 259 mm | 88,3 % | ~69-71 L/s (pág. 104) | (fuera de curva) | **P2**, reserva existente menor (hipótesis del caso) |
| e-NSC 125-250/110 | 11 kW | 235 mm | 86,3 % | — | — | Extraída como referencia, no usada |

Resultados de la comparación: `results/analisis/seleccion_bomba.csv` (EPANET + equilibrado de válvulas para cada candidata).

## Datos que usamos de cada bomba
- **Curva Q-H:** puntos de la tabla (clase A). EPANET exige alturas estrictamente decrecientes: eliminamos los puntos de «meseta» repetidos (p. ej. 27,7 m a 0 y a 33,8 L/s en P1); el error máximo introducido es < 0,1 m.
- **Rendimiento:** η(Q) = η_máx·(2x − x²), x = Q/Q_BEP (clase B). Contraste con las isolíneas 70 % y 80 % de la pág. 109: error < 1,5 puntos (`tests/test_hydraulics.py`).
- **Motor:** el catálogo declara motores IE3. Usamos el mínimo IE3 del Reglamento (UE) 2019/1781, cuadro 2: 93,6 % (30 kW) y 92,1 % (15 kW). Un motor real puede ser algo mejor.
- **NPSH requerido:** lectura visual de las curvas (±0,3 m) más 0,5 m de margen recomendado por el fabricante. Con aspiración en carga (bombas 3 m bajo la lámina), el NPSH disponible (~12,6 m) supera con holgura el requerido (~2,5-3 m).
- **Rango operativo:** 0,3-1,25·Q_BEP (hipótesis C) y nunca más allá del último punto tabulado.

## Por qué no otros fabricantes
- **KSB, Grundfos, ESPA:** sus curvas públicas están en gráficos o configuradores web; no encontramos una tabla descargable con puntos Q-H en el tiempo disponible. Preferimos una fuente con tabla numérica y curva contrastable a digitalizar gráficos de varias marcas.
- **Rev. J (2024) del mismo catálogo:** la URL del buscador devolvió 404. Si los valores han cambiado, habría que repetir `scripts/run_validation.py` con el nuevo CSV.
