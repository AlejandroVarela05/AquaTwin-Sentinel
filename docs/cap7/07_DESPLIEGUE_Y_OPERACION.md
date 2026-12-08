# 7. Código, infraestructura y despliegue

Este documento explica dónde está cada parte del código, cómo se pone en marcha el sistema y qué procedimientos existen para operarlo con seguridad (arrancar, parar, hacer copias y restaurarlas). La idea es que otra persona pueda instalar y mantener el gemelo sin depender de nosotros.

## 7.1 Repositorio

Todo el proyecto vive en un único **repositorio**, la carpeta que contiene el código y su historial de cambios, organizado así:

| Carpeta | Contenido |
|---|---|
| `backend/app/aquatwin/` | El núcleo: modelo hidráulico, escenarios, IA, motor de decisión, API web (`api/`) y gemelo en vivo (`live/`) |
| `simulador/` | El activo simulado, es decir, la «planta» que hace de instalación real: su física, su servicio MQTT, su panel local y los parámetros ocultos que el gemelo desconoce |
| `broker/` | El bróker MQTT, el servidor de mensajería que reparte los datos entre la planta y el gemelo, con autenticación, permisos y cifrado |
| `frontend/` | El panel de control web, el visor de la maqueta y las bibliotecas incluidas en el propio proyecto (para que funcione sin Internet) |
| `maqueta/`, `model/`, `config/` | La maqueta digital, el modelo EPANET con su calibración y el catálogo de tags |
| `scripts/` | Programas de apoyo: arranque, parada, copia, restauración, credenciales, campaña de calibración, prueba E2E y generación de matrices |
| `tests/` | Las pruebas automáticas (pytest) |
| `docs/cap7/` | Esta documentación técnica |

**Control de versiones.** Usamos Git, una herramienta que guarda cada cambio del código con su fecha, su autor y su motivo. El historial empieza el **01/12/2026**, y conviene explicar por qué:
- El primer *commit* (cada «foto» guardada del código) recoge el estado del prototipo tras su desarrollo entre el 26 y el 30 de noviembre, periodo en el que todavía no lo versionábamos. **No reconstruimos un historial ficticio** para aparentar lo contrario.
- A partir de ese *commit*, cada corrección se guarda por separado y con su motivo, de modo que se puede seguir la evolución del proyecto.
- Además, hay **integración continua** configurada en `.github/workflows/ci.yml`. El repositorio está publicado en GitHub con todo su historial y es público, de modo que cualquiera puede consultarlo: https://github.com/AlejandroVarela05/AquaTwin-Sentinel. Así, cada vez que se sube código, un servidor Linux ejecuta automáticamente las pruebas, el sistema completo con la prueba E2E y la de seguridad del bróker, y construye la imagen Docker.

## 7.2 Entornos

Un mismo sistema puede funcionar en dos **entornos**, que se eligen con una variable de configuración. El entorno de desarrollo es cómodo para programar y probar, mientras que el de producción es el que se usaría en una instalación real y, por tanto, es más estricto:

| | Desarrollo | Producción |
|---|---|---|
| Variable | `AQUATWIN_ENTORNO=desarrollo` (por defecto) | `AQUATWIN_ENTORNO=produccion` |
| MQTT | Puerto 1883 sin cifrar, solo accesible desde el propio equipo (127.0.0.1), y puerto 8883 cifrado disponible | **Solo el puerto 8883, cifrado con TLS** (`MQTT_TLS=1`) |
| Lectura de la API | Abierta: cualquiera puede consultar (rol LECTOR anónimo) | Exige un token de LECTOR |
| Panel del activo simulado | Publicado en el puerto 8766 | No se publica, ya que en una planta real no existiría |
| Fichero | `docker-compose.yml` | `docker-compose.yml` + `docker-compose.prod.yml` |

## 7.3 Contenedores y orquestación

Un **contenedor** es un paquete que incluye el programa y todo lo que necesita para funcionar (sistema base, bibliotecas, configuración), de forma que se comporta igual en cualquier ordenador. Para ello usamos Docker.

El sistema tiene una única imagen (`Dockerfile`, basada en Python 3.11-slim y ejecutada con un usuario sin privilegios, por seguridad) y tres servicios definidos en `docker-compose.yml`:
- `broker`, el servidor de mensajería;
- `activo`, la planta simulada;
- `gemelo`, el gemelo digital.

El gemelo y el activo esperan a que el bróker esté listo antes de arrancar. Para saberlo, cada servicio tiene una **comprobación de salud** (*healthcheck*): el puerto 1883 en el bróker y `GET /api/health` en el gemelo. Por otro lado, los datos se guardan en dos volúmenes, `secretos` y `lago`, que son espacios de almacenamiento independientes de los contenedores. Así, los datos sobreviven aunque los contenedores se borren y se vuelvan a crear.

```bash
docker compose build
docker compose up -d
docker compose ps
docker compose down          # parada (los volúmenes se conservan)
```

**Resultado de la verificación (01/12/2026, `docs/evidencias/docker_linux.txt`).** Lo probamos con Docker Desktop en contenedores **Linux ARM64**:
- la imagen se construye correctamente;
- **las 106 pruebas pasan dentro del contenedor**, con un usuario sin privilegios, en 3 ejecuciones seguidas (repetido el 08/12/2026 con la suite completa);
- `docker compose up -d` deja el bróker sano, el activo en línea y el gemelo conectado;
- **la prueba de seguridad (7/7) y la E2E (7/7) pasan contra los contenedores**;
- con la configuración de producción, el MQTT va cifrado entre contenedores, la API exige token para leer (responde 401, «no autorizado», si no se aporta) y no quedan expuestos ni el puerto 1883 ni el panel del activo.

