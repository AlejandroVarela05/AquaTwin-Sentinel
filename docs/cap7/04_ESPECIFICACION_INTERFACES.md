# 4. Especificación de interfaces y calidad del dato

Este documento define con precisión **cómo se comunica el gemelo con el exterior** y **cómo decide si puede fiarse de cada dato que recibe**. Ambas cosas son críticas. Si la comunicación no está bien definida, dos sistemas no se entienden; y si no se controla la calidad del dato, el gemelo podría tomar decisiones a partir de lecturas erróneas.

Para cada sistema externo redactamos una **ficha** que resume todo lo necesario para conectarse a él. Por su parte, la lista completa de las 27 señales (el **catálogo de tags**, donde un *tag* es el nombre único de cada señal, como «FT-A» para el caudal del tobogán A) está en el apartado 4b y se genera automáticamente desde `config/catalogo_tags.yaml`.

## 4.1 Ficha IF-E1 · Planta (zona de toboganes) ↔ gemelo

| Campo | Valor y explicación |
|---|---|
| Sistema externo | En una instalación real, el autómata (PLC) o la pasarela de la sala de bombas; en el prototipo, la **planta simulada** (`simulador/`) |
| Protocolo | MQTT 3.1.1 sobre TCP. Con cifrado TLS 1.2 o superior en el puerto 8883 (obligatorio en producción); el puerto 1883, sin cifrar, solo se usa en desarrollo y dentro del propio equipo |
| Patrón de comunicación | Publicación/suscripción a través de un intermediario, el **bróker**: la planta publica sus datos en él y el gemelo se suscribe para recibirlos. En el gemelo, un único conector (`ConectorMQTT`) gestiona toda la comunicación |
| Garantía de entrega (QoS) | Nivel 1, «al menos una vez», en medidas, estados y órdenes: ningún mensaje se pierde, aunque alguno podría llegar repetido. Los duplicados no causan problemas, porque cada lectura se identifica por su señal y su hora |
| Mensajes retenidos | Los estados, las alarmas y `sistema/estado` se publican como **retenidos**: el bróker guarda el último y se lo entrega a quien se conecte después, de modo que el gemelo tiene una foto completa nada más conectarse. Las medidas no se retienen |
| Frecuencia | Todas las señales cada **2 segundos**. Esto supone unos 13,5 mensajes por segundo, es decir, alrededor de 1,2 millones al día |
| Nombres de los temas | `aquapark/galicia/zona-toboganes/<clase>/<tag>`, con clase igual a medidas, estados o alarmas, además de `sistema/estado`, `comandos/solicitud` y `comandos/respuesta`. Esta jerarquía sigue la idea de un **espacio unificado de nombres** (UNS), en el que la estructura de los temas refleja la de la planta |
| Codificación | JSON (texto estructurado) en UTF-8 |
| Reloj | Cada dato lleva la hora en que se midió (hora de **origen**), en UTC y en formato ISO 8601 con milisegundos. En producción, la planta y el gemelo se sincronizarían con la misma fuente horaria (NTP), y aun así el gemelo vigila el desfase (§ 4.4) |

### 4.1.1 Mensaje de medida o de estado: valor, calidad, clave y hora

Cada mensaje sigue una estructura fija que llamamos **V/Q/K**: **v**alor, calidad (*quality*) y clave (*key*), más la hora. Por ejemplo:

```json
{"k": "FT-A", "v": 28.04, "q": "GOOD", "t": "2026-11-30T16:23:22.762Z", "u": "L/s", "seq": 704, "src": "planta-sim-01"}
```

Este mensaje dice que el caudalímetro del tobogán A marcaba 28,04 L/s, con calidad buena, a las 16:23:22.762 (UTC), y que es el mensaje número 704 que envía la planta.

| Campo | Significado | Reglas |
|---|---|---|
| `k` (clave) | Nombre de la señal en el catálogo | Debe existir en el catálogo; si no, el mensaje se rechaza |
| `v` (valor) | Valor numérico, en la unidad del catálogo | Vale `null` si el instrumento no da señal |
| `q` (calidad en origen) | `GOOD` (fiable) · `UNCERTAIN` (dudosa) · `BAD` (errónea), igual que en el estándar industrial OPC UA | El gemelo **nunca la mejora**: solo puede empeorarla si detecta un problema |
| `t` | Hora a la que se tomó la medida | Formato ISO 8601, en UTC |
| `u`, `seq`, `src` | Unidad, número de secuencia y emisor | El número de secuencia permite contar los mensajes perdidos, ya que si salta de 704 a 707 faltan dos |

### 4.1.2 Orden del gemelo a la planta y respuesta

Cuando el operador aplica una recomendación, el gemelo envía una orden como esta:

```json
{"accion": "aplicar_configuracion", "bombas": ["P2"], "toboganes": ["TBG-A", "TBG-B"], "aislar_ramales": [],
 "tcv_K": {"VE-A": 31.2, "VE-B": 12.7, "VE-C": 89.619}, "id": "9a8cd74e3a", "usuario": "OPERADOR",
 "t": "2026-11-30T16:21:04.201Z", "origen": "gemelo-aquatwin"}
```

