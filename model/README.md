# Modelo EPANET 2.2

| Fichero | Contenido |
|---|---|
| `parametros.yaml` | Todos los parámetros con valor, unidad, clase (A/B/C), `data_id` y `fuente_id` |
| `equilibrado.yaml` | Coeficientes K de las válvulas de equilibrado (clase B, puesta en marcha simulada) |
| `generar_modelo.py` | Generador idempotente: valida procedencia → equilibra → escribe y ejecuta los .inp |
| `base_aquatwin.inp` / `.rpt` | Caso base instantáneo (13:00), portable (abre en EPANET 2.2 y en WNTR) |
| `base_aquatwin_eps.inp` / `.rpt` | Jornada de 24 h, paso de 5 min, bombas de 10:00 a 19:30 |
| `demo_calibracion_sintetica.inp` | **Demostración** de calibración con verdad virtual; no es un modelo calibrado |

## Elementos (IDs estables, iguales en P&ID, API y 3D)
- **R0** embalse (vaso de llegada, carga 100,00 m). Justificación y límites: docs/DECISIONES.md D-03.
- **T-ASP, PF-01** aspiración DN350 y prefiltro (K = 2,0 hipótesis).
- **P1** e-NSC 150-315/300 (curva `C-P1`, rendimiento `E-P1`); **P2** e-NSC 125-250/150 (`C-P2`, `E-P2`). Curvas de la tabla del catálogo (pág. 43) sin los puntos de meseta repetidos (EPANET exige altura decreciente; error < 0,1 m). Rendimiento = bomba (parabólico) × motor IE3.
- **CV-P1/CV-P2** retención + compuerta + codo; **BP-01** by-pass de caudal mínimo DN20 al vaso; **T-COL** colector DN300.
- Por ramal x ∈ {A, B, C}: **VS-x** seccionamiento, **T-x1** zanja (en A, **T-A1a/T-A1b** con el punto de fuga **J-AL → LK-A → J-LK**), **VE-x** TCV de equilibrado, **T-x2** montante con retención (status CV), **VA-x** aislamiento, **N-x** tobera con **emisor** (q = C·p^0,5, C = Q_diseño/√1,5).
- **Controles** (en EPS): arranque/parada horaria, fallos (`LINK P1 CLOSED AT CLOCKTIME 14:00`), arranque de reserva, cierres de toboganes, reequilibrado temporizado de TCV, apertura de fuga.
- **Opciones:** `Units LPS`, `Headloss D-W`, `Emitter Exponent 0.5`, `Demand Model DDA` (las salidas son emisores, dependientes de la presión por construcción; la variante de demanda fija se usa solo para comparar, S02).

## Qué no hace el modelo
No calcula el canal en lámina libre, ni transitorios, ni el nivel del vaso (balance aparte), ni la calidad del agua.