Llevar el sistema a Linux fue muy útil, ya que destapó cinco problemas reales que en el equipo de desarrollo no aparecían. Todos están corregidos:
1. WNTR, la biblioteca que conecta Python con EPANET, no ofrece paquete precompilado para ARM64, así que hubo que compilarla.
2. Tampoco incluye la biblioteca EPANET para ARM64, de modo que la compilamos desde el código oficial, comprobando su huella SHA-256 para garantizar que es la versión auténtica.
3. EPANET escribe ficheros temporales en el directorio de trabajo, por lo que el usuario del contenedor necesitaba permisos de escritura.
4. Había una **condición de carrera** entre hilos: cuando dos partes del programa usaban EPANET a la vez, el gemelo podía cerrarse de golpe (ocurrió en 1 de cada 3 ejecuciones). Lo resolvimos con un cerrojo que obliga a usarlo por turnos.
5. El procedimiento de credenciales tenía un círculo vicioso: el gemelo necesitaba las credenciales del bróker y el bróker las del gemelo. Ahora el bróker las genera al arrancar.

Estas pruebas con contenedores se hicieron en nuestro propio ordenador. Después, la integración continua repitió la construcción y el arranque con Docker en una máquina distinta, con procesador x86-64 (§ 7.5).

## 7.4 Procedimientos (probados en el equipo de desarrollo)

Cada operación habitual tiene un procedimiento escrito y probado, para que no dependa de la memoria de nadie:

| Procedimiento | Orden | Qué hace | Verificado |
|---|---|---|---|
| Instalación | `python3 -m venv .venv && .venv/bin/pip install -r requirements.lock && .venv/bin/pip install -e .` | Crea un entorno aislado e instala las dependencias con sus versiones exactas fijadas | Sí, también en una instalación limpia (§ 7.5) |
| Credenciales | `.venv/bin/python scripts/configurar_credenciales.py --tls` | Genera las contraseñas MQTT (guardadas con Argon2, un algoritmo que impide recuperarlas aunque se robe el fichero), los tokens de cada rol y los certificados de pruebas para el cifrado | Sí |
| **Arranque** | `./scripts/arrancar_todo.sh` | Arranca el bróker, después el activo y por último el gemelo, esperando a que cada uno esté listo | Sí (E2E) |
| **Parada** | `./scripts/parar_todo.sh` | Para el gemelo, después el activo (que avisa de que se desconecta) y por último el bróker, de forma ordenada | Sí |
| **Copia de seguridad** | `./scripts/copia_seguridad.sh [destino]` | Copia el lago de datos, el histórico (de forma consistente, aunque el sistema esté escribiendo), la calibración y el catálogo en un `.tar.gz` con su huella SHA-256 | Sí (`docs/evidencias/copia_restauracion.txt`) |
| **Restauración** | `./scripts/restaurar.sh <copia.tar.gz>` | Comprueba la huella de la copia, para el sistema, restaura los datos y lo vuelve a arrancar | Sí (misma evidencia) |
| Recalibración | `.venv/bin/python scripts/campana_calibracion.py` | Ejecuta la campaña de medidas, ajusta, valida y carga la nueva calibración sin parar el gemelo | Sí |
| Pruebas | `.venv/bin/python -m pytest` y `.venv/bin/python scripts/prueba_extremo_a_extremo.py` | Pruebas unitarias, de integración y E2E | Sí |
| Seguridad del bróker | `.venv/bin/python scripts/prueba_broker_acl.py` | 7 comprobaciones de autenticación, cifrado y permisos | Sí |

Los secretos (`config/secretos/`) no se incluyen en la copia general, sino que se guardan aparte y cifrados. Esto se debe a que una copia de datos suele almacenarse en sitios con menos protección. Además, perderlos no es grave, ya que basta con volver a generarlos.

## 7.5 Despliegue en otra máquina

- **Instalación limpia.** Clonamos el repositorio en otra carpeta del mismo equipo, creamos un entorno virtual nuevo, instalamos desde `requirements.lock`, ejecutamos las pruebas y arrancamos el sistema (`docs/evidencias/despliegue_limpio.txt`). Así demostramos que el proyecto no depende de ficheros que estén fuera del repositorio.
- **Contenedores Linux ARM64.** El sistema completo, las pruebas y la E2E funcionan en un sistema operativo distinto del de desarrollo (`docs/evidencias/docker_linux.txt`).
- **Otra máquina: integración continua de GitHub (08/12/2026).** Al subir el repositorio, GitHub lo instaló desde cero en uno de sus servidores (Ubuntu 26.04, procesador x86-64), es decir, en un ordenador, un sistema operativo y una arquitectura distintos de los de desarrollo. Allí pasaron las 106 pruebas, la prueba de seguridad del bróker (7/7), la E2E con el sistema completo en marcha (7/7) y el ciclo de copia y restauración, y además se construyó y levantó la imagen Docker. Ejecución: https://github.com/AlejandroVarela05/AquaTwin-Sentinel/actions/runs/48093589279 (evidencia descargada en `docs/evidencias/ci_github.txt` y `docs/evidencias/ci_github/`). Esta comprobación se repite automáticamente cada vez que se sube un cambio.
- **Criterio del profesor (02/12/2026).** Nos indicó que bastaba con que el sistema funcionara en nuestro equipo (`docs/evidencias/criterio_profesor_despliegue.txt`). Aun así, gracias a la integración continua hemos podido demostrarlo también en otra máquina.
