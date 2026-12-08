# Registro de ejecución (26/11/2026)

Entorno: macOS 27.0.1 (arm64), Python 3.11.5 (Homebrew), entorno virtual `.venv`, WNTR 1.5.0 con libepanet 2.2.0 (versión 20200 consultada con `ENgetversion`), sin Node ni Docker. Las horas son aproximadas.

| Paso | Qué hicimos | Resultado / incidencia | Acción |
|---|---|---|---|
| 1 | Extraer el paquete y leer prompt maestro, contrato, enunciados, rúbricas y propuesta | 5 PDF + PPTX leídos; **no hay rúbrica AE03** | R-00 pendiente |
| 2 | Crear entorno, instalar pypdf, wntr | WNTR pedía `six` | Instalado y fijado |
| 3 | Descargar fuentes oficiales con hash | 9 de 11 OK; Polin sin respuesta; EUR-Lex 202 anti-bot | Copia DOUE desde BOE |
| 4 | Extraer tabla Lowara | Columnas desplazadas (BEP aparente a 85 L/s) | Mapeo por coordenadas; test contra la curva |
| 5 | Primer .inp y primeras ejecuciones | Con bombas paradas entraban 51 L/s por toberas («agua mágica») | Retenciones VR-x (D-05) |
| 6 | Equilibrado de válvulas | Converge en 26 iteraciones, error 0,046 L/s | equilibrado.yaml |
| 7 | Controles en S03 | Error 207 (no se controla un tramo CV) | VA-x separado |
| 8 | S03 EPS | P2 «no arrancaba»: bolsa desconectada con carga 122 m | By-pass BP-01 (D-06); 0 avisos |
| 9 | S03 EPS | Reequilibrado aplicado desde las 10:00 por error | Control temporizado de TCV |
| 10 | Prueba de humo IA | Fugas detectadas 0 %: controles a las 00:00 no se disparaban | Estado inicial (D-11) |
| 11 | Prueba de humo IA | Sensor congelado no detectado (desviación móvil ~1e-8) | Test de lecturas idénticas |
| 12 | Revisión de textos de S01, S05, S08 | Afirmaban qué tobogán salía de ventana sin comprobarlo | Textos generados desde los datos |
| 13 | S06 | Bajar el vaso también bajaba las toberas; la fuga se restaba dos veces | `r0_offset_m`; balance corregido |
| 14 | S07/S09 variador | Sin efecto: `[STATUS] OPEN` restablece la velocidad a 1 | Consigna numérica de velocidad |
| 15 | Calibración sintética | Recuperación «perfecta» por usar el mismo modelo | Valores fuera de rejilla + discrepancia estructural |
| 16 | Diagnóstico S08 | Primer diagnóstico «prefiltro» erróneo | Salida «indeterminado» si ninguna firma se parece |
| 17 | Experimento IA completo (3 réplicas, 150/100/50 episodios) | 113 s | ai/experiments/resultados_ia.json |
| 18 | Suite de pruebas | 76 pasadas en 5,2 s (dos tests corregidos por supuestos nuestros erróneos: P2 al 50 % sí alimenta C; ventana de cloro) | docs/INFORME_PRUEBAS.md |
| 19 | Servidor y navegador | El previsualizador no tenía permiso sobre Documents | Servidor lanzado desde terminal; 11 capturas y GIF sin errores JS |
| 20 | Informes PDF y presentación | Ver docs/INFORME_PRUEBAS.md | — |

Los resultados anteriores a cada corrección se sobrescribieron durante el desarrollo; desde la versión final, `scenarios.outdir` archiva las dos ejecuciones previas en `results/_historico/`.

## Ampliación del 30/11/2026: contraste con la rúbrica oficial

