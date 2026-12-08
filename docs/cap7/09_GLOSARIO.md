# 9. Glosario

Este glosario reúne los términos técnicos que aparecen en la documentación, explicados de forma que se puedan entender sin conocimientos previos de gemelos digitales ni de hidráulica. Cuando un término tiene un significado particular en este proyecto, lo indicamos.

| Término | Qué significa en este proyecto |
|---|---|
| Activo | El objeto real que el gemelo representa: la zona de tres toboganes. En el prototipo lo sustituye un **simulador** (`simulador/`), ya que no disponemos de una instalación real |
| Activo simulado | Programa que hace de instalación real. Calcula la física con EPANET usando unos parámetros **ocultos** que el gemelo no conoce, añade el error típico de los instrumentos y publica las medidas por MQTT. No es una planta real, pero obliga al gemelo a trabajar igual que lo haría con una |
| ACL | Lista de control de acceso. Define qué usuario puede publicar, suscribirse o recibir mensajes en cada tópico MQTT, del mismo modo que una lista de invitados define quién entra a cada sala |
| AMFE | Análisis modal de fallos y efectos (`engineering/AMFE_RIESGOS.md`). Es un método para enumerar de forma sistemática qué puede fallar, qué consecuencias tendría y con qué gravedad. De él salen los modos de fallo que el gemelo sabe diagnosticar |
| API | Interfaz de programación. Es la «ventanilla» a través de la cual otros programas (como el panel web) piden datos al gemelo o le envían órdenes |
| As-built | Documentación de la instalación «tal como se construyó»: número de serie, firmware, fecha de calibración, etc. En este proyecto figura como «N/D (activo ficticio)», ya que la instalación no existe |
| Bróker | Servidor MQTT que recibe los mensajes y los reparte a quien los ha pedido, como una oficina de correos (`broker/broker.py`) |
| Calidad del dato (Q) | Etiqueta que acompaña a cada medida e indica cuánto podemos fiarnos de ella: GOOD (buena), UNCERTAIN (dudosa) o BAD (mala). Combina la calidad que declara el instrumento con la evaluación del propio gemelo (si el valor está en rango, si es reciente, si está congelado o si el equipo se ha desconectado) |
| Calibración | Ajuste de los parámetros del modelo (rugosidad, factor de altura de P1 y presión de tobera) para que sus resultados coincidan con las medidas. Es parecido a ajustar una báscula para que marque el peso correcto |
| Clase de dato A/B/C | Clasificación según la procedencia de cada dato. A: real y documentado con su fuente. B: derivado de forma reproducible a partir de datos A. C: hipótesis o dato sintético |
| CONOPS | Concepto de operación. Explica para qué sirve el gemelo, a quién le sirve y en qué situaciones (documento 1) |
| E2E | Prueba de extremo a extremo (*end to end*). Comprueba el sistema completo funcionando, desde el sensor de la planta hasta el usuario y de vuelta |
| EPANET 2.2 | Programa de cálculo de redes de tuberías a presión, desarrollado por la Agencia de Protección Ambiental de EE. UU. (EPA). Es de uso libre y muy extendido, y es el único motor físico del gemelo |
| EPS | Simulación en periodo extendido. En lugar de calcular un único instante, calcula una jornada completa de 24 horas en pasos de 5 minutos |
| EWMA | Media móvil exponencialmente ponderada. Es una media que da más peso a los valores recientes, de modo que suaviza el ruido de las medidas pero reacciona cuando una desviación se mantiene en el tiempo |
| Firma de fallo | El patrón de desviaciones que deja cada tipo de fallo en el conjunto de sensores, calculado simulando ese fallo con EPANET. Funciona como una huella dactilar: el gemelo compara lo que observa con cada firma para saber qué está pasando |
| Gemelo / sombra digital | En una **sombra digital** los datos viajan automáticamente solo del activo al modelo. En cambio, en un **gemelo digital** también vuelven del modelo al activo. El nuestro es un gemelo con lazo **supervisado**, ya que la vuelta siempre pasa por la confirmación del operador (CONOPS § 1.7) |
| glTF | Formato estándar y abierto de modelos 3D, mantenido por el consorcio Khronos. El fichero `.glb` es su versión binaria, en un único archivo |
| Lago de datos | Almacén donde se guarda en bruto, sin modificar, todo lo que se recibe, antes de procesarlo (`data/lake/raw/`). Así, si un procesamiento resulta erróneo, siempre se puede repetir desde el original |
| Lazo de retorno | El camino de vuelta del gemelo al activo: una recomendación que confirma el operador se convierte en un comando MQTT, pasa por los enclavamientos de seguridad y, finalmente, se ejecuta |
| LWT (testamento) | Mensaje que el bróker publica en nombre de un cliente que se desconecta sin despedirse. Gracias a él sabemos que el activo ha caído, en vez de pensar simplemente que «no hay novedades» |
| M-BOMBA, M-HID, M-DIAG, M-DEC | Los modelos de la bomba, hidráulico, de diagnóstico y de decisión (documento 6) |
| M0 / M1 / M2 | Los detectores que comparamos: umbrales fijos / residuos frente al modelo físico suavizados con EWMA / bosque aleatorio (aprendizaje automático) |
| Maqueta digital | La estructura jerárquica de la instalación junto con su modelo 3D estándar, enlazados con los tags (documento 5) |
| MQTT | Protocolo de mensajería ligero, muy usado en el internet de las cosas (IoT), basado en publicar y suscribirse a temas (versión 3.1.1) |
| NPSH | Margen de presión que necesita una bomba en la entrada para que el agua no llegue a hervir por baja presión (cavitación), algo que la dañaría |
| QoS 1 | Nivel de calidad de servicio de MQTT «al menos una vez»: el mensaje se reenvía hasta que se confirma su recepción, de modo que no se pierde, aunque podría llegar duplicado |
| Residuo | La diferencia entre lo que se mide y lo que el modelo esperaba, dividida por su incertidumbre (σ). Un residuo cercano a 0 indica normalidad; uno grande y persistente indica que algo ocurre |
| Restricción dura | Condición que una opción tiene que cumplir siempre (rango de caudal, NPSH, sensores fiables). No se puede compensar con otras ventajas: por mucho que una opción ahorre energía, si incumple una restricción dura se descarta |
| Retenido (mensaje) | El último mensaje de un tópico que el bróker guarda para entregarlo a quien se suscriba más tarde, de modo que un nuevo cliente conoce el estado actual sin esperar a la siguiente medida |
| RMSE | Raíz del error cuadrático medio. Es el error típico de un modelo, expresado en las mismas unidades que la variable |
| SSE | *Server-Sent Events*. Mecanismo por el que el servidor envía actualizaciones al navegador en cuanto se producen, sin que la página tenga que preguntar continuamente |
| Tag | Señal con un identificador único, por ejemplo FT-A, el caudal del tobogán A |
| TCV | Válvula de control de pérdida de carga. Así se representan en EPANET las válvulas de equilibrado, que frenan más o menos el agua para repartir el caudal entre toboganes |
| TLS | Protocolo de cifrado de las comunicaciones, el mismo que protege las páginas web «https». Impide que un tercero lea o modifique los mensajes |
| Token | Clave larga que identifica a un usuario ante la API y determina qué rol tiene (LECTOR, OPERADOR o ADMIN) |
| UNS | Espacio unificado de nombres. Es la jerarquía de tópicos MQTT, que refleja la organización de la planta (parque › zona › sistema › equipo) |
| V/Q/K | Estructura de cada mensaje de medida: valor (V), calidad (Q) y clave del tag (K), junto con la marca de tiempo de origen |
| Ventana de caudal | Rango de caudal que fija el fabricante del tobogán para que funcione de forma segura. Con poca agua los usuarios pueden frenarse; con demasiada, salir despedidos |
| Verdad oculta | Los parámetros del activo simulado que el gemelo no conoce y tiene que estimar mediante la calibración, igual que ocurriría con una instalación real |
