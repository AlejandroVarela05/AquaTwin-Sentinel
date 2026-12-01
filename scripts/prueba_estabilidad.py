"""Prueba de estabilidad: operación normal durante N minutos (sin fallos provocados) con el sistema en marcha.
Cuenta los ciclos con diagnóstico anómalo o alertas, la edad máxima de los datos y los mensajes perdidos.
    .venv/bin/python scripts/prueba_estabilidad.py [minutos]   -> docs/evidencias/estabilidad.json
"""
import json
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
G = "http://127.0.0.1:8765"


def main(minutos: float = 10.0):
    n = anom = 0
    edad_max = 0.0
    estados, alertas = {}, set()
    t0 = time.time()
    perd0 = None
    while time.time() - t0 < minutos * 60:
        d = json.loads(urllib.request.urlopen(G + "/api/vivo/estado", timeout=10).read())
        n += 1
        e = d["diagnostico"].get("estado")
        estados[e] = estados.get(e, 0) + 1
        if e != "normal" or d["alertas_activas"]:
            anom += 1
            alertas |= {a["id"] for a in d["alertas_activas"]}
        edad_max = max(edad_max, max((t.get("edad_s") or 0) for t in d["tags"].values()))
        perd0 = d["conector"]["mensajes_perdidos_por_secuencia"] if perd0 is None else perd0
        perd = d["conector"]["mensajes_perdidos_por_secuencia"] - perd0
        time.sleep(2)
    out = {"minutos": minutos, "muestras": n, "muestras_con_alarma": anom, "estados_diagnostico": estados,
           "alertas_vistas": sorted(alertas), "edad_max_dato_s": round(edad_max, 1), "mensajes_perdidos": perd,
           "ok": anom == 0 and perd == 0}
    (ROOT / "docs" / "evidencias" / "estabilidad.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
    print(json.dumps(out, ensure_ascii=False))
    return 0 if out["ok"] else 1


if __name__ == "__main__":
    sys.exit(main(float(sys.argv[1]) if len(sys.argv) > 1 else 10.0))
