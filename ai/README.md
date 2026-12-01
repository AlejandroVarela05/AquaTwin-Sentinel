# IA del gemelo

- `experiments/run_ai_experiments.py` — experimento reproducible (semillas en el propio script). Uso: `python ai/experiments/run_ai_experiments.py --rep 3 --ntrain 150 --ntest 100` (~2 min).
- `experiments/resultados_ia.json` — métricas de M0, M1, M2 y Isolation Forest para sensores completos y mínimos, prueba normal y fuera de rango, sensibilidad al ruido.
- `datasets/indice_episodios.csv` — clase, severidad, sensor afectado, hora de inicio y semilla de cada episodio (réplica 0). `train_rep0_completa.csv.gz` y `test_rep0_completa.csv.gz` — lecturas sintéticas por minuto con su etiqueta (se regeneran; ignoradas por Git).
- `models/m1_residuos.json` — umbral, σ por sensor y firmas de fallo de M1.
- Código: `backend/app/aquatwin/sensors.py` (generador de lecturas y fallos), `detection.py` (M0, M1, M2).
- Comparativa razonada: `COMPARATIVA_MODELOS.md`.

Todos los datos son **sintéticos** (EPANET + modelo de error). Ninguna métrica describe sensores reales.