Y la planta responde así:

```json
{"id": "9a8cd74e3a", "accion": "aplicar_configuracion", "resultado": "EJECUTADO", "motivo": "configuración aplicada",
 "estado": {"bombas": ["P2"], "toboganes": ["TBG-A", "TBG-B"], "aislados": []}, "t": "...", "src": "planta-sim-01"}
```

Solo se admiten dos acciones:
- `aplicar_configuracion`: qué bombas, qué toboganes y qué ajuste de válvulas;
- `rearmar`: volver a habilitar una bomba cuya protección saltó, lo que además exige `confirmado_en_campo: true`.

Cualquier otra acción, cualquier nombre desconocido o cualquier incoherencia (por ejemplo, abrir un tobogán cuyo ramal está aislado) recibe la respuesta `RECHAZADO` con su motivo. Asimismo, la planta **no arranca una bomba cuya protección ha saltado**, ya que es uno de sus enclavamientos propios. Los valores de ajuste del ejemplo son ilustrativos; los reales los calcula el motor de decisión.

### 4.1.3 Suscripción y acceso al histórico

- **El gemelo se suscribe** a `…/medidas/#`, `…/estados/#`, `…/alarmas/#`, `…/sistema/estado` y `…/comandos/respuesta`. El símbolo `#` significa «todo lo que cuelgue de aquí». Gracias a los estados retenidos, tiene la foto completa nada más conectarse o reconectarse.
- **Los usuarios no se conectan al bróker**, sino al gemelo. El panel recibe del gemelo una foto actualizada cada segundo mediante SSE (*Server-Sent Events*, una técnica que permite al servidor enviar datos al navegador de forma continua) en `GET /api/vivo/stream`.
- **El histórico** se consulta con `GET /api/vivo/historico/{tag}?desde=<hora>&hasta=<hora>&limite=<n>`. Para cada lectura devuelve su hora, el valor, la calidad en origen, la calidad evaluada por el gemelo, el motivo y si llegó con retraso. Además, el lago en bruto (`data/lake/raw/AAAA-MM-DD.jsonl`) conserva cada mensaje exactamente como llegó, por si hay que volver a procesarlo o auditarlo.

### 4.1.4 Seguridad de la interfaz

| Medida | Cómo está implementada | Evidencia |
|---|---|---|
| Autenticación (comprobar quién es quién) | Cada servicio tiene su usuario y contraseña. Las contraseñas se guardan cifradas con **Argon2**, un algoritmo diseñado para que no se puedan descifrar, en `config/secretos/mqtt_passwd`, generado por `configurar_credenciales.py`. No se admiten usuarios anónimos | `prueba_broker_acl.txt` |
| Autorización por mínimo privilegio (cada uno solo puede lo imprescindible) | La cuenta de la planta solo puede publicar medidas, estados, alarmas, su estado y las respuestas, y solo puede leer `comandos/solicitud`. La cuenta del gemelo puede leerlo todo, pero solo publicar en `comandos/solicitud`. Estos permisos (ACL, listas de control de acceso) se aplican también en la **entrega** y en los mensajes retenidos | La misma evidencia, 7/7 correctas |
| Cifrado | TLS en el puerto 8883, con una autoridad certificadora propia para pruebas (`--tls`); en producción se usarían los certificados de la empresa | Conexión cifrada verificada |
| Secretos | Fuera del control de versiones (`.gitignore`), con permisos de lectura solo para su propietario y pasados como variables de entorno a los contenedores | `.gitignore` |
| Auditoría | Cada orden, recomendación y respuesta queda registrada en `data/lake/auditoria.jsonl` con el usuario y la hora | `GET /api/vivo/auditoria` |

**Un fallo de seguridad que encontramos y corregimos.** Con el control de permisos estándar de amqtt 0.12.2, un cliente al que se le denegaba una suscripción seguía recibiendo los mensajes retenidos. Por tanto, podía leer datos a los que no tenía derecho. Lo detectó nuestra propia prueba de seguridad y lo solucionamos añadiendo un filtro en la entrega de mensajes y otro en los retenidos (`AclEstricta` y `BrokerSeguro`). Después repetimos la prueba con resultado correcto.

### 4.1.5 Qué ocurre si se desconecta la planta

Uno de los puntos clave de una interfaz es su comportamiento ante una desconexión. MQTT ofrece para ello el **testamento** (en inglés, *Last Will and Testament*, LWT): un mensaje que cada cliente deja preparado en el bróker al conectarse y que el bróker publica automáticamente si ese cliente desaparece sin despedirse. Así, el gemelo se entera de inmediato de que la planta se ha caído.

