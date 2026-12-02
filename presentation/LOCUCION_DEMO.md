# Locución del vídeo de la demo (1 minuto)

**Vídeo:** `presentation/demo/demo_aquatwin.mp4` (1920×1080, 61 s, sin sonido). Es una grabación real del sistema funcionando, hecha con `scripts/grabar_demo.py`. Se puede repetir en cualquier momento y sale igual.

> **Importante para la nota.** La rúbrica (B2, 14 %) da «Insuficiente» si la demostración son «solo vídeos o capturas». La mejor opción es hacer la demo **en directo** (`DEMO_EN_DIRECTO.md`: son 4 clics) y usar este vídeo solo como **plan B** si algo falla. Usadlo como demo principal únicamente si el profesor os confirma que lo acepta.

## Qué decir mientras se ve (los subtítulos del vídeo marcan cada paso)

| Segundo | Paso en pantalla | Quién | Qué decir |
|---|---|---|---|
| 0:00 | **0** · «Izquierda: la planta · Derecha: el gemelo» | Alejandro | «A la izquierda está la planta, simulada; a la derecha, nuestro gemelo. Solo se comunican por mensajes MQTT.» |
| 0:07 | **1** · «Todo normal» | Alejandro | «En normal, cada medida coincide con lo que calcula el modelo: todo en verde y sin alertas.» |
| 0:16 | **2** · «Salta la protección de la bomba P1» | Nicolás | «Ahora provocamos un fallo: salta la protección de la bomba principal. El gemelo lo detecta, avisa al operador y en menos de un segundo propone qué hacer: arrancar la reserva con los toboganes A y B.» |
| 0:29 | **3** · «El operador aplica la recomendación» | Nicolás | «El operador la aplica con un clic. La orden viaja a la planta, que comprueba sus protecciones y la ejecuta. A y B vuelven a su caudal seguro.» |
| 0:39 | **4** · «Cortamos la red de la planta» | Alejandro | «Si se corta la red, el gemelo lo detecta, marca los datos como no fiables y deja de recomendar.» |
| 0:49 | **5** · «Vuelve la conexión» | Alejandro | «Al volver la conexión, recupera los datos que la planta guardó durante el corte.» |
| 0:58 | **✓** · fin | Ambos | (pasar a la siguiente diapositiva) |

## Cómo usarlo, paso a paso

**Opción A · hablar en directo sobre el vídeo (la más sencilla)**
1. En la presentación, la diapositiva oculta que va justo después de «Demo en vivo» se llama «Demo grabada (plan B)» y tiene el vídeo insertado.
2. Si la demo en directo falla, id a esa diapositiva. En la vista de presentación, escribid su número y pulsad Intro para saltar a ella.
3. Pulsad el vídeo para reproducirlo y leed la tabla de arriba siguiendo los subtítulos.

**Opción B · un vídeo con vuestra voz grabada (si el profesor pide la exposición en vídeo)**
1. Abrid `demo_aquatwin.mp4` en QuickTime Player.
2. Abrid otra ventana de QuickTime: *Archivo → Nueva grabación de pantalla*. En *Opciones*, elegid el micrófono del Mac.
3. Grabad la pantalla mientras reproducís el vídeo a pantalla completa y leéis la tabla. Al terminar, *Detener*.
4. Recortad el principio y el final con *Edición → Recortar* y exportad (*Archivo → Exportar como → 1080p*).

Alternativa con PowerPoint: *Presentación → Grabar presentación*, que graba vuestra voz sobre las diapositivas y el vídeo.

**Volver a grabar el vídeo** (por ejemplo, si cambiáis algo del sistema):

```bash
.venv/bin/python scripts/grabar_demo.py
```

Tarda unos 2 minutos y reinicia el sistema para empezar desde cero.
