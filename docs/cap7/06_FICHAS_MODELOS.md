# 6. Modelos de comportamiento y diagnóstico: fichas, calibración y validación

## 6.0 Jerarquía de modelos

```
M-BOMBA (componente: curva H-Q de cada bomba)  ──┐
                                                  ├──► M-HID (sistema: EPANET 2.2 de la zona) ──► M-DIAG (residuos + firmas de modos de fallo)
parámetros con procedencia (A/B/C) + calibración ─┘                                         └──► M-DEC (motor de decisión, restricciones duras)
M-VASO (balance de agua del vaso, fuera de EPANET) · M0/M2 (comparación de detectores, fuera de línea)
```

Cada modelo responde a un servicio del CONOPS. Están **encapsulados** como servicio con API: `POST /api/modelos/hidraulico/estado`, `GET /api/modelos/bomba/{P1|P2}/curva`, `/api/decide`, `/api/vivo/estado` (diagnóstico). Cualquier cliente HTTP puede reutilizarlos sin importar el código. No los empaquetamos como FMU (§ 3.10 del diseño).

**Qué datos usamos para validar, sin ambigüedad:**

| Modelo | Datos de calibración | Datos de validación | ¿Reales? |
|---|---|---|---|
| M-BOMBA | Catálogo Lowara, rodetes /450 y /300 | Catálogo Lowara, rodete /370 (no usado en el ajuste) | **Sí: datos publicados por el fabricante** (clase A). No son medidas de nuestra instalación, que es ficticia |
| M-HID | 3 configuraciones medidas en el activo simulado vía MQTT | 4 configuraciones distintas del mismo activo | **No:** activo simulado (sintético), con parámetros ocultos distintos de los del gemelo |
| M-DIAG / M1 | Episodios sintéticos de entrenamiento | Episodios con semillas disjuntas + fallos provocados en el activo | **No** (sintético) |

---

## 6.1 Ficha M-BOMBA · curva H-Q por semejanza

| Campo | Contenido |
|---|---|
| Servicio al que sirve | SRV-5 (selección de bomba y rodete, inversión). SRV-2 (referencia para estimar la pérdida de altura de P1) |
| Entradas | Caudal Q (L/s); diámetro de rodete D (mm) |
| Salidas | Altura H (m) |
| Ecuación | H(Q; D) = r^m · P₃(Q / r^n), con r = D/D₀ y P₃ un polinomio cúbico |
| Parámetros calibrados | Familia e-NSC 150-315 (D₀ = 330 mm): 4 coeficientes del polinomio, **m = 2,12**, **n = 1,20** |
| Elección de la estructura | Grado 3 frente a 2, con validación cruzada «deja uno fuera» **solo en las curvas de calibración** (RMSE LOO grado 2: 1,17 / 1,11 m; grado 3: 0,66 / 0,60 m) |
| Datos de calibración | Catálogo Lowara e-NSC pág. 43: rodetes de 330 mm y 291 mm (17 puntos) |
| Datos de validación (independientes) | Rodete de 310 mm (/370): 9 puntos que no intervienen en el ajuste |
| Métrica declarada y criterio | RMSE (m), sesgo (m), error máximo relativo (%), R². Criterio propio: **error máximo ≤ 5 % de H** |
| Resultado de validación | **RMSE 0,121 m · sesgo −0,04 m · error máx. 0,93 % · R² 0,9994 → ACEPTA** |
| Referencia (afinidad clásica m = 2, n = 1) | Validación en el mismo rodete: RMSE 0,42 m, máx. 3,9 % (acepta). En la familia 125-250 (de 259 a 235 mm): máx. **7,35 % (no acepta)** |
| Rango validado | D entre 291 y 330 mm; Q entre 0 y 154 L/s (rango del catálogo). Fuera de él, extrapolación sin validar |
| Rango nominal de uso | P1 (D = 291 mm) en el punto de trabajo, de 85 a 115 L/s |
| Análisis de errores | El error se concentra en el extremo de caudal alto, donde H cae deprisa (error relativo mayor). Las leyes de afinidad clásicas sobreestiman H al recortar el rodete (sesgo +0,35 a +0,47 m) |
| Límites de validez | Una sola velocidad (1450 rpm, 4 polos, 50 Hz). Sin efecto de la viscosidad ni del desgaste. Los datos del catálogo tienen la tolerancia del ensayo que declara el fabricante (ISO 9906 grado 3B; norma no leída) |
| **Advertencia de independencia** | Primero probamos el polinomio cuadrático, que **no** superó el criterio (máx. 5,84 %). Después adoptamos la regla de elegir el grado por validación cruzada con los datos de calibración. La regla no usa los datos de validación, pero ya los habíamos visto; por eso el resultado es menos independiente de lo que parece. Lo declaramos en `docs/REGISTRO_EJECUCION.md` |
| Evidencias | `results/validacion_modelos/m_bomba_validacion.json` y `.png`; `test_m_bomba_validada_con_datos_reales_de_catalogo` |

