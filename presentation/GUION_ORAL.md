# Guion oral (dos expositores, 15 minutos con demo en vivo)

> Estructura pensada para la rúbrica (B1 relato, B2 demo de extremo a extremo, B3 dominio, B4 madurez y reflexión, B5 soporte). Cada bloque responde a «¿para qué sirve esto?». Las cifras están en las diapositivas y salen de `results/` y `docs/evidencias/`. Al final, cada persona dice **sus aportaciones reales** (`docs/REPARTO_TAREAS.md`). Ensayad con cronómetro: el total está en 14:30 para dejar margen.

| # | Diapositiva | Quién | Qué decimos (primera persona del plural, sin leer) | Tiempo | Acumulado |
|---|---|---|---|---|---|
| 1 | Portada | [Integrante 1] | «Si la bomba de los toboganes falla en pleno agosto, ¿qué hacemos en los próximos cinco minutos? Hemos construido el gemelo digital de esa zona para responderlo. Es un parque ficticio y la planta es un simulador; lo diremos varias veces.» | 0:30 | 0:30 |
| 2 | El problema | [Integrante 1] | «P1 alimenta tres toboganes; la reserva P2 es más pequeña. Si cae P1 y "arrancamos la reserva y lo dejamos todo abierto", ningún tobogán queda en su caudal. Eso no lo dice ningún sensor: lo dice el modelo.» | 1:00 | 1:30 |
| 3 | Para quién (CONOPS) | [Integrante 1] | «Cuatro usuarios con nombre y servicio: el operador recibe la configuración segura; mantenimiento sabe qué falla y dónde; calidad del agua recibe la alerta con su artículo; dirección compara inversiones. Decidimos que el lazo de vuelta exista, pero siempre con la confirmación de un operador.» | 1:15 | 2:45 |
| 4 | Arquitectura | [Integrante 2] | «El activo publica 27 señales por MQTT con valor, calidad y marca temporal. Un solo conector las recibe, las guarda en bruto en el lago y luego las procesa. EPANET calcula lo que debería medirse. Al probar la seguridad del bróker encontramos que filtraba mensajes retenidos a quien no debía, y lo corregimos.» | 1:30 | 4:15 |
| 5 | Modelos validados | [Integrante 1] | «El único dato real que tenemos es el catálogo del fabricante: validamos la curva de un rodete que el ajuste no vio, con un 0,93 % de error. El modelo hidráulico lo calibramos con datos del activo y lo validamos en cuatro configuraciones nuevas. Sin calibrar, fallaba 2,4 L/s y se equivocaba en una conclusión. Primero probamos un polinomio de grado 2 y falló, y lo contamos en la ficha.» | 1:30 | 5:45 |
| 6 | Respaldo con P2 | [Integrante 2] | «El motor de decisión prueba 14 configuraciones con EPANET y descarta las que sacan un tobogán de su ventana. Con P2 solo caben A y B, con válvulas reequilibradas: 77,8 % de servicio frente a 38,9 %.» | 1:00 | 6:45 |
| 7 | Detección (IA) | [Integrante 2] | «Comparamos detectores: el residuo frente a EPANET gana (F1 0,975) y además dice la causa. Pero solo funciona con el modelo calibrado: sin calibrar daría alarma el 99,7 % del tiempo.» | 0:45 | 7:30 |
| 8 | **Demo en vivo** | Ambos | Ver `DEMO_EN_DIRECTO.md`: normal → disparo de P1 → recomendación aplicada → fuga diagnosticada y estimada → corte de red. | 4:30 | 12:00 |
| 9 | Madurez y reflexión | [Integrante 2] | «Nivel 4 de 5 sobre un activo simulado: el gemelo vuelve al activo, pero solo con confirmación humana. Frente a un parque real hoy sería un modelo digital. Errores que cometimos y lo que aprendimos: están en la diapositiva.» | 1:00 | 13:00 |
| 10 | Inversiones | [Integrante 1] | «Primero, caudalímetros por ramal; después, una reserva igual a P1 (97,2 % de servicio el día del fallo). El variador no se amortiza solo por energía.» | 0:30 | 13:30 |
| 11 | Decisión | [Integrante 1] | «Respuesta: sí, con condiciones comprobables. Siguiente paso: una campaña de medida real de tres configuraciones.» | 0:30 | 14:00 |
| 12 | Límites y cierre | Ambos | «Lo que demostramos, lo que no sabemos y lo que nunca decidiríamos con esto. [Cada uno: "Mi aportación ha sido…"].» | 0:30 | 14:30 |

Anexo oculto para las preguntas: datos y normas, recirculación, selección de bomba, fuga en detalle. Preguntas difíciles preparadas en `docs/GUIA_DEFENSA.md`.