| Paso | Qué hicimos | Resultado / incidencia | Acción |
|---|---|---|---|
| 21 | Leer la rúbrica oficial (5 págs.) | Pide los entregables del capítulo 7 de una *Guía* que no tenemos; cinco condiciones mínimas; varias no se cumplían (flujo en vivo, validación con datos reales, despliegue reproducible) | Plan de cierre de huecos |
| 22 | Bróker MQTT (amqtt), credenciales Argon2, ACL, TLS | La prueba de ACL detectó que un cliente con la suscripción denegada recibía 14 mensajes retenidos | Filtros de entrega y de retenidos; prueba 7/7 |
| 23 | Activo simulado y conector | La potencia de una bomba parada salía negativa por el ruido y marcaba BAD; los retenidos contaban como mensajes perdidos | Mínimo de escala del instrumento; secuencia sin contar retenidos |
| 24 | Validación de M-BOMBA con el catálogo | Faltaba el diámetro del rodete /370: la extracción partía la fila por 0,3 pt de diferencia vertical | Agrupación de renglones con tolerancia de 1 pt; la H no cambia |
| 25 | M-BOMBA | Afinidad clásica: error máx. 10,6 %; cuadrática generalizada: 5,84 % (no acepta). Grado elegido por validación cruzada con los datos de calibración → cúbica: 0,93 % | Declarado en la ficha como resultado menos independiente |
| 26 | Campaña de calibración de M-HID por MQTT (7 configuraciones, ~5 min) | Nominal en validación: 2,4 L/s de error en el caudal total; calibrado: 0,08 L/s; la rugosidad queda mal identificada | `model/calibracion_activo.yaml` |
| 27 | Prueba E2E | 1.ª ejecución: E2E-04 «falló» porque la prueba leía el estado antes de que el ciclo creara la alerta. 2.ª: E2E-03 «falló» porque `bool(0.0)` es falso (tiempo 0 s). Ambos eran errores de la prueba, no del gemelo | Prueba corregida; 7/7 |
| 28 | Capturas en vivo | La recomendación usaba punto decimal; el punto de trabajo de P1 durante la fuga era el esperado sin fuga | Coma decimal; punto con la fuga estimada |
| 29 | Despliegue limpio (otra carpeta, entorno nuevo) | 101 pruebas, arranque, copia y restauración correctos | Falta otra máquina física y Docker |

## Revisión completa del 01/12/2026

| Paso | Qué hicimos | Resultado / incidencia | Acción |
|---|---|---|---|
| 30 | Inicializar Git (repositorio vacío creado el 26/11) | No había historial | Primer commit con el estado actual; commits por cambio desde entonces. Documentos de terceros fuera de Git (fichas con URL y SHA-256) |
| 31 | Regenerar todo desde cero (`run_validation.py`) | Fallaba: un `import subprocess` local añadido el 30/11 ocultaba el global | Corregido; exit 0; cifras idénticas a las anteriores |
| 32 | Revisión de la lógica del gemelo en vivo | Falso «congelado» en el mínimo de escala; recomendación aplicada que se re-proponía | Corregidos con pruebas que fallan sin la corrección |
| 33 | Docker en Linux ARM64 | Sin rueda de WNTR (falta g++); sin biblioteca EPANET para ARM64; EPANET escribe temporales en el directorio de trabajo; el bróker no arrancaba sin credenciales y el procedimiento para crearlas dependía del bróker | Compilación de EPANET 2.2 (SHA-256 fijado), permisos y generación automática de credenciales |
| 34 | Pruebas en el contenedor | Abortos intermitentes (exit 134) en EPANET desde el hilo de recomendación | Cerrojo global de EPANET; sin él, 1 de 3 ejecuciones abortaba; con él, 3 de 3 bien |
| 35 | Revisión visual de la presentación con PowerPoint | La automatización quedó esperando un permiso de macOS (no lo concedemos por el usuario) | Comprobación programática de límites y desbordamientos; 3 etiquetas acortadas |
| 36 | Limpieza y publicación del repositorio en GitHub (cuenta AlejandroVarela05; privado al principio y público desde el 08/12/2026 para que el profesor pueda consultarlo) | Había temporales de EPANET, configuración local del editor y artefactos de empaquetado versionados; la documentación técnica enlazaba las figuras con rutas absolutas del portátil; el primer push fue rechazado porque la sesión no tenía permiso `workflow` | `.gitignore` ampliado y basura fuera del índice; rutas relativas a `reports/` (el PDF no cambia); permiso añadido; 12 commits publicados sin reescribir el historial |
| 37 | Primera ejecución de la integración continua en GitHub (08/12/2026) | Ubuntu 26.04 x86-64: 106 pruebas, bróker 7/7, E2E 7/7, copia y restauración, e imagen Docker; todo en verde a la primera | Registrada como evidencia de REQ-32 (`docs/evidencias/ci_github.txt`) |
