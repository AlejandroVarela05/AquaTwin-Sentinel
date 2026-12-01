# 4. Especificación de interfaces y calidad del dato

Una ficha por sistema externo. La estructura de cada ficha es nuestra: el anexo 10.2 de la guía no estaba disponible y habría que adaptarla si su plantilla difiere. El catálogo completo de tags está en `04b_CATALOGO_TAGS.md`, generado desde `config/catalogo_tags.yaml`.

## 4.1 Ficha IF-E1 · Activo (zona de toboganes) ↔ gemelo

| Campo | Valor |
|---|---|
| Sistema externo | Autómata o pasarela de la sala de bombas. En el prototipo, el **activo simulado** (`simulador/`) |
| Protocolo | MQTT 3.1.1 sobre TCP. TLS 1.2+ en el puerto 8883 (obligatorio en producción); 1883 sin cifrar solo en desarrollo y en 127.0.0.1 |
| Patrón | Publicación/suscripción a través del bróker. Un único conector en el gemelo (`ConectorMQTT`) |
| QoS | 1 (al menos una vez) en medidas, estados y comandos. Los duplicados se toleran: la clave es (tag, t) |
| Retención | Estados, alarmas y `sistema/estado` retenidos (dan la foto inmediata al conectar); medidas sin retener |
| Frecuencia | Todas las señales cada **2 s** (`periodo_publicacion_s`). Volumen ≈ 13,5 mensajes/s ≈ 1,2 millones de mensajes/día |
| Espacio de nombres | `aquapark/galicia/zona-toboganes/<clase>/<tag>`, con clase ∈ {medidas, estados, alarmas}; además `sistema/estado`, `comandos/solicitud` y `comandos/respuesta` (estilo de espacio unificado de nombres, UNS) |
| Codificación | JSON UTF-8 |
| Reloj | Marca temporal en **origen**, UTC, ISO 8601 con milisegundos. En producción, activo y gemelo sincronizados por NTP con la misma fuente; el gemelo vigila el desfase (§ 4.4) |

### 4.1.1 Mensaje de medida/estado: estructura V/Q/K con marca temporal

```json
{"k": "FT-A", "v": 28.04, "q": "GOOD", "t": "2026-11-30T16:23:22.762Z", "u": "L/s", "seq": 704, "src": "planta-sim-01"}
```

| Campo | Significado | Reglas |
|---|---|---|
| `k` (clave) | Identificador del tag del catálogo | Debe existir en el catálogo; si no, el mensaje se rechaza |
| `v` (valor) | Valor numérico en la unidad del catálogo | `null` si el instrumento no da señal |
| `q` (calidad en origen) | `GOOD` · `UNCERTAIN` · `BAD`, como en OPC UA | El gemelo **no la mejora nunca**: solo puede empeorarla |
| `t` | Marca temporal de la medida en origen | ISO 8601 UTC |
| `u`, `seq`, `src` | Unidad, nº de secuencia del emisor, emisor | `seq` permite contar las pérdidas |

*Interpretamos «V/Q/K» como valor / calidad / clave, más la marca temporal. Si la guía define otra cosa con esas letras, hay que ajustar el nombre de los campos en `live/vqk.py`.*

### 4.1.2 Comando (gemelo → activo) y respuesta

```json
{"accion": "aplicar_configuracion", "bombas": ["P2"], "toboganes": ["TBG-A", "TBG-B"], "aislar_ramales": [],
 "tcv_K": {"VE-A": 31.2, "VE-B": 12.7, "VE-C": 89.619}, "id": "9a8cd74e3a", "usuario": "OPERADOR",
 "t": "2026-11-30T16:21:04.201Z", "origen": "gemelo-aquatwin"}
```
```json
{"id": "9a8cd74e3a", "accion": "aplicar_configuracion", "resultado": "EJECUTADO", "motivo": "configuración aplicada",
 "estado": {"bombas": ["P2"], "toboganes": ["TBG-A", "TBG-B"], "aislados": []}, "t": "...", "src": "planta-sim-01"}
```

Acciones admitidas: `aplicar_configuracion` y `rearmar` (este exige `confirmado_en_campo: true`). Cualquier otra acción, cualquier identificador desconocido o cualquier incoherencia (un tobogán abierto con su ramal aislado) da como resultado `RECHAZADO` con su motivo. El activo **no arranca una bomba disparada** (enclavamiento propio). Los valores de `tcv_K` del ejemplo son ilustrativos: los reales los calcula el motor de decisión.

### 4.1.3 Suscripción y acceso a históricos

- **Suscripción del gemelo:** `…/medidas/#`, `…/estados/#`, `…/alarmas/#`, `…/sistema/estado` y `…/comandos/respuesta`. Los estados retenidos dan la foto completa al (re)conectar.
- **Suscripción de los usuarios:** no se conectan al bróker. El panel se suscribe al gemelo por Server-Sent Events (`GET /api/vivo/stream`, una foto por segundo).
- **Históricos:** `GET /api/vivo/historico/{tag}?desde=<ISO>&hasta=<ISO>&limite=<n>` devuelve `[{t, v, q_origen, q, motivo, retrasado}]` desde SQLite. El lago en bruto (`data/lake/raw/AAAA-MM-DD.jsonl`) guarda cada mensaje tal como llegó, para reprocesarlo o auditarlo.

### 4.1.4 Seguridad de la interfaz

