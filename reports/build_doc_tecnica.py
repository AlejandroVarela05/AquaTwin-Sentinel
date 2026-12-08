"""Genera reports/DOCUMENTACION_TECNICA.pdf (y .md) a partir de docs/cap7/*.md.

    .venv/bin/python scripts/generar_matrices.py && .venv/bin/python reports/build_doc_tecnica.py

* Numera las tablas automáticamente («Tabla n.») con el título de la sección y su fuente.
* Las figuras ya llevan su pie numerado en los documentos («Fig. n.»).
* Bibliografía APA 7 al final: las fuentes leídas del proyecto (research/FUENTES.csv) más las propias de esta documentación.
"""
from __future__ import annotations

import csv
import os
import re
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "reports"))
from build_reports import bloque_repositorio, fix_lists, render  # noqa: E402

D = ROOT / "docs" / "cap7"
ORDEN = ["00_INDICE.md", "01_CONOPS.md", "02_REQUISITOS.md", "02b_FICHAS_REQ_Y_TRAZABILIDAD.md", "03_DOCUMENTO_DISENO.md",
         "04_ESPECIFICACION_INTERFACES.md", "04b_CATALOGO_TAGS.md", "05_MAQUETA_DIGITAL.md", "06_FICHAS_MODELOS.md",
         "07_DESPLIEGUE_Y_OPERACION.md", "08_VERIFICACION_Y_SOSTENIMIENTO.md", "08b_MATRIZ_VERIFICACION.md", "09_GLOSARIO.md"]
EXTRA_REFS = [
    "- Khronos Group. (2021). *glTF 2.0 Specification* [especificación técnica]. https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html",
    "- Kritzinger, W., Karner, M., Traar, G., Henjes, J., & Sihn, W. (2018). Digital Twin in manufacturing: A categorical literature review and classification. *IFAC-PapersOnLine, 51*(11), 1016–1022.",
    "- OASIS. (2014). *MQTT Version 3.1.1* (OASIS Standard) [especificación técnica].",
]


def ajustar_rutas(md: str, base: Path) -> str:
    """Reescribe las rutas de las imágenes relativas a reports/, que es donde se escriben el .md
    final y el HTML temporal del PDF. Así las figuras se ven también al abrir el .md en GitHub."""
    def rep(m):
        p = (base / m.group(2)).resolve()
        return f"![{m.group(1)}]({os.path.relpath(p, ROOT / 'reports')})"
    return re.sub(r"!\[([^\]]*)\]\(([^)]+)\)", rep, md)


def numerar_tablas(md: str) -> str:
    out, n, seccion, prev_tabla = [], 0, "", False
    for ln in md.split("\n"):
        h = re.match(r"^#{1,3}\s+(.*)", ln)
        if h:
            seccion = re.sub(r"[*`]", "", h.group(1)).strip()
        es_tabla = ln.startswith("|")
        if es_tabla and not prev_tabla:
            n += 1
            if out and out[-1].strip():
                out.append("")
            out.append(f"*Tabla {n}. {seccion}. Fuente: elaboración propia a partir del repositorio.*")
            out.append("")
        out.append(ln)
        prev_tabla = es_tabla
    return "\n".join(out)


def referencias() -> str:
    refs = []
    for r in csv.DictReader((ROOT / "research" / "FUENTES.csv").open(encoding="utf-8")):
        if r["estado_verificacion"] not in ("VERIFICADA_DESCARGADA", "DOCUMENTO_LOCAL_LEIDO"):
            continue
        year = r["fecha_documento"][:4] if r["fecha_documento"][:4].isdigit() else "s. f."
        url = f" {r['url']}" if r["url"] else ""
        cons = f" Consultado el {r['fecha_consulta']}." if r["url"] else ""
        refs.append(f"- {r['autor_institucion']}. ({year}). *{r['titulo']}* [{r['tipo_documento']}].{url}{cons}")
    return "\n".join(sorted(refs + EXTRA_REFS))


def main():
    partes = []
    for f in ORDEN:
        txt = (D / f).read_text(encoding="utf-8")
        partes.append(ajustar_rutas(txt, D))
    md = "\n\n".join(partes)
    md += "\n\n# Bibliografía\n\nFormato APA 7. Solo fuentes leídas (las normas UNE/EN de pago no se han leído y no se citan como fuente de ningún umbral).\n\n" + referencias() + "\n"
    md = numerar_tablas(fix_lists(md))
    (ROOT / "reports" / "DOCUMENTACION_TECNICA.md").write_text(md, encoding="utf-8")
    cover = ("<div class='cover'><div><p class='sub'>Gemelos Digitales · Proyecto · Documentación técnica (capítulo 7)</p><h1>AquaTwin Sentinel</h1>"
             "<p class='sub'>Gemelo digital de la zona de tres toboganes de un parque acuático ficticio en Galicia: flujo de datos en vivo por MQTT, "
             "modelo EPANET calibrado y validado, diagnóstico, recomendación con lazo de retorno supervisado</p></div>"
             f"{bloque_repositorio()}"
             f"<div class='band'><b>Equipo:</b> Alejandro Varela García · Nicolás Bentosinos Bouchot<br><b>Versión:</b> 1.1 · <b>Fecha de realización:</b> diciembre de 2026</div>"
             "<p style='font-size:9pt;color:#555'>Prototipo académico. El activo es un simulador (datos sintéticos). Los únicos datos reales usados para validar son los del catálogo "
             "del fabricante de las bombas. No es un proyecto visado ni una autorización de operación.</p></div>")
    render(md, "Documentación técnica", ROOT / "reports" / "DOCUMENTACION_TECNICA.pdf", cover, toc=True)
    print("generado reports/DOCUMENTACION_TECNICA.pdf")


if __name__ == "__main__":
    main()
