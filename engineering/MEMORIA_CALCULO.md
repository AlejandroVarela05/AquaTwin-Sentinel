# Memoria de cálculo (independiente de EPANET y contrastada con él)

Todas las cifras de este documento salen de `results/analisis/verificacion.json`, `verificacion_tramos.csv` y `seleccion_bomba.csv`, generados por `aquatwin.analysis` a partir del caso base (`model/base_aquatwin.inp`, instante 13:00). Las fórmulas están implementadas en `backend/app/aquatwin/hydraulics.py` sin usar EPANET.

## 1. Variables y unidades
Caudal Q [L/s] en informes y [m³/s] en fórmulas (1 L/s = 0,001 m³/s = 3,6 m³/h); diámetro interior D [m]; velocidad v [m/s]; altura H [m de columna de agua, m c.a.]; rugosidad absoluta ε [mm]; g = 9,81 m/s²; ρ = 1.000 kg/m³ (base de las curvas del fabricante).

## 2. Ecuaciones
- **Continuidad:** en cada nudo, Σ Q_entrada − Σ Q_salida = caudal del emisor. En el colector: Q_P1 = Q_A + Q_B + Q_C + Q_by-pass.
- **Velocidad media:** v = 4Q/(πD²).
- **Pérdida por fricción (Darcy-Weisbach):** h_f = f·(L/D)·v²/2g, con f de Swamee-Jain (la aproximación explícita de Colebrook-White que usa EPANET en régimen turbulento).
- **Pérdidas singulares:** h_m = K·v²/2g (K de la tabla 3.3 del manual de EPANET: retención 2,5; compuerta 0,2; codo de radio medio 0,8; entrada recta 0,5; te en desvío 1,8).
- **Ecuación de energía (vaso → tobera):** H_bomba = (z_tobera − z_R0) + p_tobera + Σ h_f + Σ h_m.
- **Tobera (emisor):** q = C·p^0,5, con C = Q_diseño/√p_diseño. Para TBG-B: C = 25/√1,5 = 20,41 (L/s)/m^0,5.
- **Bomba:** H(Q) por interpolación lineal de la tabla del fabricante; potencia hidráulica P_h = ρ g Q H; potencia eléctrica P_e = P_h/(η_bomba·η_motor); energía E = Σ P_e·Δt.
- **Fuga:** q = C_d·A·√(2 g p) → C_emisor = 1000·C_d·A·√(2g).

## 3. Ramal crítico TBG-B, a mano (Q_B = 25,04 L/s, Q_P1 = 104,40 L/s)

| Tramo | L [m] | D [mm] | K | Q [L/s] | v [m/s] | h (manual) [m] | h (EPANET) [m] |
|---|---|---|---|---|---|---|---|
| T-ASP (aspiración) | 12,0 | 350 | 2,1 | 104,40 | 1,085 | 0,1545 | 0,1545 |
| PF-01 (prefiltro) | 1,0 | 350 | 2,0 | 104,40 | 1,085 | 0,1224 | 0,1223 |
| CV-P1 (retención + compuerta + codo) | 4,0 | 250 | 3,5 | 104,40 | 2,127 | 0,8550 | 0,8547 |
| T-COL (colector) | 4,0 | 300 | 0,8 | 103,10 | 1,459 | 0,1062 | 0,1063 |
| VS-B (te + compuerta) | 0,5 | 150 | 2,0 | 25,04 | 1,417 | 0,2099 | 0,2098 |
| T-B1 (zanja) | 101,0 | 150 | 2,4 | 25,04 | 1,417 | 1,3096 | 1,3133 |
| T-B2 (montante + retención) | 20,0 | 150 | 4,1 | 25,04 | 1,417 | 0,6302 | 0,6307 |
| VA-B (aislamiento) | 1,0 | 150 | 0,2 | 25,04 | 1,417 | 0,0310 | 0,0310 |
| **Suma sin la válvula de equilibrado** | | | | | | **3,42** | **3,43** |

Altura que necesita el ramal con VE-B totalmente abierta: (115,0 − 100,0) + 1,50 + 3,42 = **19,92 m**. P1 da **23,16 m** a 104,40 L/s (EPANET; la curva del catálogo interpolada a mano da 23,158 m). El sobrante, 3,23 m, lo disipa VE-B: K = 31,6 → 31,6 × 1,417²/19,62 = 3,23 m. La ecuación de energía cierra con un residuo de 2·10⁻⁶ m.

