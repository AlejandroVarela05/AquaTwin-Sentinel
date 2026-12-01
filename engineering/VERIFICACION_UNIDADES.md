# Verificación de unidades

| Magnitud | Unidad en EPANET (.inp, `Units LPS`) | Unidad en el código | Conversión | Dónde se prueba |
|---|---|---|---|---|
| Caudal | L/s | L/s (informes), m³/s (fórmulas) | 1 L/s = 0,001 m³/s = 3,6 m³/h | `test_conversiones_unidades` |
| Diámetro | mm | mm (parámetros), m (fórmulas) | /1000 | `test_velocidad_tubo_circular` |
| Rugosidad D-W | mm (en SI, EPANET la interpreta en mm) | mm | manual: 0,005 pies·10⁻³ = 0,0015 mm | `parametros.yaml` D-TUB-01 |
| Longitud, cota | m | m | — | — |
| Presión | m c.a. | m c.a. | 1 m c.a. ≈ 9,81 kPa | — |
| Coeficiente de emisor | (L/s)/m^0,5 | (L/s)/m^0,5 | C = Q/√p | `test_potencia_hidraulica_y_emisor`, `test_fuga_sigue_la_ley_del_orificio` |
| Curva de bomba | L/s – m | L/s – m | catálogo en l/s y m³/h: se usa la columna l/s | `test_curva_lowara_extraida_coincide_con_lecturas_de_la_grafica` |
| Rendimiento | % (curva EFFIC) | fracción 0-1 | ×100 | `test_rendimiento_parabolico_coincide_con_isolineas_del_catalogo` |
| Potencia | kW (informe de energía) | W → kW | /1000 | `verificacion.json`: 285,99 vs 286,12 kWh |
| Energía | kWh | kWh | Σ P·Δt (Δt = 5 min = 1/12 h) | idem |
| Lectura del binario EPANET | WNTR devuelve m³/s | L/s | ×1000 en `runner.py` | `test_caso_base_entrega_caudal_de_diseno` |
| Precio electricidad | €/kWh | €/kWh | Eurostat sin IVA | — |
| Agua | m³ | L/s·s/1000 | — | `test_s06_recirculacion_no_es_consumo` |

**Errores de unidades que detectamos y corregimos durante el desarrollo** (`docs/REGISTRO_EJECUCION.md`): el binario de EPANET leído con WNTR viene en m³/s aunque el .inp esté en L/s (lo multiplicamos por 1.000 en un único sitio); el catálogo mezcla l/s, m³/h y US gpm (usamos siempre la columna l/s y convertimos las lecturas de gráfica con 1 US gpm = 0,06309 L/s).
