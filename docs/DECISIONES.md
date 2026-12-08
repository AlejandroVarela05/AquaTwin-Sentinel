# Registro de decisiones

Formato: problema y alternativas · fuentes/restricciones · criterio · prueba y evidencia · resultado · decisión · rechazadas · incertidumbre · qué la cambiaría · siguiente paso.

## D-01 · Zona de tres toboganes como único modelo físico
- **Problema:** modelar todo el parque o una zona. **Fuentes:** encargo §02; no hay planos de un parque real.
- **Criterio:** defendibilidad con datos. **Decisión:** EPANET solo para la zona de tres toboganes; el resto del parque es contexto 3D etiquetado «entorno contextual no simulado».
- **Rechazada:** parque completo (decenas de circuitos sin datos). **Cambiaría si:** tuviéramos planos y fichas de otras atracciones.

## D-02 · Toboganes como «atracciones tipo» con fichas de dos fabricantes
- **Problema:** no hay datos de un producto concreto instalado. **Fuentes:** E03 (WhiteWater, págs. 28-30), E06/E07 (AQUARENA).
- **Prueba:** verificación visual de las tablas (render de página) porque la extracción de texto desordenaba columnas.
- **Decisión:** ventanas de caudal [25-33,3], [19-33,3], [42,5-57,5] L/s con clase por valor. **Incertidumbre:** TBG-C solo tiene un dato (ventana C ±15 %). **Siguiente paso:** ficha de instalación del fabricante.

## D-03 · Vaso como embalse de carga constante; balance fuera de EPANET
- **Problema:** EPANET no puede devolver al vaso el agua que sale por la tobera (canal en lámina libre).
- **Alternativas:** depósito con retorno como demanda negativa fija (no sigue a las bombas); tubería ficticia tobogán-vaso (daría presiones negativas imposibles). **Prueba:** S06, bajar el vaso 20 cm cambia los caudales ≤ 0,18 L/s. **Decisión:** embalse R0 + balance explícito en Python. **Cambiaría si:** hubiera fugas sin reposición (S06: −122 cm) → modelar R0 como depósito.

## D-04 · Toberas como emisores (dependencia de la presión) y no demandas fijas
- **Prueba:** S02/S03, con solo P2 el modelo de demanda fija «sirve» 103 L/s con −11,7 m en las toberas (aviso de EPANET «pump exceeds maximum flow»); con emisores da 72,8 L/s y caudales reales por ramal. **Decisión:** emisores. **Rechazada:** DDA (sesgo de sobrestimar servicio). PDA de EPANET 2.2 no permite superar el caudal de diseño, y necesitamos ver el exceso de caudal (S07).

## D-05 · Retenciones en los montantes (VR-x)
- **Problema detectado en la primera ejecución:** con las bombas paradas, EPANET 2.2 dejaba entrar 51 L/s por las toberas A y B y salir por C («agua mágica»: emisor con presión negativa). **Decisión:** retención en cada montante (componente real habitual) y test `test_bomba_parada_no_hay_agua_magica`. **Consecuencia:** EPANET no permite controlar un tramo CV (error 207), así que la válvula de aislamiento VA-x es un tramo aparte.

## D-06 · By-pass de caudal mínimo BP-01
- **Problema detectado:** con P1 parada y C cerrada, la bolsa de agua entre retenciones quedaba desconectada y EPANET le asignaba 122 m de carga; P2 (cierre 22 m) «no arrancaba». **Decisión:** by-pass DN20 al vaso (protege las bombas si se cierran todos los toboganes). **Coste:** 1,3 L/s (1,2 % del caudal). **Resultado:** cero avisos de EPANET en todos los escenarios.

## D-07 · Selección de P1: Lowara e-NSC 150-315/300
- **Problema:** elegir la bomba después de calcular la altura (≈ 19,9 m a 103 L/s). **Prueba:** `seleccion_bomba.csv`. **Resultado:** 150-250/300 → 0,12 m de margen envejecida; 150-315/300 → 1,89 m; 150-315/370 → 7,85 m con +5,7 kW. **Decisión:** 150-315/300. **Cambiaría si:** la tobera necesitara menos presión (la 150-250 sería suficiente y 2,6 kW más eficiente).

