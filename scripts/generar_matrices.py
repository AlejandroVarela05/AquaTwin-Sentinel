"""Genera desde docs/cap7/requisitos.yaml:
  docs/cap7/02b_FICHAS_REQ_Y_TRAZABILIDAD.md   fichas REQ + matriz capacidad -> requisito -> componente -> prueba
  docs/cap7/08b_MATRIZ_VERIFICACION.md         método, lugar, resultado y evidencia de cada requisito
  docs/cap7/matriz_verificacion.csv
Resultados: docs/evidencias/pytest.xml (pytest --junitxml) y docs/evidencias/e2e_resultados.json.
    .venv/bin/python -m pytest --junitxml=docs/evidencias/pytest.xml && .venv/bin/python scripts/generar_matrices.py
"""
from __future__ import annotations

import csv
import json
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / "docs" / "cap7"
EV = ROOT / "docs" / "evidencias"
METODO = {"P": "Prueba automática", "E": "Prueba de extremo a extremo", "A": "Análisis", "N": "Inspección"}
E2E_KEYS = {"E2E-01": "E2E-01_normal", "E2E-02": "E2E-02_disparo_P1", "E2E-03": "E2E-03_fuga_A", "E2E-04": "E2E-04_FT-B_congelado",
            "E2E-05": "E2E-05_corte", "E2E-06": "E2E-06_seguridad", "E2E-07": "E2E-07_cloro"}


def cargar():
    return yaml.safe_load((D / "requisitos.yaml").read_text(encoding="utf-8"))


def resultados_pytest() -> dict:
    f = EV / "pytest.xml"
    if not f.exists():
        return {}
    out = {}
    for tc in ET.parse(f).getroot().iter("testcase"):
        st = "PASA"
        if tc.find("failure") is not None or tc.find("error") is not None:
            st = "FALLA"
        elif tc.find("skipped") is not None:
            st = "OMITIDA"
        base = tc.get("name").split("[")[0]  # pruebas parametrizadas: nombre[param]
        if out.get(base) != "FALLA":
            out[base] = "FALLA" if st == "FALLA" else out.get(base, st)
    return out


def resultados_e2e() -> dict:
    f = EV / "e2e_resultados.json"
    if not f.exists():
        return {}
    d = json.loads(f.read_text(encoding="utf-8"))
    return {k: ("PASA" if d.get(v, {}).get("ok") else "FALLA") for k, v in E2E_KEYS.items() if v in d}


def estado(ref: str, py: dict, e2e: dict) -> tuple[str, str]:
    if ref.startswith("test_"):
        return py.get(ref, "SIN EJECUTAR"), "pytest local (macOS, Python 3.11)"
    if ref.startswith("E2E-"):
        return e2e.get(ref, "SIN EJECUTAR"), "sistema desplegado en local (bróker + activo + gemelo)"
    if ref.startswith("PENDIENTE"):
        return "NO VERIFICADO", "requiere otra máquina (acción de las personas)"
    return ("EVIDENCIA" if (ROOT / ref).exists() else "FALTA EVIDENCIA"), "inspección de la evidencia registrada"


