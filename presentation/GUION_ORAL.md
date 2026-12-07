# Guion de la exposición (máximo 7 minutos, demo incluida)

**Expositores:** Alejandro Varela García (AVG) y Nicolás Bentosinos Bouchot (NBB).
**Duración prevista:** 6 min 35 s, con 25 s de margen sobre los 7 minutos indicados por el profesor.

No hay que memorizar nada: cada diapositiva tiene escrito lo esencial, y la frase de esta tabla está también en las notas del orador del PowerPoint (vista del moderador). Las cifras salen de los resultados del repositorio.

| # | Diapositiva | Quién | Qué decimos | Tiempo | Acumulado |
|---|---|---|---|---|---|
| 1 | Portada | AVG | «Somos Alejandro y Nicolás. Presentamos AquaTwin Sentinel, el gemelo digital de la zona de toboganes de un parque acuático. Es un prototipo académico: el parque es ficticio y los datos de la planta son simulados.» | 0:15 | 0:15 |
| 2 | ¿Qué hacemos si falla la bomba? | AVG | «Una sola bomba alimenta los tres toboganes. Hay una reserva, pero es más pequeña. La pregunta es qué hacer si falla la principal en plena temporada.» | 0:15 | 0:30 |
| 3 | Abrirlo todo no funciona | AVG | «Lo intuitivo, arrancar la reserva y dejarlo todo abierto, deja los tres toboganes sin su caudal seguro. Sin hacer nada, el servicio cae al 38,9 %.» | 0:15 | 0:45 |
| 4 | Cuatro usuarios | AVG | «Empezamos por las personas: el operador recibe qué hacer, mantenimiento sabe qué falla y dónde, calidad del agua recibe sus alertas y dirección compara inversiones.» | 0:20 | 1:05 |
| 5 | Cómo funciona | NBB | «La planta envía 27 señales cada dos segundos por MQTT. El gemelo las compara con el modelo físico y avisa. Si recomienda algo, solo vuelve a la planta cuando el operador lo confirma.» | 0:20 | 1:25 |
| 6 | Por dentro | NBB | «Por dentro hay un único conector, un lago donde se guarda todo lo que llega y un único motor físico, EPANET, con usuarios, permisos y cifrado.» | 0:15 | 1:40 |
| 7 | El modelo físico | AVG | «Este es el modelo de la zona. En un día normal la bomba principal da 104 litros por segundo y se consumen unos 286 kWh.» | 0:15 | 1:55 |
| 8 | Validado con datos reales | AVG | «Lo validamos con el catálogo real del fabricante: en un rodete que el ajuste no vio, el error máximo es menor del 1 %.» | 0:20 | 2:15 |
| 9 | Calibrar | AVG | «Lo calibramos con los datos de la planta y lo probamos en configuraciones nuevas: el error baja unas 30 veces.» | 0:15 | 2:30 |
| 10 | Detectar | NBB | «Comparar cada medida con el modelo detecta mucho mejor que los umbrales fijos, y avisa del desgaste el día 2 en lugar del 30.» | 0:15 | 2:45 |
| 11 | Decidir | NBB | «Si cae la bomba, prueba catorce combinaciones en menos de un segundo y elige abrir A y B con la reserva: del 38,9 % al 77,8 % de servicio.» | 0:20 | 3:05 |
| 12 | La fuga | NBB | «Si se rompe una tubería, lo detecta en segundos, estima la fuga aunque ningún sensor la mida y la marca en la maqueta 3D.» | 0:15 | 3:20 |
| 13 | **Demo en vivo** | Ambos | Ver `DEMO_EN_DIRECTO.md` (los cuatro pasos están en la diapositiva). | 1:45 | 5:05 |
| 14 | Si algo falla | NBB | «Si se corta la red, deja de recomendar: sin datos fiables no decide. Si un sensor se congela, avisa. Y nadie sin permiso puede mandar órdenes.» | 0:15 | 5:20 |
| 15 | Todo probado | NBB | «Todo tiene una prueba que se puede repetir: 105 pruebas, siete casos de principio a fin, diez minutos sin falsas alarmas y los 32 requisitos cumplidos.» | 0:15 | 5:35 |
| 16 | Madurez 4 de 5 | NBB | «Estamos en el nivel 4 de 5: ve, explica, predice y recomienda. No actúa solo a propósito: son atracciones con personas. Y es sobre una planta simulada.» | 0:15 | 5:50 |
| 17 | Lo que aprendimos | AVG | «Aprendimos a probar buscando el fallo, que sin calibrar el modelo no sirve y que hay que decir los límites.» | 0:15 | 6:05 |
| 18 | Respuesta y siguientes pasos | AVG | «Nuestra respuesta es sí, con condiciones. Siguiente: medir el caudal de cada tobogán, una reserva igual a la principal y calibrar con una planta real.» | 0:15 | 6:20 |
| 19 | Gracias | Ambos | Cada uno dice su parte en una frase (está en la diapositiva). «Gracias. ¿Preguntas?» | 0:15 | 6:35 |

## Consejos para el día

- Abrid la presentación en **modo moderador**: veréis la frase de cada diapositiva en las notas.
- Antes de entrar: doble clic en `Preparar_demo.command` (carpeta `AquaTwin-Sentinel`). Arranca todo, abre las dos ventanas y copia la clave del operador (ver `DEMO_EN_DIRECTO.md`).
- Si vais justos de tiempo, el paso 4 de la demo (corte de red) se puede contar sin hacerlo: está en la diapositiva 14.
- Para las preguntas: el anexo oculto (normativa, inversiones, límites, mapa del repositorio) y `docs/GUIA_DEFENSA.md`.
