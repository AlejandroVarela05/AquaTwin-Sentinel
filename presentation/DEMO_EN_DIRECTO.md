# Demo en vivo de extremo a extremo (4:30)

**Objetivo de la rúbrica (B2):** que se vea, con datos en vivo, la cadena activo → conector → plataforma → modelo → servicio → usuario. Que el modelo aporte información que los datos crudos no dan. Y que haya un lazo de retorno, una anomalía provocada en directo y una respuesta robusta ante una desconexión.

## Preparación (antes de la sesión)

```bash
./scripts/arrancar_todo.sh                              # bróker + activo + gemelo
.venv/bin/python scripts/prueba_broker_acl.py           # 7/7 OK (por si preguntan)
```

- Navegador con dos ventanas lado a lado:
  - **izquierda**, el panel del ACTIVO: http://127.0.0.1:8766;
  - **derecha**, el GEMELO: http://127.0.0.1:8765, pestaña «0 · En vivo».
- Tercera pestaña con http://127.0.0.1:8765/maqueta.html.
- Tener a mano el token del OPERADOR (`config/secretos/credenciales.env`, `API_TOKEN_OPERADOR`). El panel lo pide la primera vez y lo guarda solo durante la sesión.
- Comprobar que el modelo está «CALIBRADO» (chip verde) y que no hay alertas. Si quedan restos de un ensayo, pulsar «Reparar todo» en el activo y esperar 20 s.

## Guion

| Tiempo | Quién | Acción | Qué señalamos |
|---|---|---|---|
| 0:00 | [Integrante 1] | Mostrar el panel del activo y el gemelo | «A la izquierda, la planta (simulada); a la derecha, el gemelo. Solo se comunican por MQTT.» Tabla de señales: valor, calidad GOOD, edad < 2 s y **valor esperado por EPANET**; residuos cerca de 0 |
| 0:30 | [Integrante 1] | Gráfico medido frente a modelo | «Las líneas discontinuas no las mide nadie: son EPANET para la configuración que lee de las válvulas.» Punto de trabajo de P1 (dato que no mide ningún sensor) |
| 1:00 | [Integrante 2] | Activo: **Disparo de la protección de P1** | Alerta CRÍTICA para el operador en ~4 s. En < 1 s aparece la recomendación: «Arrancar P2, abrir A y B con válvulas reequilibradas» con caudales previstos |
| 1:45 | [Integrante 2] | Gemelo: **Aplicar en el activo** (token OPERADOR) | El comando viaja por MQTT; el activo aplica sus enclavamientos y responde EJECUTADO. A y B vuelven dentro de su ventana (tabla de margen en verde). «Lazo de retorno, pero confirmado por una persona» |
| 2:15 | [Integrante 2] | Gemelo: marcar «técnico ha revisado P1» **sin** marcar la casilla → Rearmar | RECHAZADO por el activo: «el rearme exige confirmación en campo». El activo tiene sus propios enclavamientos |
| 2:30 | [Integrante 1] | Activo: Reparar todo. Después, **Fuga de 20 cm² en el ramal A** | En ~10 s: diagnóstico «fuga_ramal_A», **caudal de fuga estimado ~23 L/s** (ningún sensor lo mide), ruta en la maqueta: …› RAMAL-A. Recomendación: aislar el ramal A y operar B+C |
| 3:15 | [Integrante 1] | Pestaña de la maqueta glTF | Ramal A en rojo; clic en TBG-B: sus tags con valores en vivo |
| 3:35 | [Integrante 2] | Activo: **Cortar comunicaciones** | En ~2 s el gemelo muestra «Activo DESCONECTADO» (testamento MQTT), todas las señales BAD y la recomendación suspendida: «sin datos fiables, no recomendamos» |
| 4:00 | [Integrante 2] | Activo: Restablecer comunicaciones → Histórico de FT-A | Vuelve a GOOD; el histórico incluye las lecturas guardadas durante el corte, con su hora original («reenviadas») |
| 4:20 | Ambos | Cierre | «Lo que el modelo añadió: el valor esperado, la causa, el caudal de fuga y la configuración segura» |

## Si algo falla (plan B)

1. Si no responde el gemelo: `./scripts/parar_todo.sh && ./scripts/arrancar_todo.sh` (20 s).
2. Si no hay tiempo o falla el equipo: capturas `assets/capturas/12_*.png` a `15_*.png`, el GIF `assets/demo_S03.gif` y los tiempos medidos en `docs/evidencias/e2e_resultados.json`. Decirlo abiertamente: «esto es la grabación de la prueba automática».

## Modalidad vídeo (si el profesor la pide)

Grabar exactamente este guion con la pantalla dividida. Máximo 8 minutos: recortar la explicación de las diapositivas 3-7.