def main():
    r = cargar()
    py, e2e = resultados_pytest(), resultados_e2e()
    caps, comps, reqs = r["capacidades"], r["componentes"], r["requisitos"]
    fichas = ["# Fichas de requisitos y trazabilidad (generado)", "",
              "Este apartado lo genera automáticamente `scripts/generar_matrices.py` a partir de `docs/cap7/requisitos.yaml`, el fichero único donde están escritos los requisitos. "
              "Primero se muestra la **trazabilidad**, es decir, de qué capacidad nace cada requisito, qué componentes lo hacen posible y qué pruebas lo comprueban. "
              "La trazabilidad se presenta en los dos sentidos: de la capacidad a la prueba y, a la inversa, del componente a los requisitos que atiende. "
              "Después se incluye la ficha completa de cada requisito.", "",
              "## Matriz de trazabilidad: capacidad → requisito → componente → prueba", "",
              "| Capacidad | Requisito | Prioridad | Componentes | Pruebas |", "|---|---|---|---|---|"]
    for q in reqs:
        fichas.append(f"| {q['cap']} | {q['id']} | {'Imprescindible' if q['prio'] == 'I' else 'Deseable'} | {', '.join(q['comp'])} | {'<br>'.join(q['pruebas'])} |")
    fichas += ["", "## Trazabilidad inversa: componente → requisitos", "", "| Componente | Descripción | Requisitos |", "|---|---|---|"]
    for c, desc in comps.items():
        fichas.append(f"| {c} | {desc} | {', '.join(q['id'] for q in reqs if c in q['comp'])} |")
    fichas += ["", "## Capacidad → requisitos", "", "| Capacidad | Servicio | Usuario | Requisitos |", "|---|---|---|---|"]
    for c, v in caps.items():
        fichas.append(f"| {c} {v['nombre']} | {v['servicio']} | {v['usuario']} | {', '.join(q['id'] for q in reqs if q['cap'] == c)} |")
    fichas += ["", "## Fichas REQ", ""]
    for q in reqs:
        fichas += [f"### {q['id']}", "", "| Campo | Valor |", "|---|---|",
                   f"| Enunciado | {q['texto']} |", f"| Capacidad de origen | {q['cap']} — {caps[q['cap']]['nombre']} |",
                   f"| Usuario beneficiario | {caps[q['cap']]['usuario']} |",
                   f"| Prioridad | {'Imprescindible' if q['prio'] == 'I' else 'Deseable'} |",
                   f"| Componente(s) | {', '.join(f'{c} ({comps[c]})' for c in q['comp'])} |",
                   f"| Criterio de aceptación (medible) | {q['criterio']} |", f"| Método de verificación | {METODO[q['metodo']]} |",
                   f"| Prueba(s) | {', '.join(q['pruebas'])} |", ""]
    (D / "02b_FICHAS_REQ_Y_TRAZABILIDAD.md").write_text("\n".join(fichas), encoding="utf-8")
    filas = []
    for q in reqs:
        res = [(ref, *estado(ref, py, e2e)) for ref in q["pruebas"]]
        sts = {s for _, s, _ in res}
        glob = "CUMPLE" if sts <= {"PASA", "EVIDENCIA"} else ("NO VERIFICADO" if "NO VERIFICADO" in sts or "SIN EJECUTAR" in sts or "FALTA EVIDENCIA" in sts else "NO CUMPLE")
        filas.append({"requisito": q["id"], "prioridad": q["prio"], "metodo": METODO[q["metodo"]], "lugar": "; ".join(sorted({l for *_, l in res})),
                      "criterio": q["criterio"], "evidencias": "; ".join(f"{a} [{b}]" for a, b, _ in res), "resultado": glob})
    with open(D / "matriz_verificacion.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(filas[0]))
        w.writeheader()
        w.writerows(filas)
    n = {k: sum(x["resultado"] == k for x in filas) for k in ("CUMPLE", "NO CUMPLE", "NO VERIFICADO")}
    mv = ["# Matriz de verificación (generada)", "",
          "Esta matriz se genera automáticamente a partir de los resultados reales de las pruebas (`docs/evidencias/pytest.xml`, `docs/evidencias/e2e_resultados.json`) y de las evidencias de inspección registradas. "
          "Para cada requisito indica cómo se verifica, dónde, con qué criterio y qué resultado se obtuvo. Gracias a ello, la documentación no puede afirmar que algo funciona si las pruebas dicen lo contrario. "
          f"**{n['CUMPLE']} cumplen · {n['NO CUMPLE']} no cumplen · {n['NO VERIFICADO']} sin verificar** de {len(filas)}.", "",
          "| Requisito | Prio. | Método | Lugar | Criterio | Evidencias [resultado] | Resultado |", "|---|---|---|---|---|---|---|"]
    for x in filas:
        mv.append(f"| {x['requisito']} | {x['prioridad']} | {x['metodo']} | {x['lugar']} | {x['criterio']} | {x['evidencias'].replace('; ', '<br>')} | **{x['resultado']}** |")
    (D / "08b_MATRIZ_VERIFICACION.md").write_text("\n".join(mv) + "\n", encoding="utf-8")
    catalogo_md()
    print(f"{len(reqs)} requisitos · {n}")


def catalogo_md():
    c = yaml.safe_load((ROOT / "config" / "catalogo_tags.yaml").read_text(encoding="utf-8"))
    L = ["# Catálogo de tags (generado)", "", f"Este catálogo recoge todas las señales (tags) que el activo envía al gemelo y se genera automáticamente desde `config/catalogo_tags.yaml` (versión {c['version_catalogo']}). "
         f"Todos los tópicos MQTT cuelgan de la raíz `{c['raiz_topicos']}`. Cada señal se publica cada {c['periodo_publicacion_s']} s y, si pasan más de {c['factor_obsolescencia']} periodos sin recibirla, el gemelo la considera obsoleta y deja de fiarse de ella. "
         "Los nombres siguen la norma ISA-5.1 (la primera letra indica la magnitud: F caudal, P presión, J potencia, A análisis) junto con el identificador del elemento del modelo EPANET. "
         "Los rangos y las precisiones (σ, la incertidumbre de cada instrumento, relativa y absoluta) son hipótesis de clase C, basadas en la clase de instrumento habitual y no en una ficha de fabricante concreta.", "",
         "| Tag | Descripción | Tipo | Unidad | Rango | σ (rel · abs) | Elemento del modelo | Equipo (maqueta) | Tópico |", "|---|---|---|---|---|---|---|---|---|"]
    for t in c["tags"]:
        sig = f"{t.get('sigma_rel', 0)} · {t.get('sigma_abs', 0)}" if t.get("sigma_abs") is not None else "—"
        L.append(f"| {t['id']} | {t['descripcion']} | {t['tipo']} | {t['unidad']} | {t['rango'][0]} – {t['rango'][1]} | {sig} | {t['elemento']} | {t.get('equipo', '')} | `{t['clase']}/{t['id']}` |")
    (D / "04b_CATALOGO_TAGS.md").write_text("\n".join(L) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
