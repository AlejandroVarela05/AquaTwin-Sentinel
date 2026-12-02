# Demo en vivo (1 minuto 45 segundos)

**Qué demuestra (rúbrica B2):**
- la cadena completa planta → conector → plataforma → modelo → servicio → usuario, con datos en vivo;
- información que los datos crudos no dan (el valor esperado y la causa);
- un lazo de retorno;
- una avería provocada en directo;
- una respuesta robusta ante una desconexión.

## Preparación (5 minutos antes)

```bash
./scripts/arrancar_todo.sh
```

1. Ventana **izquierda**: panel de la planta, http://127.0.0.1:8766.
2. Ventana **derecha**: el gemelo, http://127.0.0.1:8765, pestaña «0 · En vivo».
3. Tened a mano la clave del operador (`config/secretos/credenciales.env`, línea `API_TOKEN_OPERADOR`). La pide el botón «Aplicar» la primera vez.
4. Comprobad que el gemelo dice «Modelo CALIBRADO» y que no hay alertas. Si queda algo de un ensayo, pulsad «Reparar todo» en la planta y esperad 20 s.

## Los cuatro pasos (los mismos que en la diapositiva 13)

| Tiempo | Quién | Qué hacer | Qué decir |
|---|---|---|---|
| 0:00 | AVG | Señalar la tabla de señales y el gráfico del gemelo | «Todo normal: cada medida coincide con lo que espera el modelo; las líneas discontinuas las calcula EPANET.» |
| 0:20 | NBB | En la planta: **«Disparo de la protección de P1»** | «Cae la bomba principal. En unos segundos el gemelo avisa al operador y propone: P2 con los toboganes A y B.» |
| 0:50 | NBB | En el gemelo: **«Aplicar en el activo»** (pegar la clave del operador) | «El operador la aplica, la orden viaja a la planta y la planta la ejecuta. A y B vuelven a su caudal seguro.» |
| 1:15 | AVG | En la planta: **«Cortar comunicaciones»** | «Si se corta la red, el gemelo lo detecta, marca los datos como no fiables y deja de recomendar.» |
| 1:35 | AVG | En la planta: **«Restablecer comunicaciones»** y después «Reparar todo» | «Al volver, recupera los datos guardados durante el corte.» |

## Si algo falla

- Si el gemelo no responde: `./scripts/parar_todo.sh && ./scripts/arrancar_todo.sh` (20 s).
- Si no hay forma de hacer la demo, enseñad la diapositiva 13 y las capturas reales de `assets/capturas/12_en_vivo_*.png` y `13_en_vivo_fuga.png`, y decidlo con naturalidad: «estas son capturas reales del sistema funcionando».

## Ensayo

Haced la demo al menos dos veces antes del día. El sistema ya está preparado. El paso 2 tarda unos 4 s en mostrar la alerta y menos de 1 s en mostrar la recomendación.