## D-08 · Rendimiento parabólico y motor IE3
- **Fuentes:** η máx. de tabla, BEP de la curva; Reglamento (UE) 2019/1781 cuadro 2. **Prueba:** isolíneas 70/80 % con error < 1,5 puntos; energía nuestra 285,99 vs EPANET 286,12 kWh. **Incertidumbre:** fuera del BEP la parábola es aproximada.

## D-09 · Equilibrado de ramales con TCV calculadas
- **Decisión:** simular la puesta en marcha (iteración EPANET hasta 0,05 L/s). **Resultado:** K = 47,9 / 31,6 / 89,6. **Hallazgo:** al cerrar un ramal, los demás se sobrealimentan (S07: TBG-A 33,9 L/s > 33,3 con A+B): el equilibrado no es «universal».

## D-10 · Escenarios por configuración nueva (sin estado)
- Cada cálculo crea una `ScenarioConfig` nueva; test `test_un_fallo_no_queda_puesto_para_el_siguiente`.

## D-11 · Controles «a las 00:00» como estado inicial
- **Problema detectado:** en un cálculo instantáneo que empieza a las 13:00, un control `AT CLOCKTIME 00:00` no se dispara: la fuga nunca se abría y M1 detectaba 0 % de fugas en la prueba de humo. **Decisión:** escribir esos eventos como estado inicial. **Lección:** probar cada fallo inyectado contra su efecto físico esperado.

## D-12 · Motor de decisión lexicográfico con margen del 5 %
- **Orden:** restricciones duras (ventanas con margen del 5 %, curva y rango de bomba, NPSH, sensores esenciales) → nº de toboganes → potencia → sin intervención. **Rechazada:** suma ponderada (permitiría compensar seguridad con euros). **Sensibilidad:** la opción con P2 (A+B) no cambia con rugosidad, altura de P1/P2, presión de tobera ni ventana de C (`sensibilidad.json`). **Cambiaría si:** pesáramos la capacidad de cada tobogán (C es familiar).

## D-13 · IA: M0 umbrales, M1 residuos físicos, M2 bosque aleatorio (+ Isolation Forest)
- **Criterio:** interpretabilidad y evidencia; división por episodio, 3 réplicas. **Resultado:** F1 0,414 / 0,975 / 0,893 (Isolation Forest 0,025). **Rechazadas:** redes neuronales (sin datos suficientes ni ventaja demostrable); LSTM. **Límite:** M1 usa el mismo modelo que generó los datos → su ventaja es optimista; la calibración sintética muestra 99,7 % de alarmas si el modelo no está calibrado.

## D-14 · AquaBot offline determinista; LLM opcional controlado
- **Problema:** no hay credenciales autorizadas en el repositorio. **Decisión:** plantillas sobre resultados con citas; LLM solo si `AQUABOT_LLM=1`, reformulando, y descartado si introduce cifras nuevas. No lo llamamos «chatbot con modelo fundacional».

## D-15 · Frontend sin Node (Three.js y Chart.js locales, servidos por FastAPI)
- **Problema:** el equipo no tiene Node instalado y la entrega debe ejecutarse en un ordenador nuevo. **Decisión:** HTML + módulos ES + librerías MIT copiadas (`frontend/public/vendor`), sin paso de compilación. **Rechazada:** React + Vite (requiere Node y aporta poco para este tamaño). Funcionalidades conservadas: 3D, 8 pestañas, gráficas, exportación.

## D-16 · PDF con Chromium sin interfaz (Playwright)
- Markdown → HTML → PDF con índice y paginación; el mismo Chromium hace las capturas auténticas y prueba la interfaz.