![Fig. 5](../../results/validacion_modelos/m_bomba_validacion.png)

*Fig. 5. Validación de M-BOMBA con datos del fabricante. Fuente: catálogo Lowara e-NSC, pág. 43; elaboración propia.*

---

## 6.2 Ficha M-HID · modelo hidráulico de la zona (EPANET 2.2)

| Campo | Contenido |
|---|---|
| Servicio al que sirve | SRV-1 (valor esperado de cada señal); SRV-2 (residuos y firmas); SRV-3 (cada opción del motor de decisión); SRV-5 (escenarios) |
| Entradas | Configuración operativa: bombas en marcha, toboganes abiertos, ramales aislados, K de las válvulas de equilibrado. Física: rugosidad, factor de altura de P1, presión residual de tobera, área de fuga, factor del prefiltro |
| Salidas | Caudales (total, por tobogán, por bomba, fuga), presiones (aspiración, colector, pie de torre), altura y potencia de cada bomba |
| Estructura | Red de 23 tramos: 2 bombas con curva del catálogo, 3 válvulas TCV, emisores en las toberas (q = C·p^0,5), válvulas de retención, bypass DN20. `model/base_aquatwin.inp` |
| Parámetros calibrados | Rugosidad ε, factor de altura de P1, presión de tobera. El factor del prefiltro **no** es calibrable: es un error estructural deliberado |
| Rango nominal | Configuraciones con 1 o 2 bombas y de 1 a 3 toboganes; fuga de 0 a 40 cm² en el ramal A |
| Datos de calibración | Campaña automática (`scripts/campana_calibracion.py`) por la cadena real: API → MQTT → activo → MQTT → histórico. 3 configuraciones con P1 (A+B+C, A+C, B+C), 30 s cada una (~15 lecturas por tag) |
| Datos de validación (independientes) | 4 configuraciones **no** usadas: P1 con A+B; P2 con A+B; P2 con C; P1+P2 con A+B+C |
| Ajuste | Rejilla de 624 combinaciones; mínimo χ² ponderado por la precisión de cada instrumento |
| Resultado | ε = 0,02 mm (identificable solo en el intervalo 0,0015-0,05 mm: **mal identificada**); factor de altura de P1 = 0,96 [0,96-0,96]; presión de tobera = 1,75 m [1,75-1,75]. χ² reducido 0,14 |
| Métrica y criterio (declarados antes de ejecutar) | RMSE en validación: caudal por tobogán ≤ 1,0 L/s; total ≤ 2,0 L/s; presión ≤ 0,5 m; potencia ≤ 1,0 kW |
| Resultado de validación (calibrado) | RMSE FT-A 0,079 · FT-B 0,046 · FT-C 0,046 · FT-TOT 0,081 L/s; PT-HDR 0,029 · PT-A 0,033 · PT-B 0,035 · PT-C 0,050 m; JT-P1 0,062 · JT-P2 0,032 kW → **ACEPTA** |
| Comparación con el modelo nominal (sin calibrar) | Validación: FT-TOT 2,42 L/s; FT-B 1,22 L/s; JT-P2 4,57 kW. Con P1 y P2 en paralelo, el modelo nominal dice que P2 no entrega caudal (su válvula de retención no abre) cuando en realidad entrega 9,1 kW: **el error cambia una conclusión cualitativa** |
| Análisis de errores | Sesgo residual positivo en presión (+0,03 m), compatible con el error estructural del prefiltro, que la calibración no puede representar |
| Límites de validez | Régimen permanente (sin transitorios). La verdad virtual es un simulador construido con EPANET: el modelo y el «activo» comparten estructura, así que **esta validación mide la calibración, no la fidelidad del modelo a la física real** |
| Uso para decidir | Válido para comparar configuraciones del motor de decisión dentro del rango nominal. **No** sirve para certificar que una atracción real puede abrir |
| Evidencias | `results/validacion_modelos/m_hid_calibracion_validacion.json`, `m_hid_errores.csv`, `m_hid_validacion.png`, `model/calibracion_activo.yaml`; `test_m_hid_calibrado_cumple_criterios_en_validacion_independiente` |

![Fig. 6](../../results/validacion_modelos/m_hid_validacion.png)

