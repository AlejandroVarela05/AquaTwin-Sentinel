# 7. Código, infraestructura y despliegue

## 7.1 Repositorio

| Carpeta | Contenido |
|---|---|
| `backend/app/aquatwin/` | Núcleo: modelo, escenarios, IA, decisión, API (`api/`), gemelo en vivo (`live/`) |
| `simulador/` | Activo simulado (planta, servicio MQTT, panel local, verdad oculta) |
| `broker/` | Bróker MQTT con autenticación, ACL y TLS |
| `frontend/` | Dashboard, visor de la maqueta y bibliotecas incluidas (vendored) |
| `maqueta/`, `model/`, `config/` | Maqueta, modelo EPANET + calibración, catálogo de tags |
| `scripts/` | Arranque, parada, copia, restauración, credenciales, campaña de calibración, E2E, matrices |
| `tests/` | Pruebas automáticas (pytest) |
| `docs/cap7/` | Esta documentación técnica |

**Control de versiones: PENDIENTE.** La rúbrica pide historial significativo desde el inicio. El repositorio **no** tiene commits: el asistente no hace commits sin permiso expreso del equipo. Que el historial no refleje el desarrollo es una limitación real que declaramos en lugar de simularla. Recomendación: inicializar Git ya, con un primer commit del estado actual y commits pequeños a partir de ahí (ver PENDIENTES).

## 7.2 Entornos

| | Desarrollo | Producción |
|---|---|---|
| Variable | `AQUATWIN_ENTORNO=desarrollo` (por defecto) | `AQUATWIN_ENTORNO=produccion` |
| MQTT | 1883 sin cifrar en 127.0.0.1 (y 8883 TLS disponible) | **Solo 8883 TLS** (`MQTT_TLS=1`) |
| Lectura de la API | Abierta (rol LECTOR anónimo) | Exige token LECTOR |
| Panel del activo simulado | Publicado en 8766 | No publicado (en una planta real no existe) |
| Fichero | `docker-compose.yml` | `docker-compose.yml` + `docker-compose.prod.yml` |

## 7.3 Contenedores y orquestación

Una imagen (`Dockerfile`, Python 3.11-slim, usuario sin privilegios) y tres servicios en `docker-compose.yml`: `broker`, `activo` y `gemelo`. El gemelo y el activo esperan a que el bróker esté sano. Hay *healthchecks* (puerto 1883; `GET /api/health`). Volúmenes: `secretos` y `lago` (los datos sobreviven a los contenedores).

```bash
docker compose build
docker compose run --rm gemelo python scripts/configurar_credenciales.py --tls   # solo la primera vez
docker compose up -d
docker compose ps
docker compose down          # parada (los volúmenes se conservan)
```

**Estado de verificación:** en la máquina de desarrollo no hay Docker instalado, así que **la imagen y el compose no se han construido ni probado**. Lo declaramos en la matriz de verificación. El despliegue que sí está probado es el de los scripts sin contenedores (§ 7.4), que ejecutan exactamente los mismos procesos.

## 7.4 Procedimientos (probados en la máquina de desarrollo)

| Procedimiento | Orden | Qué hace | Verificado |
|---|---|---|---|
| Instalación | `python3 -m venv .venv && .venv/bin/pip install -r requirements.lock && .venv/bin/pip install -e .` | Dependencias fijadas | Sí (desarrollo); en limpio, ver § 7.5 |
| Credenciales | `.venv/bin/python scripts/configurar_credenciales.py --tls` | Contraseñas MQTT (Argon2), tokens por rol, CA y certificado de pruebas | Sí |
| **Arranque** | `./scripts/arrancar_todo.sh` | Bróker → activo → gemelo, esperando a cada puerto | Sí (E2E) |
| **Parada** | `./scripts/parar_todo.sh` | Gemelo → activo (publica «offline») → bróker, con TERM y espera | Sí |
| **Copia de seguridad** | `./scripts/copia_seguridad.sh [destino]` | Lago + histórico (copia consistente con la API *backup* de SQLite) + calibración + catálogo; `.tar.gz` + SHA-256 | Sí (`docs/evidencias/copia_restauracion.txt`) |
| **Restauración** | `./scripts/restaurar.sh <copia.tar.gz>` | Verifica SHA-256, para, restaura y vuelve a arrancar | Sí (idem) |
| Recalibración | `.venv/bin/python scripts/campana_calibracion.py` | Campaña, ajuste, validación y recarga en caliente | Sí |
| Pruebas | `.venv/bin/python -m pytest` y `.venv/bin/python scripts/prueba_extremo_a_extremo.py` | Unitarias, de integración y E2E | Sí |
| Seguridad del bróker | `.venv/bin/python scripts/prueba_broker_acl.py` | 7 comprobaciones de autenticación, TLS y ACL | Sí |

Los secretos (`config/secretos/`) no van en la copia general: se guardan aparte y cifrados con la herramienta corporativa. Perderlos solo obliga a regenerarlos.

## 7.5 Despliegue en otra máquina

- **Probado:** clonado limpio en otra carpeta de la misma máquina, con entorno virtual nuevo, instalación desde `requirements.lock`, pruebas y arranque (`docs/evidencias/despliegue_limpio.txt`). Esto demuestra que no dependemos de ficheros fuera del repositorio.
- **Sin probar en otra máquina física:** es la acción **REQ-32** de las personas del equipo. Pasos y casilla de registro en `docs/PENDIENTES.md`.
