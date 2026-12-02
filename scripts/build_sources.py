"""Construye research/FUENTES.csv, research/FUENTES.bib y research/MATRIZ_EQUIPOS.csv.

Las fechas de consulta, URL finales y SHA-256 salen de data/raw/web/*.meta.json (lo que realmente
descargamos). Las descripciones bibliográficas las escribimos nosotros a partir de la portada de cada
documento. No inventamos DOI ni páginas: si no las conocemos, el campo queda vacío.
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend" / "app"))
from aquatwin.params import iter_params  # noqa: E402

WEB = ROOT / "data" / "raw" / "web"

DESC = {
    "L01_RD742_2013_con": ("Real Decreto 742/2013, de 27 de septiembre, por el que se establecen los criterios técnico-sanitarios de las piscinas (texto consolidado)", "España. Ministerio de Sanidad, Servicios Sociales e Igualdad", "2013-09-27 (consolidado 2026-11-06)", "legislación (consolidación informativa)", "Arts. 2-16, anexos I-V"),
    "L01b_RD742_analisis": ("Análisis jurídico del RD 742/2013 (referencias posteriores)", "Agencia Estatal Boletín Oficial del Estado", "2026", "ficha BOE", "Referencias posteriores"),
    "L02_RD952_2026": ("Real Decreto 952/2026, de 4 de noviembre, por el que se regula el registro y las condiciones de autorización, fabricación, comercialización y uso de biocidas", "España. Ministerio de la Presidencia, Justicia y Relaciones con las Cortes", "2026-11-04 (BOE 2026-11-06)", "legislación (texto original)", "Art. 16; disp. derogatoria única h); disp. final tercera"),
    "L03_D119_2019_ficha": ("Ficha del Decreto 119/2019 en el Portal de Transparencia", "Xunta de Galicia", "2019", "ficha administrativa", "—"),
    "L03b_D119_2019_DOG_es": ("Decreto 119/2019, de 19 de septiembre, por el que se regulan los criterios higiénico-sanitarios de las piscinas de Galicia", "Xunta de Galicia. Consellería de Sanidade", "2019-09-19 (DOG 2019-10-08)", "legislación autonómica (publicación original)", "Arts. 3, 4, 12-20"),
    "L04_RD487_2022_con": ("Real Decreto 487/2022, de 21 de junio, por el que se establecen los requisitos sanitarios para la prevención y el control de la legionelosis (consolidado)", "España. Ministerio de Sanidad", "2022-06-21 (consolidado 2024-07-03)", "legislación (consolidación informativa)", "Art. 3; anexo I"),
    "L04b_RD487_analisis": ("Análisis jurídico del RD 487/2022 (modificación por RD 614/2024)", "Agencia Estatal Boletín Oficial del Estado", "2026", "ficha BOE", "Referencias posteriores"),
    "N01_EN1069_1_2026": ("EN 1069-1:2026 Water slides - Part 1 (ficha de producto)", "AENOR (tienda en línea)", "2026-07-29", "ficha comercial de norma", "Detalle de la norma"),
    "N02_DIN_EN1069_2_2026": ("DIN EN 1069-2:2026-09 Water slides - Part 2: Instructions (ficha de producto)", "AENOR (tienda en línea)", "2026-09-01", "ficha comercial de norma", "Detalle de la norma"),
    "N03_UNE_EN15288_1": ("UNE-EN 15288-1:2019+A1:2025 Piscinas de uso público. Parte 1 (ficha de producto)", "AENOR (tienda en línea)", "2025-03-26", "ficha comercial de norma", "Detalle de la norma"),
    "N04_UNE_EN13451_3": ("UNE-EN 13451-3:2023+A1:2026 Equipamiento para piscinas. Parte 3 (ficha de producto)", "AENOR (tienda en línea)", "2026-01-21", "ficha comercial de norma", "Detalle de la norma"),
    "T01_EPANET_EPA": ("EPANET: Application for Modeling Drinking Water Distribution Systems", "U.S. Environmental Protection Agency", "s. f.", "web institucional", "—"),
    "T02_EPANET_MANUAL_22": ("EPANET 2.2 Manual del usuario (versión en español)", "U.S. Environmental Protection Agency", "2021", "manual técnico", "Tabla 3.2 y 3.3 (pág. PDF 36); Emisores (pág. PDF 33); opciones DEMAND MODEL (pág. PDF 170)"),
    "T03_WNTR_GITHUB": ("WNTR: Water Network Tool for Resilience (repositorio)", "USEPA / Sandia National Laboratories", "s. f.", "repositorio de software", "README"),
    "E03_WHITEWATER_301_GUIDE": ("Water Slide Guide 301", "WhiteWater West Industries", "2022", "catálogo de fabricante", "Págs. PDF 28-30 (impresas 55-59): tablas de especificaciones de body slides"),
    "E04_AQUARENA_IMAGE2017": ("AQUARENA image brochure 2017 (EN)", "AQUARENA", "2017", "catálogo de fabricante", "Pág. PDF 14 (TurboSlide)"),
    "E05_AQUARENA_AQUARACER": ("AquaRacer (ficha web)", "AQUARENA", "s. f.", "ficha de producto", "Operational/Technical data"),
    "E06_AQUARENA_TURBOSLIDE": ("TurboSlide (ficha web)", "AQUARENA", "s. f.", "ficha de producto", "Technical data: starting height 6-20 m; water volume 90-120 m3/h"),
    "E07_AQUARENA_FLUMES": ("Bodyslide flumes / open water slides (ficha web)", "AQUARENA", "s. f.", "ficha de producto", "Operational data: water volume bodyslide 90-120 m3/h; capacity 150 persons/h"),
    "E01_POLIN_BODY_SLIDES": ("Body slides (ficha web)", "Polin Waterparks", "s. f.", "ficha de producto", "—"),
    "E02_POLIN_AQUATUBE": ("AquaTube (ficha web)", "Polin Waterparks", "s. f.", "ficha de producto", "—"),
    "B02_LOWARA_ENSC_2015_DE": ("e-NSC Baureihe 50 Hz - Technischer Katalog (cod. 191002953 Rev. C, 03/2015)", "Xylem / Lowara", "2015-03", "catálogo técnico de fabricante", "Pág. 43 (tabla 4 polos); págs. 104, 108, 109 (curvas)"),
    "B01_LOWARA_ENSC_KATALOG_DE": ("e-NSC Katalog (URL del buscador)", "Xylem / Lowara", "s. f.", "catálogo técnico", "—"),
    "R01_UE_2019_1781_DOUE": ("Reglamento (UE) 2019/1781 de la Comisión, de 1 de octubre de 2019, requisitos de diseño ecológico para motores eléctricos y variadores de velocidad", "Comisión Europea (DOUE L 272, copia BOE)", "2019-10-01", "legislación UE (DOUE)", "Anexo I, cuadro 2 (pág. 84-85 DOUE)"),
    "R01_UE_2019_1781": ("Reglamento (UE) 2019/1781 (EUR-Lex, HTML)", "Comisión Europea", "2019", "legislación UE", "—"),
    "R01_UE_2019_1781_pdf": ("Reglamento (UE) 2019/1781 (EUR-Lex, PDF)", "Comisión Europea", "2019", "legislación UE", "—"),
    "R02_EUROSTAT_NRG_PC_205_ES": ("Electricity prices for non-household consumers - bi-annual data (nrg_pc_205), ES, 500-1999 MWh", "Eurostat", "2026-10-19", "dataset oficial", "2026-S1, sin IVA"),
    "R02b_EUROSTAT_NRG_PC_205_ES_MWH20_499": ("Electricity prices for non-household consumers - bi-annual data (nrg_pc_205), ES, 20-499 MWh", "Eurostat", "2026-10-19", "dataset oficial", "2026-S1, sin IVA, 0,1631 EUR/kWh"),
    "R03_INE_ESSA2024": ("Estadística sobre el suministro y saneamiento del agua. Año 2024", "Instituto Nacional de Estadística", "2026-07-02", "estadística oficial", "Coste unitario del agua por CC. AA. (Galicia 1,29 EUR/m3)"),
}
LOCAL = {
    "D01_CONTRATO_2026_2027": ("Contrato de Enseñanza-Aprendizaje «Empresa Inteligente y Gemelos Digitales» G26GXX4.08A, curso 2026-2027", "UIE", "2026-09", "documento docente", "Págs. 3-4, 21-24, 34-35"),
    "D02_CASO_NAVAL": ("Caso naval: informe al armador (enunciado)", "UIE", "2026-10", "documento docente", "—"),
    "D03_CASO_NAVAL_RUBRICA": ("Caso naval: rúbrica", "UIE", "2026-10", "documento docente", "—"),
    "D04_PRACTICA_CIUDAD": ("Práctica ciudad: la ampliación de Outeiro (enunciado)", "UIE", "2026-10", "documento docente", "—"),
    "D05_PRACTICA_CIUDAD_RUBRICA": ("Práctica ciudad: rúbrica", "UIE", "2026-10", "documento docente", "—"),
    "D06_PROPUESTA_PREVIA": ("AquaTwin: propuesta al profesor (presentación previa)", "Equipo", "2026", "documento del equipo", "7 diapositivas"),
}


def main():
    rows = []
    for meta in sorted(WEB.glob("*.meta.json")):
        m = json.loads(meta.read_text())
        sid = m["source_id"]
        t, a, fdoc, tipo, sec = DESC.get(sid, (sid, "", "", "", ""))
        ok = "error" not in m and m.get("http_status") == 200 and m.get("chars_texto", 0) > 0
        local = next((p.name for p in WEB.glob(f"{sid}.*") if p.suffix in (".pdf", ".html")), "")
        rows.append({"fuente_id": sid, "titulo": t, "autor_institucion": a, "fecha_documento": fdoc, "url": m.get("final_url") or m["url"],
                     "seccion_pagina": sec, "fecha_consulta": m["fecha_consulta_utc"][:10], "tipo_documento": tipo,
                     "licencia": "Uso informativo; derechos del titular. Copia local solo para trazabilidad, no se redistribuye." if ok else "",
                     "acceso": "público", "sha256": m.get("sha256", ""), "fichero_local": f"data/raw/web/{local}" if ok else "",
                     "estado_verificacion": "VERIFICADA_DESCARGADA" if ok else f"NO_ACCESIBLE ({m.get('error', m.get('http_status'))})"[:120]})
    for sid, (t, a, fdoc, tipo, sec) in LOCAL.items():
        rows.append({"fuente_id": sid, "titulo": t, "autor_institucion": a, "fecha_documento": fdoc, "url": "", "seccion_pagina": sec,
                     "fecha_consulta": "2026-11-26", "tipo_documento": tipo, "licencia": "Uso académico interno", "acceso": "campus / equipo",
                     "sha256": "", "fichero_local": "_paquete_original/ (fuera del repositorio)", "estado_verificacion": "DOCUMENTO_LOCAL_LEIDO"})
    rows.append({"fuente_id": "HIP_EQUIPO", "titulo": "Hipótesis del equipo (clase C), justificada en la nota de cada parámetro", "autor_institucion": "Alejandro Varela García, Nicolás Bentosinos Bouchot",
                 "fecha_documento": "2026-11-26", "url": "", "seccion_pagina": "model/parametros.yaml", "fecha_consulta": "", "tipo_documento": "hipótesis",
                 "licencia": "", "acceso": "repositorio", "sha256": "", "fichero_local": "model/parametros.yaml", "estado_verificacion": "HIPOTESIS_NO_ES_FUENTE"})
    rows.append({"fuente_id": "CALCULO_EPANET", "titulo": "Cálculo reproducible con EPANET 2.2 en este repositorio", "autor_institucion": "Equipo", "fecha_documento": "2026-11-26",
                 "url": "", "seccion_pagina": "results/", "fecha_consulta": "", "tipo_documento": "cálculo", "licencia": "", "acceso": "repositorio", "sha256": "",
                 "fichero_local": "results/manifest.json", "estado_verificacion": "DERIVADO_REPRODUCIBLE"})
    f = ROOT / "research" / "FUENTES.csv"
    with f.open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    # BibTeX (solo campos conocidos)
    bib = []
    for r in rows:
        if r["estado_verificacion"] not in ("VERIFICADA_DESCARGADA", "DOCUMENTO_LOCAL_LEIDO"):
            continue
        year = r["fecha_documento"][:4] if r["fecha_documento"][:4].isdigit() else "s.f."
        bib.append(f"@misc{{{r['fuente_id']},\n  title = {{{r['titulo']}}},\n  author = {{{{{r['autor_institucion']}}}}},\n  year = {{{year}}},\n"
                   + (f"  howpublished = {{\\url{{{r['url']}}}}},\n" if r["url"] else "") + f"  note = {{{r['tipo_documento']}. Consultado el {r['fecha_consulta']}. {r['seccion_pagina']}}}\n}}\n")
    (ROOT / "research" / "FUENTES.bib").write_text("\n".join(bib))
    # matriz de equipos: una fila por parámetro que alimenta el modelo
    raw = yaml.safe_load((ROOT / "model" / "parametros.yaml").read_text())
    orig = {"D-TBA-04": ("120", "m3/h"), "D-TBB-03": ("90", "m3/h"), "D-TBB-04": ("120", "m3/h"), "D-TUB-01": ("0,005", "pies x 1e-3"),
            "D-P1-03": ("~370", "m3/h"), "D-P2-03": ("~1120", "US gpm"), "D-C1-03": ("~1920", "US gpm"), "D-C3-03": ("~400", "m3/h"),
            "D-TBA-02": ("25", "l/s"), "D-TBB-02": ("19", "l/s"), "D-TBC-03": ("50", "l/s"), "D-BAL-03": ("150", "persons/h")}
    src = {r["fuente_id"]: r for r in rows}
    mrows = []
    for path, pr in iter_params(raw):
        did = pr["data_id"]
        vo, uo = orig.get(did, (json.dumps(pr["valor"], ensure_ascii=False), pr["unidad"]))
        s = src.get(pr["fuente_id"], {})
        mrows.append({"data_id": did, "equipo": path.split(".")[0] + ("." + path.split(".")[1] if path.count(".") >= 2 else ""),
                      "parametro": path, "valor_original": vo, "unidad_original": uo, "valor_SI": json.dumps(pr["valor"], ensure_ascii=False),
                      "unidad_SI": pr["unidad"], "clase_A_B_C": pr["clase"], "fuente_id": pr["fuente_id"], "seccion_pagina": s.get("seccion_pagina", ""),
                      "fecha_consulta": s.get("fecha_consulta", ""), "licencia": s.get("licencia", ""),
                      "incertidumbre": {"A": "según fuente", "B": "derivación documentada en nota", "C": "hipótesis: ver sensibilidad"}[pr["clase"]],
                      "metodo_derivacion": pr.get("nota", ""), "estado_verificacion": s.get("estado_verificacion", "")})
    mrows.append({"data_id": "D-EQU-01", "equipo": "valvulas_equilibrado", "parametro": "tcv_K (VE-A, VE-B, VE-C)", "valor_original": "ver model/equilibrado.yaml",
                  "unidad_original": "-", "valor_SI": "ver model/equilibrado.yaml", "unidad_SI": "-", "clase_A_B_C": "B", "fuente_id": "CALCULO_EPANET",
                  "seccion_pagina": "model/equilibrado.yaml", "fecha_consulta": "", "licencia": "", "incertidumbre": "error < 0,05 L/s",
                  "metodo_derivacion": "Puesta en marcha simulada (aquatwin.balancing)", "estado_verificacion": "DERIVADO_REPRODUCIBLE"})
    with (ROOT / "research" / "MATRIZ_EQUIPOS.csv").open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(mrows[0]))
        w.writeheader()
        w.writerows(mrows)
    print(len(rows), "fuentes;", len(mrows), "parámetros en la matriz de equipos")


if __name__ == "__main__":
    main()
