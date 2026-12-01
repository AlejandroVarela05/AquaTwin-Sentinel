# 5. Maqueta digital

## 5.1 Ficheros

| Fichero | Formato | Contenido |
|---|---|---|
| `maqueta/estructura.yaml` | YAML | Jerarquía **Sitio › Área › Sistema › Equipo › Componente**, con el tipo, el elemento del modelo EPANET, los tags y la configuración as-built de cada nodo |
| `maqueta/zona_toboganes.glb` | **glTF 2.0** binario (estándar de Khronos) | 43 objetos 3D: tramos, válvulas, bombas, vaso, torres, toboganes e instrumentos. Cada nodo se llama como su identificador y lleva en `extras` su tipo, su padre en la jerarquía y sus tags |
| `maqueta/generar_maqueta.py` | Python | Genera ambos ficheros desde la topología de EPANET y el catálogo de tags. No hay geometría ni identificadores escritos a mano por separado |
| `frontend/maqueta.html` | Visor web | Carga el `.glb` (GLTFLoader de three.js r170). Al hacer clic en un objeto muestra los valores **en vivo** de sus tags y marca en rojo los elementos que señala el diagnóstico |

El `.glb` se abre también en cualquier visor glTF estándar o en Blender (los `extras` aparecen como propiedades personalizadas).

## 5.2 Jerarquía e identificadores

```
PARQUE-GAL-01 (parque ficticio; resto = entorno contextual no simulado)
└── ZONA-TOBOGANES
    ├── SALA-BOMBAS ......... P1, P2, PF-01, COL-ASP, COL-01, BP-01
    ├── DISTRIBUCION-Y-ATRACCIONES
    │   ├── RAMAL-A/B/C ..... VS-x (seccionamiento), VE-x (equilibrado), T-x1, T-x2
    │   └── TBG-A/B/C ....... VA-x (servicio), N-x (tobera)
    ├── VASO ................ VASO-01 (R0)
    └── INSTRUMENTACION ..... FT-TOT, FT-A/B/C, PT-ASP, PT-HDR, PT-A/B/C, JT-P1/P2, AT-CL/PH/TUR
```

**Regla de identificadores:** un solo identificador por elemento, el mismo en `model/base_aquatwin.inp`, en el catálogo de tags, en el `.glb`, en la escena 3D del dashboard y en los mensajes del diagnóstico. La prueba `test_maqueta_glb_ids_y_tags_coinciden` comprueba que todos los tramos del modelo y todos los instrumentos están en el `.glb` con sus tags, y que `TBG-A` lleva `FT-A` y `P1` cuelga de `SALA-BOMBAS`.

## 5.3 Vínculo con los tags (ejemplos del `.glb`)

| Nodo | Tipo | Padre | Tags |
|---|---|---|---|
| P1 | bomba | SALA-BOMBAS | JT-P1, XA-P1, YS-P1 |
| TBG-A | tobogán | DISTRIBUCION-Y-ATRACCIONES | FT-A, PT-A, ZS-VA-A |
| VE-B | válvula de equilibrado | RAMAL-B | ZT-VE-B |
| T-COL | tubería | SALA-BOMBAS | FT-TOT |
| R0 | vaso | VASO | AT-CL, AT-PH, AT-TUR |

## 5.4 Configuración as-built

Cada equipo e instrumento tiene en `estructura.yaml` los campos `fabricante`, `modelo`, `numero_serie`, `firmware`, `fecha_instalacion` y `ultima_calibracion`.
- Las bombas tienen fabricante y modelo (selección de proyecto, dato A).
- Los toboganes tienen su referencia «tipo».
- **Número de serie, firmware y fechas: «N/D (activo ficticio)».** No los inventamos. En una instalación real se rellenarían con la recepción de obra y los certificados de calibración de los instrumentos. El gemelo leería `ultima_calibracion` para ajustar la incertidumbre de cada instrumento.

## 5.5 Uso de la maqueta en los servicios (no solo visualización)

1. **Diagnóstico (SRV-2).** Cuando el gemelo diagnostica un modo de fallo, `live/maqueta.py` localiza el elemento en la jerarquía y devuelve su ruta, sus componentes y sus tags relacionados. Ejemplo real de E2E-03: una fuga → `PARQUE-GAL-01 › ZONA-TOBOGANES › DISTRIBUCION-Y-ATRACCIONES › RAMAL-A`, con los componentes VS-A, VE-A, T-A1 y T-A2 y los tags FT-A, ZS-VS-A y ZT-VE-A. Así el jefe de mantenimiento sabe qué válvula cerrar y qué medidas revisar.
2. **Visor en vivo.** `maqueta.html` colorea en rojo los objetos señalados por el diagnóstico o con datos no fiables, y al seleccionar un objeto muestra sus tags con valor, calidad y edad.
3. **Coherencia del sistema.** El catálogo, el modelo y la maqueta se generan desde las mismas fuentes; una prueba automática impide que diverjan.

## 5.6 Limitaciones

- La geometría es esquemática: tuberías como cilindros entre nodos con las cotas del modelo, y cajas para bombas y torres. No es un modelo BIM ni un levantamiento real.
- La escena del dashboard (pestaña 1) se construye con la misma topología vía API, pero no carga el `.glb`. El visor `maqueta.html` sí lo carga.