| Situación | Cómo se detecta | Qué hace el gemelo | Qué hace la planta |
|---|---|---|---|
| Se cae la planta o su red | El bróker publica el testamento al vencer el plazo de 5 s sin noticias, o los datos dejan de llegar durante 3 periodos (6 s) | Marca todas las señales como erróneas (`activo_desconectado` o `dato_obsoleto`), pone el diagnóstico en «sin datos fiables», **suspende** la recomendación y lanza una alerta CRÍTICA al operador. Sigue mostrando el último valor con su antigüedad | Guarda sus lecturas en una memoria temporal (hasta 20 000 mensajes, unos 25 minutos) |
| Vuelve la conexión | Llega el mensaje «online» retenido y vuelven los datos | Los datos vuelven a ser fiables (GOOD). Las lecturas reenviadas se añaden al histórico marcadas como `retrasado` y **no sustituyen** al valor actual | Vacía su memoria en orden, con la hora original de cada lectura |
| Se cae el bróker o el gemelo | El conector pierde la conexión | Se reconecta solo, esperando de 1 a 30 segundos, y recupera la sesión | Encola los mensajes hasta que vuelve la conexión |

Lo hemos comprobado en la prueba de extremo a extremo E2E-05: la desconexión se detectó en unos 2 segundos y las lecturas reenviadas se incorporaron correctamente al histórico.

## 4.2 Calidad del dato evaluada por el gemelo

Además de la calidad que indica la planta, el gemelo aplica sus propias reglas para decidir si se fía de cada dato:

| Regla | Condición | Calidad resultante | Motivo registrado |
|---|---|---|---|
| Sin señal | El valor es `null` o la planta ya lo marca como erróneo | BAD | `sin_señal` |
| Rango | El valor está fuera del rango del instrumento según el catálogo | BAD | `fuera_de_rango` |
| Hora imposible | La hora del dato es más de 2 s posterior a su recepción | UNCERTAIN | `marca_temporal_en_el_futuro` |
| Retraso | El dato llega más de 3 periodos tarde | Se conserva | `reenviado_tras_corte` (va al histórico sin sustituir el valor actual) |
| Lectura congelada | 15 lecturas exactamente iguales seguidas, algo imposible en un instrumento real, que siempre tiene algo de ruido, salvo en el mínimo de escala | UNCERTAIN | `posible_congelado` |
| Antigüedad | Sin actualización en 3 periodos (6 s) | BAD | `dato_obsoleto` |
| Planta desconectada | Llega el testamento o un «offline» | BAD | `activo_desconectado` |
| Incoherencia con el modelo | Un único sensor se separa del modelo tres veces más que el siguiente | Se excluye del diagnóstico | diagnóstico `sesgo_sensor` |
| Pérdidas | Saltos en el número de secuencia (sin contar los retenidos ni los reenviados) | Contador | `mensajes_perdidos_por_secuencia` |

**Consecuencia práctica:** solo las señales fiables (GOOD) entran en el cálculo de residuos y en el motor de decisión. Si una señal esencial, como el caudal de un tobogán (FT-A/B/C) o la presión del colector (PT-HDR), no es fiable, el motor no recomienda operar (requisito REQ-17), puesto que no podría comprobar que los toboganes están dentro de su rango seguro.

## 4.3 Ficha IF-E2 · Usuarios ↔ gemelo (API web)

| Campo | Valor |
|---|---|
| Protocolo | HTTP/1.1, detrás de un proxy con cifrado TLS en producción. La documentación de todas las funciones se genera automáticamente (OpenAPI) y está en `/docs` |
| Autenticación | Cabecera `Authorization: Bearer <clave>`, con claves por rol guardadas en `config/secretos/credenciales.env` |
| Roles | **LECTOR**: consulta el estado, el histórico, las alertas y la auditoría (en desarrollo, la lectura es abierta). **OPERADOR**: además, aplica recomendaciones y envía órdenes (`POST /api/vivo/recomendacion/{id}/aplicar`, `POST /api/vivo/comandos`). **ADMIN**: además, recarga la calibración (`POST /api/vivo/calibracion/recargar`) |
| Errores | 401: falta la clave o no es válida; 403: el rol no tiene permiso; 409: la recomendación ya no está vigente o la planta está desconectada; 503: el gemelo en vivo no está en marcha |
| Evidencia | `test_api_vivo_exige_roles` y la prueba E2E-06 (401 sin clave, 403 con el rol LECTOR al intentar enviar una orden) |

Las principales funciones disponibles son `/api/vivo/estado`, `/api/vivo/stream`, `/api/vivo/historico/{tag}`, `/api/vivo/catalogo`, `/api/vivo/lago`, `/api/vivo/auditoria`, `/api/modelos/hidraulico/estado`, `/api/modelos/bomba/{ficha}/curva`, `/api/simulate`, `/api/decide`, `/api/scenarios/*` y `/api/aquabot`.

## 4.4 Sincronización temporal

Que todos los relojes coincidan es imprescindible para comparar datos. En el prototipo, los tres procesos comparten el reloj del mismo equipo, así que el problema no se da. En una instalación real, en cambio, se procedería así:
- la planta y el gemelo se sincronizarían con la misma fuente horaria de la red industrial (protocolo NTP);
- el gemelo usaría siempre la hora **de origen** para el histórico y la de recepción para calcular la antigüedad de cada dato;
- un dato con una hora más de 2 segundos posterior a la actual se marcaría como dudoso (UNCERTAIN), ya que revela un reloj mal ajustado.