Máxima diferencia entre nuestro cálculo y EPANET en un tramo: **0,042 m**, en el by-pass BP-01 (D = 20 mm, v = 4,1 m/s, h = 22 m: 0,19 %). En los tramos de zanja la diferencia es de 2-4 mm: EPANET evalúa el factor de fricción con su propia implementación y redondeo; la discrepancia es < 0,3 %.

## 4. Selección de la bomba (antes de elegirla, calculamos lo que pide la red)
Con 103 L/s a los toboganes y ~1,3 L/s de by-pass, la red necesita ~19,9-20,1 m. Comparamos tres candidatas con EPANET, equilibrando válvulas para cada una y repitiendo con la red **envejecida** (ε = 0,05 mm y −5 % de altura):

| Candidata | Estado | Q [L/s] | H [m] | η | P_e [kW] | Margen en TBG-B [m] |
|---|---|---|---|---|---|---|
| e-NSC 150-250/300 | nueva | 104,33 | 21,30 | 0,848 | 27,47 | 1,38 |
| e-NSC 150-250/300 | envejecida | 104,16 | 20,25 | 0,847 | 26,09 | **0,12** |
| **e-NSC 150-315/300 (P1)** | nueva | 104,40 | 23,16 | 0,842 | 30,10 | 3,23 |
| **e-NSC 150-315/300 (P1)** | envejecida | 104,23 | 22,03 | 0,842 | 28,59 | **1,89** |
| e-NSC 150-315/370 | nueva | 104,52 | 27,77 | 0,848 | 35,76 | 7,85 |

Elegimos la 150-315/300: es la menor que conserva más de 1 m de margen envejecida. La 150-250/300 ahorraría 2,6 kW nueva, pero se quedaría al límite al envejecer; la 150-315/370 gasta 5,7 kW más para quemar el exceso en las válvulas. El margen que sí tenemos (3,2 m) es justo lo que aprovecha el variador de la alternativa D (S07/S09: P1 a 0,95 de velocidad, 26,93 kW).

## 5. Punto de funcionamiento y potencia del caso base
Q = 104,40 L/s (375,8 m³/h), H = 23,16 m, η_bomba = 0,842 (BEP = 102,5 L/s), η_motor = 0,936 → P_h = 23,72 kW, P_e = 30,10 kW. EPANET informa una potencia media de 30,12 kW con rendimiento combinado 78,67 % (= 84,17 % × 93,6 %). Energía de la jornada (9,5 h de bombeo): **285,99 kWh** (nuestro cálculo) frente a **286,12 kWh** (informe de energía de EPANET): 0,05 % de diferencia, debida a que EPANET promedia por intervalos de informe.

## 6. NPSH y aspiración
NPSH disponible ≈ 10,33 (atmósfera) + 2,72 (presión en J-ASP) − 0,43 (presión de vapor a ~30 ºC) = **12,6 m**, frente a un NPSH requerido de ~2,5 m (+0,5 m de margen del fabricante) a 104 L/s. Hay holgura porque las bombas están 3 m por debajo de la lámina. Lo que **no** podemos comprobar: vórtices y velocidad en las rejillas del sumidero (UNE-EN 13451-3, no leída) y riesgo de atrapamiento: el modelo no tiene ese detalle.

## 7. Balance volumétrico (fuera de EPANET)
ΔV = ∫(Q_retorno − Q_bombeado + Q_reposición − Q_evaporación − Q_arrastre − Q_lavado) dt, con Q_retorno(t) = Q_toberas(t − 60 s) + Q_by-pass(t). La fuga no vuelve. Resultado normal (S06): recirculado 3.570,4 m³/día, pérdidas netas 11,85 m³/día; el nivel baja 2,63 cm al arrancar (agua en tránsito por los canales). Bajar el vaso 20 cm cambia los caudales como máximo 0,18 L/s: la hipótesis de carga constante es válida en operación normal, **no** con una fuga sin reposición (122 cm al cierre).

## 8. Lo que no calculamos
Transitorios (golpe de ariete al parar P1 con retenciones cerradas), flujo en lámina libre de los canales, cavitación local en válvulas estranguladas, dilataciones térmicas, cargas estructurales de torres. Requieren otros modelos o cálculo profesional.
