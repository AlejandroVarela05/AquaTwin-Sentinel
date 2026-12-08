# 5. Maqueta digital

La **maqueta digital** es la representación tridimensional y organizada de la instalación: qué equipos hay, dónde están, cómo se agrupan y qué sensores tiene cada uno. Mientras el modelo hidráulico (documento 6) calcula *cómo se comporta* el agua, la maqueta describe *qué es* cada cosa y *dónde está*. Por eso no la hemos tratado como un simple dibujo bonito, sino como una pieza que los servicios del gemelo consultan para localizar averías y relacionar cada medida con su equipo.

## 5.1 Ficheros

La maqueta se compone de cuatro ficheros, cada uno con una función concreta:

| Fichero | Formato | Contenido |
|---|---|---|
| `maqueta/estructura.yaml` | YAML (texto estructurado, legible por personas y programas) | La jerarquía **Sitio › Área › Sistema › Equipo › Componente**. Para cada elemento indica su tipo, a qué elemento del modelo EPANET corresponde, qué tags (señales de sensores) tiene asociados y su configuración tal como está construido (*as-built*) |
| `maqueta/zona_toboganes.glb` | **glTF 2.0** binario, el estándar abierto de modelos 3D del consorcio Khronos (a menudo descrito como «el JPEG del 3D») | 43 objetos 3D: tramos de tubería, válvulas, bombas, vaso, torres, toboganes e instrumentos. Cada objeto se llama exactamente como su identificador y lleva en un campo de datos adicionales (`extras`) su tipo, el elemento del que depende en la jerarquía y sus tags |
| `maqueta/generar_maqueta.py` | Python | Genera los dos ficheros anteriores automáticamente a partir de la topología de EPANET y del catálogo de tags. De este modo, no hay geometría ni identificadores escritos a mano por separado que puedan quedar desactualizados |
| `frontend/maqueta.html` | Visor web | Carga el `.glb` con three.js (r170), una biblioteca para mostrar 3D en el navegador. Al hacer clic en un objeto muestra los valores **en vivo** de sus tags y, además, marca en rojo los elementos que señala el diagnóstico |

Asimismo, el `.glb` se puede abrir en cualquier visor glTF estándar o en Blender, donde los datos adicionales aparecen como propiedades personalizadas. Es decir, la maqueta no depende de nuestra aplicación para poder consultarse.

## 5.2 Jerarquía e identificadores

Organizamos la instalación en niveles, de lo más general a lo más concreto, igual que se haría en un sistema de gestión de mantenimiento: el parque contiene la zona de toboganes, la zona contiene la sala de bombas, la sala contiene las bombas, y así sucesivamente.

```
PARQUE-GAL-01 (parque ficticio; el resto del parque es contexto que no se simula)
└── ZONA-TOBOGANES
    ├── SALA-BOMBAS ......... P1, P2, PF-01, COL-ASP, COL-01, BP-01
    ├── DISTRIBUCION-Y-ATRACCIONES
    │   ├── RAMAL-A/B/C ..... VS-x (seccionamiento), VE-x (equilibrado), T-x1, T-x2
    │   └── TBG-A/B/C ....... VA-x (servicio), N-x (tobera)
    ├── VASO ................ VASO-01 (R0)
    └── INSTRUMENTACION ..... FT-TOT, FT-A/B/C, PT-ASP, PT-HDR, PT-A/B/C, JT-P1/P2, AT-CL/PH/TUR
```

Para leer los nombres de los instrumentos se sigue una convención habitual en la industria: la primera letra indica la magnitud medida (**F** caudal, *flow*; **P** presión; **J** potencia; **A** análisis químico) y la **T** indica transmisor. Así, FT-A es el caudalímetro del tobogán A y PT-HDR el sensor de presión del colector.

**Regla de identificadores.** Cada elemento tiene un único identificador, y ese mismo identificador aparece en todas partes: en el modelo hidráulico (`model/base_aquatwin.inp`), en el catálogo de tags, en el `.glb`, en la escena 3D del panel de control y en los mensajes del diagnóstico. Esto evita el problema típico de que un mismo equipo se llame de tres formas distintas según el documento. Además, una prueba automática (`test_maqueta_glb_ids_y_tags_coinciden`) lo vigila: comprueba que todos los tramos del modelo y todos los instrumentos están en el `.glb` con sus tags, que `TBG-A` lleva asociado `FT-A` y que `P1` depende de `SALA-BOMBAS`.

