# 8. Verificación, validación y plan de sostenimiento

## 8.1 Estrategia

| Nivel | Qué se comprueba | Cómo | Dónde |
|---|---|---|---|
| Unidad / componente | Hidráulica, red, procedencia, decisión, calidad del dato, lago, enclavamientos | pytest (`tests/`) | Local, sin red |
| Integración | Activo ↔ gemelo con el mismo formato de mensaje, sin red (`test_vivo.py`) | pytest | Local |
| Sistema (E2E) | Activo → MQTT → conector → modelo → servicio → usuario → comando → activo | `scripts/prueba_extremo_a_extremo.py` con el sistema desplegado | Local, 3 procesos |
| Seguridad | Autenticación, TLS, ACL | `scripts/prueba_broker_acl.py`, `test_api_vivo_exige_roles` | Local |
| Validación de modelos | M-BOMBA con datos del fabricante; M-HID con configuraciones independientes; M1 con episodios disjuntos | Documento 6 | Local |
| Despliegue | Instalación desde cero, arranque, copia y restauración | `scripts/prueba_despliegue_limpio.sh` | Directorio limpio en la misma máquina |

## 8.2 Matriz de verificación

La matriz completa (método, lugar, criterio, evidencias y resultado de los 32 requisitos) se **genera** a partir de los resultados reales: ver `08b_MATRIZ_VERIFICACION.md` y `matriz_verificacion.csv`. Así no puede contradecir a las pruebas.

## 8.3 Requisitos no cumplidos o no verificados: análisis y acciones

| Requisito | Situación | Causa | Acción propuesta | Responsable | Plazo |
|---|---|---|---|---|---|
| REQ-32 Despliegue en otra máquina | NO VERIFICADO | Solo hemos tenido una máquina. El despliegue limpio en otra carpeta funciona, pero no descarta diferencias de sistema operativo | Clonar en el portátil del otro integrante (o en Linux/Windows), seguir `QUICKSTART.md` y registrar el resultado | [Integrante 2] | Antes de la defensa |
| (A7) Contenedores | Escritos, **no construidos** | Sin Docker en la máquina de desarrollo | `docker compose build && docker compose up -d` en una máquina con Docker; registrar el resultado | [Integrante 1] | Antes de la defensa |
| (A7) Historial de versiones | Sin historial | El asistente no hace commits sin autorización | Inicializar Git y subir al repositorio del curso; no reescribir un historial ficticio | Equipo | Inmediato |
| REQ-06 Validación de M-HID | CUMPLE, pero frente al **simulador** | No hay instalación real | Si se consiguen datos de una instalación real: repetir la campaña (`campana_calibracion.py` admite cualquier fuente que publique el mismo catálogo) | — | Fuera del alcance académico |
| Contraste del CONOPS | Pendiente | Requiere a una persona ajena | Entrevista breve (plantilla en CONOPS § 1.10) | Equipo | Antes de la entrega |

## 8.4 Plan de sostenimiento

### Usuarios y roles

| Rol (sistema) | Persona tipo | Puede | Responsable de |
|---|---|---|---|
| LECTOR | Socorrista jefe, dirección | Consultar estado, histórico y alertas | — |
| OPERADOR | Operador de sala de bombas (turno) | Además, aplicar recomendaciones y enviar comandos | Confirmar en campo antes de rearmar; registrar incidencias |
| ADMIN | Administrador del gemelo (técnico de mantenimiento designado) | Además, recargar la calibración; gestionar credenciales y copias | Disponibilidad, copias, recalibración, cambios |
| Responsable de calidad del agua | Técnico del titular del vaso | Rol LECTOR + destinatario de las alertas del RD 742/2013 | Decidir el cierre del vaso |

### Periodicidades concretas

| Tarea | Periodicidad | Responsable | Procedimiento / criterio |
|---|---|---|---|
| Revisar alertas activas e incidencias del turno | Cada turno | Operador | Panel «En vivo»; incidencias con fecha, tag y acción |
| Comprobar la salud del sistema (`/api/health`, mensajes perdidos, edad de los datos) | Diaria | Administrador | Mensajes perdidos por secuencia = 0; edad < 6 s |
| Copia de seguridad | Diaria (automática con `cron`) + antes de cada cambio | Administrador | `copia_seguridad.sh`; conservar 30 diarias y 12 mensuales |
| Prueba de restauración | Trimestral | Administrador | `restaurar.sh` en un entorno de pruebas; mismo número de lecturas |
| Prueba de seguridad del bróker | Tras cada cambio de configuración, y trimestral | Administrador | `prueba_broker_acl.py` 7/7 |
| Rotación de credenciales y tokens | Semestral, o inmediata si se compromete alguna | Administrador | `configurar_credenciales.py --forzar` y redistribución |
| Calibración de instrumentos (certificados) | Anual, o según el fabricante | Mantenimiento | Actualizar `ultima_calibracion` en la maqueta |
| **Revalidación de M-HID** | **Al inicio de cada temporada**, tras cualquier cambio físico (bomba, rodete, tuberías, válvulas) y si el residuo medio de una señal supera 1 σ durante una semana sin fallo identificado | Administrador + mantenimiento | `campana_calibracion.py`; aceptar solo si cumple los criterios del documento 6; si no, quedarse con la calibración anterior y abrir una incidencia |
| Revisión de M-BOMBA | Al cambiar de bomba o de rodete | Mantenimiento | Repetir la validación con la curva del nuevo modelo |
| Revisión de umbrales de diagnóstico (h, λ, persistencia) | Semestral | Administrador | Falsas alarmas por 100 h < 0,5 en el histórico de operación normal |
| Actualización de dependencias | Trimestral (seguridad: inmediata) | Administrador | Regenerar `requirements.lock`, ejecutar todas las pruebas y la E2E antes de desplegar |
| Revisión normativa (RD 742/2013, Decreto 119/2019, RD 487/2022) | Anual, y ante cambios publicados en el BOE o el DOG | Responsable de calidad | `legal/MATRIZ_NORMATIVA.csv` |

### Gestión de incidencias

1. Detectada (alerta del gemelo o del operador).
2. Registrada (fecha, tag o elemento de la maqueta, severidad).
3. Clasificada como **del activo** (avería real), **del dato** (instrumento) o **del gemelo** (modelo, *software*).
4. Resuelta: en los fallos del gemelo, corrección + prueba de regresión + nueva versión.
5. Cerrada con evidencia.

Si el gemelo no está disponible, **la instalación sigue operando con los procedimientos locales**: el gemelo es un apoyo, no un elemento de seguridad.

### Gestión de cambios y versiones

- Todo cambio en el modelo, el catálogo o los umbrales pasa por las pruebas y la E2E.
- Los parámetros llevan hash y la calibración, fecha y resultado de validación.
- Las recalibraciones que no cumplen los criterios no se despliegan.
- Desarrollo y producción están separados (documento 7, § 7.2).

## 8.5 Informe de pruebas

Resumen de la última ejecución en `docs/INFORME_PRUEBAS.md` y evidencias en `docs/evidencias/`: `pytest.xml`, `e2e_resultados.json`, `prueba_broker_acl.txt`, `despliegue_limpio.txt`, `copia_restauracion.txt`.