## D-17 · Economía con CAPEX hipotético y beneficios medidos en servicio
- No hay precios reales; no convertimos horas de tobogán en ingresos sin modelo de demanda. El variador **no** se amortiza en 10 años con nuestros supuestos (VAN −173 a −3.673 €).

---
Decisiones tomadas el 30/11/2026 al contrastar la entrega con la **rúbrica oficial** del proyecto.

## D-18 · Activo simulado con verdad oculta en lugar de reproducir datos grabados
- **Problema:** la rúbrica exige un flujo de datos real y automático del activo (o de su simulador) al gemelo, y un modelo calibrado y validado. **Decisión:** un proceso aparte (`simulador/`) calcula la planta con EPANET y unos parámetros que el gemelo no conoce (rugosidad, desgaste de P1, presión de tobera y un error estructural del prefiltro), añade el error de los instrumentos, publica por MQTT, ejecuta comandos con sus enclavamientos y admite fallos provocados. **Rechazadas:** reproducir ficheros en bucle (sin lazo de retorno ni fallos en directo); usar los mismos parámetros que el gemelo (validación circular).

## D-19 · MQTT con un conector único y el lago antes del procesamiento
- MQTT por su QoS, los mensajes retenidos y el testamento para detectar desconexiones, y porque es el protocolo de la asignatura. Un solo conector por sistema externo: los datos entran y los comandos salen por él. El mensaje se guarda en bruto antes de procesarlo. **Rechazadas:** OPC UA (propuesto para un PLC real), sondeo HTTP.

## D-20 · Lazo de retorno supervisado, no autónomo
- El gemelo propone; una persona con rol OPERADOR confirma; el activo aplica sus propios enclavamientos (no arranca una bomba disparada ni la rearma sin confirmación en campo). Motivo: atracciones con personas y ninguna validación de campo. Consecuencia: «gemelo con lazo supervisado sobre un activo simulado», nivel 4 de 5 en nuestra escala de trabajo.

## D-21 · Validación con datos reales: la curva de la bomba frente al catálogo
- El único dato real disponible es el catálogo del fabricante. Validamos M-BOMBA prediciendo un rodete que no interviene en el ajuste. Declaramos que primero probamos un polinomio cuadrático, que no superó el criterio, antes de elegir el grado por validación cruzada con los datos de calibración.

## D-22 · Bróker amqtt reforzado
- amqtt se instala con `pip` sin privilegios. Nuestra prueba demostró que su ACL entregaba mensajes retenidos a suscripciones denegadas: añadimos un filtro de entrega y otro de retenidos. En producción recomendamos Mosquitto.

## D-23 · Requisitos y matrices generados desde una sola fuente
- `docs/cap7/requisitos.yaml` → fichas, trazabilidad y matriz de verificación con los resultados reales de pytest y de la E2E. Una prueba impide referencias a pruebas inexistentes. Así la documentación no puede contradecir a las pruebas.

## D-24 · EPANET se ejecuta de uno en uno (cerrojo global)
- El toolkit EPANET 2.2 vía WNTR usa la API heredada (un proyecto global). En el gemelo coinciden el ciclo, la recomendación y la API. Serializamos `runner.run` (≈ 10 ms por cálculo: sin impacto práctico). **Rechazada:** un proceso por cálculo (más robusto pero 10-50 veces más lento).

## D-25 · Repositorio sin documentos de terceros
- Catálogos, normas y material docente no se redistribuyen en Git. Se conservan sus fichas (`*.meta.json`: URL, fecha, SHA-256) y el script para descargarlos de nuevo. Las cifras extraídas (CSV con página) sí se versionan.

## D-26 · Integración continua como prueba en «otra máquina»
- `.github/workflows/ci.yml` ejecuta en un *runner* Linux x86-64: pruebas, sistema completo + E2E + ACL, e imagen Docker. Al subir el repositorio, cada push deja evidencia de despliegue en una máquina distinta (REQ-32). Primera ejecución en verde el 08/12/2026: https://github.com/AlejandroVarela05/AquaTwin-Sentinel/actions/runs/48093589279.