| Medida | Implementación | Evidencia |
|---|---|---|
| Autenticación | Usuario y contraseña por servicio. Hash **Argon2** en `config/secretos/mqtt_passwd`, generado por `configurar_credenciales.py`. Sin acceso anónimo | `prueba_broker_acl.txt` |
| Autorización (mínimo privilegio) | `simulador`: publica medidas, estados, alarmas, sistema y respuestas; solo lee `comandos/solicitud`. `gemelo`: lee todo; solo publica `comandos/solicitud`. ACL también en la **entrega** y en los mensajes retenidos | idem, 7/7 OK |
| Cifrado | TLS en 8883 con CA propia de pruebas (`--tls`). En producción, la PKI de la organización | conexión TLS verificada |
| Secretos | Fuera de Git (`.gitignore`); permisos 600; variables de entorno en los contenedores | `.gitignore` |
| Auditoría | Cada comando, recomendación y respuesta queda en `data/lake/auditoria.jsonl` con usuario y hora | `GET /api/vivo/auditoria` |

**Hallazgo de seguridad corregido.** Con la ACL estándar de amqtt 0.12.2, un cliente cuya suscripción se denegaba (SUBACK 0x80) recibía igualmente los mensajes retenidos. Lo detectó nuestra propia prueba. Lo corregimos con un filtro de entrega y un filtro de retenidos (`AclEstricta`, `BrokerSeguro`).

### 4.1.5 Comportamiento ante desconexión del activo

| Situación | Detección | Comportamiento del gemelo | Comportamiento del activo |
|---|---|---|---|
| Caída del activo o de su red | Testamento MQTT (LWT) publicado por el bróker al vencer el keepalive (5 s); o falta de datos durante 3 periodos (6 s) | Todas las señales a **BAD** (`activo_desconectado` / `dato_obsoleto`). Diagnóstico «sin datos fiables». Recomendación **suspendida**. Alerta CRÍTICA al operador. Se muestra el último valor con su edad | Guarda las lecturas en un búfer local (hasta 20 000 mensajes ≈ 25 min) |
| Reconexión | Mensaje `online` retenido y llegada de datos | Vuelve a GOOD. Las lecturas reenviadas van al histórico marcadas `retrasado` y **no sustituyen** al valor actual | Vacía el búfer en orden, con la marca temporal original |
| Caída del bróker o del gemelo | El conector pierde la sesión | Reconexión automática (1-30 s); sesión persistente (QoS 1) | Encola los mensajes (paho) |

Evidencia: E2E-05. Detección en 2,1 s; 7 lecturas reenviadas incorporadas al histórico.

## 4.2 Calidad del dato evaluada por el gemelo

| Regla | Condición | Calidad | Motivo |
|---|---|---|---|
| Sin señal | `v = null` o `q` de origen BAD | BAD | `sin_señal` |
| Rango | v fuera del rango del catálogo | BAD | `fuera_de_rango` |
| Marca temporal | t posterior a la recepción en más de 2 s | UNCERTAIN | `marca_temporal_en_el_futuro` |
| Retraso | t anterior a la recepción en más de 3 periodos | se conserva | `reenviado_tras_corte` (al histórico; no pisa el actual) |
| Congelado | 15 lecturas exactamente iguales seguidas (los instrumentos reales tienen ruido) | UNCERTAIN | `posible_congelado` |
| Obsolescencia | Sin actualización en 3 periodos | BAD | `dato_obsoleto` |
| Activo desconectado | LWT u `offline` | BAD | `activo_desconectado` |
| Coherencia con el modelo | Residuo de un único sensor > 3 veces el del siguiente | se excluye del diagnóstico | diagnóstico `sesgo_sensor` |
| Pérdidas | Saltos en `seq` del mismo emisor (sin contar los retenidos) | contador | `mensajes_perdidos_por_secuencia` |

Solo las señales GOOD entran en el residuo del modelo y en el motor de decisión. Si una señal esencial (FT-A/B/C o PT-HDR) no es GOOD, el motor no recomienda operar (REQ-17).

## 4.3 Ficha IF-E2 · Usuarios ↔ gemelo (API HTTP)

| Campo | Valor |
|---|---|
| Protocolo | HTTP/1.1 (detrás de un proxy TLS en producción); OpenAPI en `/docs` |
| Autenticación | `Authorization: Bearer <token>`. Tokens por rol en `config/secretos/credenciales.env` |
| Roles | **LECTOR**: estado, histórico, alertas, auditoría (en desarrollo, la lectura es abierta). **OPERADOR**: `POST /api/vivo/recomendacion/{id}/aplicar`, `POST /api/vivo/comandos`. **ADMIN**: `POST /api/vivo/calibracion/recargar` |
| Errores | 401 sin token o con token inválido; 403 rol insuficiente; 409 recomendación no vigente o activo fuera de línea; 503 gemelo en vivo no arrancado |
| Evidencia | `test_api_vivo_exige_roles`, E2E-06 (401/403) |

Principales recursos: `/api/vivo/estado`, `/api/vivo/stream`, `/api/vivo/historico/{tag}`, `/api/vivo/catalogo`, `/api/vivo/lago`, `/api/vivo/auditoria`, `/api/modelos/hidraulico/estado`, `/api/modelos/bomba/{ficha}/curva`, `/api/simulate`, `/api/decide`, `/api/scenarios/*`, `/api/aquabot`.

## 4.4 Sincronización temporal

En el prototipo los tres procesos comparten el reloj de la máquina. En producción:
- Activo y gemelo se sincronizan por NTP con la misma fuente de la red OT.
- El gemelo usa siempre la marca **de origen** para el histórico y la de recepción para la obsolescencia.
- Un desfase hacia el futuro de más de 2 s marca UNCERTAIN.
