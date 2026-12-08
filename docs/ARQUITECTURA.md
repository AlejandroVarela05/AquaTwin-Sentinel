# Arquitectura

```
 model/parametros.yaml ──► aquatwin.params (valida procedencia) ──► aquatwin.network (topología, IDs estables, .inp)
                                                                     │
 data/processed/lowara_*.csv (curvas A) ─────────────────────────────┘
                                                                     ▼
                                        aquatwin.runner ── EPANET 2.2 (libepanet de WNTR) ──► .rpt / .out
                                                                     │
          ┌───────────────────────┬──────────────────────┬──────────┴─────────┬────────────────────────┐
          ▼                       ▼                      ▼                    ▼                        ▼
 aquatwin.evaluation      aquatwin.scenarios(_extra)  aquatwin.sensors   aquatwin.decision        aquatwin.balance
 (ventanas, KPIs,          S00-S09 → results/<ID>/     (telemetría        (opciones EPANET,        (vaso fuera de
  energía)                 + manifest.json             sintética)         restricciones duras)     EPANET)
                                                          ▼
                                                   aquatwin.detection (M0, M1, M2) ─► ai/experiments
          └──────────────► aquatwin.analysis (verificación, selección de bomba, calibración, sensibilidad, economía)
                                                          ▼
               aquatwin.aquabot (offline; LLM opcional)   aquatwin.api.main (FastAPI)
                                                          ▼
                                      frontend/ (HTML + Three.js + Chart.js): 3D, 8 pestañas
                                                          ▼
                     reports/ (memoria PDF desde los JSON)  ·  assets/ (capturas y GIF)  ·  tests/ (105 pruebas)
```

**Principio:** un único origen de la verdad. Todo número mostrado sale de EPANET (resultados guardados o cálculo en vivo por la API) o de ficheros de parámetros con procedencia. El frontend no contiene cifras de simulación (test `test_frontend_no_contiene_resultados_fijos`).

**Niveles (RAMI/Purdue, orientativo):** campo (sensores virtuales), control (no existe: el sistema no actúa), operación (API + motor de decisión), empresa (economía e informes).

**Gemelo en vivo (implementado el 30/11/2026):**

```
simulador/ (activo: EPANET + verdad oculta) ──MQTT V/Q/K──► broker/ (Argon2, ACL, TLS) ──► live/connector.py (conector único)
        ▲                                                                                     │ 1) lago en bruto (live/lake.py)
        │ comando (tras confirmar el OPERADOR)                                                ▼ 2) live/engine.py: calidad → EPANET calibrado
        └──────────────────────────────── API /api/vivo/* (roles) ◄── diagnóstico, alertas, recomendación (decision.py), maqueta
```

Diseño completo: `docs/cap7/03_DOCUMENTO_DISENO.md`; interfaces: `docs/cap7/04_ESPECIFICACION_INTERFACES.md`.

**Madurez:** nivel 4 de 5 en nuestra escala de trabajo (prescriptivo con lazo de retorno supervisado) **sobre un activo simulado**. Frente a una instalación real no hay conexión: para conectarla bastaría una pasarela que publique el mismo catálogo de tags (`config/catalogo_tags.yaml`) en el bróker.