## 5.3 Vínculo con los tags (ejemplos del `.glb`)

Estos son algunos ejemplos de cómo cada objeto 3D queda ligado a sus señales:

| Nodo | Tipo | Depende de | Tags |
|---|---|---|---|
| P1 | bomba | SALA-BOMBAS | JT-P1, XA-P1, YS-P1 |
| TBG-A | tobogán | DISTRIBUCION-Y-ATRACCIONES | FT-A, PT-A, ZS-VA-A |
| VE-B | válvula de equilibrado | RAMAL-B | ZT-VE-B |
| T-COL | tubería | SALA-BOMBAS | FT-TOT |
| R0 | vaso | VASO | AT-CL, AT-PH, AT-TUR |

Gracias a este vínculo, al seleccionar la bomba P1 en el visor aparecen directamente su potencia (JT-P1), su alarma (XA-P1) y su estado de marcha (YS-P1).

## 5.4 Configuración as-built

En ingeniería, la documentación ***as-built*** («tal como se construyó») recoge cómo quedó realmente la instalación, que no siempre coincide con el proyecto inicial. Por ello, cada equipo e instrumento tiene en `estructura.yaml` los campos `fabricante`, `modelo`, `numero_serie`, `firmware`, `fecha_instalacion` y `ultima_calibracion`:
- Las bombas tienen fabricante y modelo, ya que proceden de la selección de proyecto con datos de catálogo (dato de clase A).
- Los toboganes tienen su referencia «tipo».
- **El número de serie, el firmware y las fechas figuran como «N/D (activo ficticio)».** No los hemos inventado, puesto que la instalación no existe y cualquier valor sería falso. En una instalación real se rellenarían con el acta de recepción de obra y los certificados de calibración de los instrumentos. A partir de ahí, el gemelo leería `ultima_calibracion` para ajustar la incertidumbre de cada instrumento: un sensor calibrado hace poco merece más confianza que uno calibrado hace años.

## 5.5 Uso de la maqueta en los servicios (no solo para visualizar)

La maqueta participa activamente en el funcionamiento del gemelo de tres maneras:

1. **Diagnóstico (SRV-2).** Cuando el gemelo detecta un modo de fallo, `live/maqueta.py` busca el elemento en la jerarquía y devuelve su ruta completa, sus componentes y sus tags relacionados. Por ejemplo, en la prueba de extremo a extremo E2E-03, una fuga se localiza en `PARQUE-GAL-01 › ZONA-TOBOGANES › DISTRIBUCION-Y-ATRACCIONES › RAMAL-A`, con los componentes VS-A, VE-A, T-A1 y T-A2 y los tags FT-A, ZS-VS-A y ZT-VE-A. De este modo, el jefe de mantenimiento sabe directamente qué válvula cerrar y qué medidas revisar, sin tener que interpretar planos.
2. **Visor en vivo.** `maqueta.html` colorea en rojo los objetos que señala el diagnóstico o cuyos datos no son fiables. Por otro lado, al seleccionar un objeto muestra sus tags con el valor actual, la calidad del dato y su antigüedad.
3. **Coherencia del sistema.** El catálogo de tags, el modelo hidráulico y la maqueta se generan a partir de las mismas fuentes. Así mismo, una prueba automática impide que se separen con el tiempo, que es uno de los problemas más comunes cuando la documentación de una instalación se mantiene a mano.

## 5.6 Limitaciones

- **La geometría es esquemática.** Las tuberías se representan como cilindros entre nodos, situados a las cotas del modelo, y las bombas y torres como cajas. No es un modelo BIM (el estándar de modelado de edificios con información detallada) ni procede de un levantamiento real, ya que la instalación es ficticia. Para la función que cumple, que es localizar y relacionar, este nivel de detalle es suficiente.
- **Dos vistas 3D.** La escena de la pestaña 1 del panel de control se construye con la misma topología a través de la API, pero no carga el `.glb`. En cambio, el visor `maqueta.html` sí lo carga. Ambas comparten identificadores, de modo que muestran la misma información.