*Fig. 6. Validación de M-HID en configuraciones no usadas en la calibración. Fuente: campaña de calibración, datos del activo simulado.*

---

## 6.3 Ficha M-DIAG · detección y diagnóstico en vivo (ligado al AMFE)

| Campo | Contenido |
|---|---|
| Servicio | SRV-2 (diagnóstico y alertas a mantenimiento/operación); dispara SRV-3 |
| Entradas | Señales GOOD; configuración leída de los estados; salida de M-HID |
| Salidas | Estado diagnosticado, elemento y ruta en la maqueta, similitud con cada firma, estimaciones (caudal de fuga, altura relativa de P1, margen a la ventana) |
| Método | Residuo r = (y − ŷ)/σ, con σ² = σ²_instrumento + σ²_modelo (RMSE de validación de M-HID). EWMA con λ = 0,2. Alarma si max\|EWMA\| > 2 durante 4 ciclos (8 s). Diagnóstico por la similitud coseno con las firmas que simula M-HID para la configuración actual |
| Modos de fallo cubiertos (AMFE) | Disparo de bomba (alarma del activo); degradación de P1 (−8 % de altura); fuga en el ramal A; prefiltro colmatado; sesgo/deriva de instrumento (un solo residuo dominante); instrumento congelado o sin señal (calidad del dato); «indeterminado» si la similitud es < 0,7 |
| Validación | Prueba: 40 ciclos normales sin alarma; fuga de 20 cm² diagnosticada con estimación < 25 % de error (estimado 22,8 L/s frente a ~23 L/s reales). Sistema desplegado: 0 alarmas en 60 s; fuga diagnosticada en 9,8 s; FT-B congelado detectado en 28 s (15 muestras × 2 s) |
| Límites | Una sola fuga localizable (ramal A); fallos simultáneos solo mediante el diagnóstico diferencial (S05, fuera de línea). Las firmas son lineales alrededor del punto de trabajo |
| Evidencias | `tests/test_vivo.py`, `docs/evidencias/e2e_resultados.json` |

## 6.4 Ficha M1 / M0 / M2 · comparación de detectores (fuera de línea)

| Campo | Contenido |
|---|---|
| Servicio | Justifica la elección de M1 para SRV-2 |
| Datos | 150 episodios de entrenamiento y 100 de prueba por réplica (3 réplicas), con semillas disjuntas y división por episodio; prueba «difícil» con fallos más pequeños. Sintéticos |
| Métrica declarada | F1, precisión, *recall*, falsas alarmas por 100 h, retardo mediano, acierto de diagnóstico |
| Resultados (prueba) | **M1 residuos físicos: F1 0,975**, falsas alarmas 0,07/100 h, retardo 1,5 min, diagnóstico 94,5 %. M2 bosque aleatorio: F1 0,893, diagnóstico 85,5 %. M0 umbrales: F1 0,414. Isolation Forest: F1 0,025 |
| Límite crítico | Sin calibrar, M1 da alarma el **99,7 %** del tiempo de una jornada normal (calibración sintética previa). Su ventaja depende de tener un M-HID calibrado, lo que confirma la jerarquía de modelos |
| Evidencias | `ai/experiments/resultados_ia.json`, `ai/COMPARATIVA_MODELOS.md` |

## 6.5 Ficha M-DEC · motor de decisión

| Campo | Contenido |
|---|---|
| Servicio | SRV-3 |
| Entradas | Bombas disponibles, ramales aislados, fiabilidad de los sensores esenciales, parámetros calibrados |
| Salidas | Decisión (operar con condiciones / PARADA-REVISIÓN), configuración y comando, opciones evaluadas con sus motivos de rechazo |
| Método | Enumeración exhaustiva (bombas × combinaciones de toboganes × reequilibrado), EPANET en cada opción y restricciones duras (ventana de cada tobogán, NPSH, fuga aislada, sensores). Orden: seguridad > nº de toboganes > potencia > menor intervención |
| Validación | Pruebas de propiedades (nunca elige una opción inviable; sin opción admisible, para) y E2E-02 (tras aplicar: A 28,2 y B 24,6 L/s, dentro de sus ventanas de 25-33,3 y 19-33,3 L/s) |
| Límites | Solo configuraciones discretas; no optimiza en continuo las válvulas (usa el reequilibrado de `balancing.py`) |

## 6.6 Revalidación

Ver el plan de sostenimiento (documento 8, § 8.4): recalibrar M-HID cada temporada y tras cualquier cambio físico, y revisar M-BOMBA si se cambia de rodete o de bomba.
