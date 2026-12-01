# Diccionario de datos

| Fichero | Columnas principales | Unidades | Clase |
|---|---|---|---|
| `raw/web/<ID>.{pdf,html,txt,meta.json}` | documento original, texto extraído, metadatos (URL, fecha UTC, SHA-256) | — | A (fuente) |
| `processed/lowara_ensc_4p50_qh.csv` | modelo, P2_nominal_kW, diametro_rodete_mm, eta_hidraulico_max_pct, Q_Ls, H_m, fuente_id, pagina | kW, mm, %, L/s, m | A |
| `results/<ID>/timeseries.csv` | t_h, hora, Q_TBG-x [L/s], p_tobera_TBG-x_m, P_x1_m, Q_TOT, P_ASP_m, P_HDR_m, P_MAN_m, Q_Px, H_Px_m, Pel_Px_kW, eta_Px, Q_fuga, clase_dato | h, L/s, m, kW | SINTETICO_SIMULADO (EPANET) |
| `results/S06/balance_vaso.csv` | nivel_rel_m, Q_bombeado, Q_retorno, Q_reposicion, Q_evaporacion, Q_arrastre, Q_lavado, Q_fuga | m, L/s | B/C |
| `results/S05/sensores.csv`, `ai/datasets/*.csv.gz` | FT-TOT, FT-A/B/C [L/s], PT-ASP/HDR/A/B/C [m], JT-P1/P2 [kW], label | — | SINTETICO_CON_RUIDO / FALLO_INYECTADO |
| `results/analisis/*.json|csv` | verificación, selección de bomba, calibración sintética, sensibilidad, economía | ver cada fichero | B/C |
| `synthetic/` | (vacío: los datos sintéticos se generan bajo demanda con semilla; ver ai/ y results/) | — | — |
