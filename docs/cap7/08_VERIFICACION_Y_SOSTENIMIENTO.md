# 8. Verificación, validación y plan de sostenimiento

Antes de empezar conviene distinguir dos palabras que a menudo se confunden:
- **verificar** es comprobar que el sistema hace lo que dicen los requisitos («¿lo hemos construido bien?»);
- **validar** es comprobar que lo que hace sirve y se parece a la realidad («¿hemos construido lo correcto?»).

Este documento explica cómo hemos hecho ambas cosas y, a continuación, cómo se mantendría el gemelo en funcionamiento a lo largo del tiempo, que es lo que llamamos **sostenimiento**.

## 8.1 Estrategia

Las pruebas se organizan por niveles, de lo más pequeño a lo más grande. Esto se debe a que, si una pieza falla por separado, es mucho más fácil encontrar el error que si se descubre con todo el sistema en marcha:

| Nivel | Qué se comprueba | Cómo | Dónde |
|---|---|---|---|
| Unidad / componente | Cada pieza por separado: hidráulica, red, procedencia de los datos, decisión, calidad del dato, lago de datos y enclavamientos | pytest (`tests/`) | En local, sin red |
| Integración | Que el activo y el gemelo se entienden, usando el mismo formato de mensaje pero sin red de por medio (`test_vivo.py`) | pytest | En local |
| Sistema (E2E, de extremo a extremo) | El recorrido completo: activo → MQTT → conector → modelo → servicio → usuario → comando → activo | `scripts/prueba_extremo_a_extremo.py` con el sistema desplegado | En local, con 3 procesos |
| Seguridad | Autenticación, cifrado TLS y permisos de acceso (ACL) | `scripts/prueba_broker_acl.py` y `test_api_vivo_exige_roles` | En local |
| Validación de modelos | M-BOMBA con datos del fabricante; M-HID con configuraciones independientes; M1 con episodios separados | Documento 6 | En local |
| Despliegue | Instalación desde cero, arranque, copia y restauración | `scripts/prueba_despliegue_limpio.sh` | En una carpeta limpia del mismo equipo |

## 8.2 Matriz de verificación

La matriz completa recoge, para cada uno de los 32 requisitos, el método, el lugar, el criterio, las evidencias y el resultado. No la escribimos a mano, sino que se **genera automáticamente** a partir de los resultados reales de las pruebas: ver `08b_MATRIZ_VERIFICACION.md` y `matriz_verificacion.csv`. Gracias a ello, la documentación no puede decir que algo funciona si las pruebas dicen lo contrario.

## 8.3 Puntos con matices: análisis y acciones

Todos los requisitos se cumplen. Aun así, por transparencia, recogemos aquí los aspectos que conviene matizar y lo que haríamos en una siguiente fase:

| Aspecto | Situación | Causa | Acción propuesta | Responsable | Plazo |
|---|---|---|---|---|---|
| REQ-32 Despliegue en otra máquina | **CUMPLE**: probado en otra máquina el 08/12/2026 | — | La integración continua de GitHub lo instala y lo prueba desde cero en cada push (Ubuntu x86-64): 106 pruebas, bróker 7/7, E2E 7/7, copia y restauración, y Docker (https://github.com/AlejandroVarela05/AquaTwin-Sentinel/actions/runs/48093589279) | Nicolás Bentosinos Bouchot | Continuo, en cada push |
| Contenedores | **Probados** en Linux ARM64 (01/12/2026 y 08/12/2026) y en x86-64 en la integración continua (08/12/2026) | — | Mantener la construcción de la imagen en la integración continua | Alejandro Varela García | Continuo, en cada push |
| Historial de versiones | Disponible desde el 01/12/2026 (antes no se versionaba) | El desarrollo inicial no se guardó en Git | Mantener cambios pequeños y bien explicados, sin reconstruir un historial ficticio | Equipo | Continuo |
| REQ-06 Validación de M-HID | CUMPLE, pero frente al **simulador** | No disponemos de una instalación real | Si se consiguen datos de una instalación real, repetir la campaña (`campana_calibracion.py` admite cualquier fuente que publique el mismo catálogo de tags) | — | Fuera del alcance académico |
| Contraste del concepto de operación | No se ha hecho con usuarios externos | Requiere entrevistar a profesionales ajenos al equipo (un jefe de mantenimiento, un socorrista jefe) | Entrevista breve siguiendo el guion del documento 1, § 1.10 | Equipo | Siguiente fase del proyecto |

## 8.4 Plan de sostenimiento

Un gemelo digital no se instala y se olvida: los equipos se desgastan, los sensores pierden precisión, el software necesita actualizaciones y la normativa cambia. Por eso definimos quién hace qué y cada cuánto tiempo.

### Usuarios y roles

El sistema tiene tres roles técnicos, de menor a mayor permiso, y cada uno se asigna a un tipo de persona:

| Rol (sistema) | Persona tipo | Puede | Responsable de |
|---|---|---|---|
| LECTOR | Socorrista jefe, dirección | Consultar el estado, el histórico y las alertas | — |
| OPERADOR | Operador de la sala de bombas (por turnos) | Además, aplicar recomendaciones y enviar comandos | Confirmar en campo antes de rearmar un equipo y registrar las incidencias |
| ADMIN | Administrador del gemelo (técnico de mantenimiento designado) | Además, recargar la calibración y gestionar credenciales y copias | Disponibilidad, copias, recalibración y cambios |
| Responsable de calidad del agua | Técnico del titular del vaso | Rol LECTOR, y además recibe las alertas relacionadas con el RD 742/2013 | Decidir el cierre del vaso |

### Periodicidades concretas

| Tarea | Periodicidad | Responsable | Procedimiento / criterio |
|---|---|---|---|
| Revisar las alertas activas y las incidencias del turno | Cada turno | Operador | Panel «En vivo»; cada incidencia con fecha, tag y acción tomada |
| Comprobar la salud del sistema (`/api/health`, mensajes perdidos, antigüedad de los datos) | Diaria | Administrador | Mensajes perdidos según el número de secuencia = 0; antigüedad de los datos < 6 s |
| Copia de seguridad | Diaria (automática con `cron`, el programador de tareas del sistema) y antes de cada cambio | Administrador | `copia_seguridad.sh`; conservar 30 copias diarias y 12 mensuales |
| Prueba de restauración | Trimestral | Administrador | `restaurar.sh` en un entorno de pruebas; debe recuperarse el mismo número de lecturas. Una copia que nunca se ha probado a restaurar no ofrece ninguna garantía |
| Prueba de seguridad del bróker | Tras cada cambio de configuración, y trimestral | Administrador | `prueba_broker_acl.py` con 7/7 |
| Rotación de credenciales y tokens | Semestral, o inmediata si alguna se ve comprometida | Administrador | `configurar_credenciales.py --forzar` y entrega de las nuevas credenciales |
| Calibración de instrumentos (certificados) | Anual, o según indique el fabricante | Mantenimiento | Actualizar `ultima_calibracion` en la maqueta |
| **Revalidación de M-HID** | **Al inicio de cada temporada**, tras cualquier cambio físico (bomba, rodete, tuberías, válvulas) y si el residuo medio de una señal supera 1 σ durante una semana sin un fallo identificado (señal de que el modelo se ha ido separando de la realidad) | Administrador y mantenimiento | `campana_calibracion.py`. Solo se acepta si cumple los criterios del documento 6; si no, se mantiene la calibración anterior y se abre una incidencia |
| Revisión de M-BOMBA | Al cambiar de bomba o de rodete | Mantenimiento | Repetir la validación con la curva del nuevo modelo |
| Revisión de los umbrales de diagnóstico (h, λ, persistencia) | Semestral | Administrador | Menos de 0,5 falsas alarmas por cada 100 h en el histórico de operación normal |
| Actualización de dependencias | Trimestral (las de seguridad, inmediatamente) | Administrador | Regenerar `requirements.lock` y ejecutar todas las pruebas y la E2E antes de desplegar |
| Revisión normativa (RD 742/2013, Decreto 119/2019, RD 487/2022) | Anual, y siempre que se publiquen cambios en el BOE o el DOG | Responsable de calidad | `legal/MATRIZ_NORMATIVA.csv` |

### Gestión de incidencias

Cada incidencia sigue siempre el mismo recorrido, para que ninguna se quede a medias:
1. **Detección**, por una alerta del gemelo o por aviso del operador.
2. **Registro**, con la fecha, el tag o elemento de la maqueta y la gravedad.
3. **Clasificación**, ya que no es lo mismo una avería que un error del sistema. Puede ser **del activo** (avería real de la instalación), **del dato** (fallo de un instrumento) o **del gemelo** (error del modelo o del *software*).
4. **Resolución.** En los fallos del gemelo, esto implica corregir el error, añadir una prueba que impida que se repita (prueba de regresión) y publicar una nueva versión.
5. **Cierre**, con una evidencia de que se ha resuelto.

Si el gemelo deja de estar disponible, **la instalación sigue funcionando con sus procedimientos locales**. Esto es así porque el gemelo es una herramienta de apoyo a la decisión y no un elemento de seguridad: las protecciones físicas de las bombas no dependen de él.

### Gestión de cambios y versiones

- Cualquier cambio en el modelo, el catálogo o los umbrales tiene que pasar todas las pruebas y la E2E antes de usarse.
- Los parámetros llevan una huella (*hash*) que permite saber exactamente qué versión se está usando. Asimismo, cada calibración lleva su fecha y su resultado de validación.
- Una recalibración que no cumple los criterios no se despliega.
- Los entornos de desarrollo y producción están separados (documento 7, § 7.2), de modo que las pruebas nunca afectan a la operación.

## 8.5 Informe de pruebas

El resumen de la última ejecución está en `docs/INFORME_PRUEBAS.md`, y las evidencias, en `docs/evidencias/`: `pytest.xml`, `e2e_resultados.json`, `prueba_broker_acl.txt`, `despliegue_limpio.txt` y `copia_restauracion.txt`.
