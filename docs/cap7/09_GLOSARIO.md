# 9. Glosario

| Término | Definición en este proyecto |
|---|---|
| Activo | La zona de tres toboganes. En el prototipo, un **simulador** que la sustituye (`simulador/`) |
| Activo simulado | Proceso que calcula la física con EPANET y unos parámetros **ocultos** al gemelo, añade el error de los instrumentos y publica por MQTT. No es una planta real |
| ACL | Lista de control de acceso: qué usuario puede publicar, suscribirse o recibir en cada tópico MQTT |
| AMFE | Análisis modal de fallos y efectos (`engineering/AMFE_RIESGOS.md`); de él salen los modos de fallo del diagnóstico |
| As-built | Configuración tal como se instaló (número de serie, firmware, calibración). En este proyecto, «N/D (activo ficticio)» |
| Bróker | Servidor MQTT que recibe y reparte los mensajes (`broker/broker.py`) |
| Calidad del dato (Q) | GOOD · UNCERTAIN · BAD. Combina la del origen con la evaluación del gemelo (rango, edad, congelado, desconexión) |
| Calibración | Ajuste de los parámetros del modelo (rugosidad, factor de altura de P1, presión de tobera) para que reproduzca las medidas |
| Clase de dato A/B/C | A: real documentado con fuente; B: derivado reproducible; C: hipótesis o sintético |
| CONOPS | Concepto de operación: para qué sirve el gemelo, a quién y en qué situaciones (documento 1) |
| EPANET 2.2 | Motor de cálculo de redes a presión de la EPA de EE. UU.; motor físico único del gemelo |
| EPS | Simulación en periodo extendido (jornada de 24 h en pasos de 5 min) |
| EWMA | Media móvil exponencialmente ponderada del residuo; suaviza el ruido para detectar desviaciones persistentes |
| Firma de fallo | Vector de residuos normalizado que produce un modo de fallo simulado con EPANET; se compara con el observado |
| Gemelo / sombra digital | Sombra: datos automáticos solo del activo al modelo. Gemelo: también de vuelta. El nuestro es un gemelo con lazo **supervisado** (CONOPS § 1.7) |
| glTF | Formato estándar abierto de modelos 3D (Khronos); `.glb` es su versión binaria |
| Lago de datos | Almacenamiento en bruto e inmutable de todo lo recibido, antes de procesarlo (`data/lake/raw/`) |
| Lazo de retorno | Camino gemelo → activo: recomendación confirmada por el operador → comando MQTT → enclavamientos → ejecución |
| LWT (testamento) | Mensaje que el bróker publica en nombre de un cliente que se desconecta sin despedirse; así sabemos que el activo ha caído |
| M-BOMBA, M-HID, M-DIAG, M-DEC | Modelos de bomba, hidráulico, de diagnóstico y de decisión (documento 6) |
| M0 / M1 / M2 | Detectores comparados: umbrales fijos / residuos físicos + EWMA / bosque aleatorio |
| Maqueta digital | Estructura jerárquica + modelo 3D estándar enlazados con los tags (documento 5) |
| MQTT | Protocolo de mensajería de publicación/suscripción para IoT (versión 3.1.1) |
| QoS 1 | Calidad de servicio MQTT «al menos una vez» |
| Residuo | Medida menos valor esperado por el modelo, dividido por su incertidumbre (σ) |
| Restricción dura | Condición que una opción debe cumplir siempre (ventana de caudal, NPSH, sensores fiables); no se compensa con ahorro energético |
| Retenido (mensaje) | Último mensaje de un tópico que el bróker guarda y entrega a quien se suscribe |
| SSE | Server-Sent Events: suscripción HTTP del panel a la foto del gemelo |
| Tag | Señal con identificador único (p. ej. FT-A, caudal del tobogán A) |
| TCV | Válvula de control de pérdida de carga (válvula de equilibrado en EPANET) |
| UNS | Espacio unificado de nombres: jerarquía de tópicos que refleja la de la planta |
| V/Q/K | Estructura del mensaje: valor, calidad y clave del tag, más la marca temporal de origen |
| Ventana de caudal | Rango de caudal del fabricante dentro del cual el tobogán funciona de forma segura (caso) |
| Verdad oculta | Parámetros del activo simulado que el gemelo no conoce y debe estimar |
