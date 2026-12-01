"""Genera la MAQUETA DIGITAL de la zona modelada a partir de la misma topología que EPANET.

    .venv/bin/python maqueta/generar_maqueta.py

Salidas (mismos identificadores que el .inp, la escena 3D y el catálogo de tags):
  maqueta/estructura.yaml       jerarquía Sitio > Área > Sistema > Equipo > Componente, con tags y as-built
  maqueta/zona_toboganes.glb    modelo 3D en formato estándar glTF 2.0 (binario); cada nodo se llama como
                                el elemento y lleva en «extras» su tipo, su padre en la jerarquía y sus tags
Coordenadas: x, y del modelo EPANET (m) y cota z - 100 m (el vaso está en la cota 100 del modelo).
glTF usa Y hacia arriba: (x, z, -y).
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import numpy as np
import trimesh
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend" / "app"))
from aquatwin.live.config import catalogo  # noqa: E402
from aquatwin.network import ScenarioConfig, build_network  # noqa: E402
from aquatwin.params import load_params  # noqa: E402

AQUI = Path(__file__).resolve().parent
Z0 = 100.0
NO_DISPONIBLE = "N/D (activo ficticio: completar en una instalación real)"


def _pt(n):
    x, y = n["xy"]
    return np.array([x, n["z"] - Z0, -y])


def _tags_por_elemento() -> dict:
    out: dict[str, list] = {}
    for t in catalogo()["tags"]:
        out.setdefault(t["elemento"], []).append(t["id"])
        if t.get("equipo") and t["equipo"] != t["elemento"]:
            out.setdefault(t["equipo"], []).append(t["id"])
        out.setdefault(t["id"], []).append(t["id"])  # el nodo del instrumento lleva su propio tag
    return {k: sorted(set(v)) for k, v in out.items()}


def estructura(net: dict, p) -> dict:
    tags = _tags_por_elemento()

    def asbuilt(fabricante=None, modelo=None):
        return {"fabricante": fabricante or NO_DISPONIBLE, "modelo": modelo or NO_DISPONIBLE, "numero_serie": NO_DISPONIBLE,
                "firmware": NO_DISPONIBLE, "fecha_instalacion": NO_DISPONIBLE, "ultima_calibracion": NO_DISPONIBLE}

    bombas = {pid: {"tipo": "bomba centrífuga", "elemento_modelo": pid, "tags": tags.get(pid, []),
                    "as_built": asbuilt("Lowara (Xylem)", f"{pu['model']} (selección de proyecto, dato A)")}
              for pid, pu in net["pumps"].items()}
    ramales = {}
    for s, b in net["branches"].items():
        x = b["branch"]
        ramales[f"RAMAL-{x}"] = {
            "tipo": "ramal de impulsión", "tags": tags.get(f"RAMAL-{x}", []),
            "componentes": {f"VS-{x}": {"tipo": "válvula de seccionamiento", "elemento_modelo": f"VS-{x}", "tags": tags.get(f"VS-{x}", [])},
                            f"VE-{x}": {"tipo": "válvula de equilibrado (TCV)", "elemento_modelo": f"VE-{x}", "tags": tags.get(f"VE-{x}", [])},
                            f"T-{x}1": {"tipo": "tubería enterrada", "elemento_modelo": f"T-{x}1", "DN_mm": b["D_mm"], "longitud_m": b["trench_m"]},
                            f"T-{x}2": {"tipo": "montante de la torre", "elemento_modelo": f"T-{x}2", "longitud_m": b["riser_m"], "tags": tags.get(f"T-{x}2", [])}}}
        ramales[s] = {"tipo": "tobogán acuático (atracción tipo)", "tags": tags.get(s, []),
                      "as_built": asbuilt(None, p.raw["toboganes"][s]["referencia_tipo"]),
                      "componentes": {f"VA-{x}": {"tipo": "válvula de servicio", "elemento_modelo": f"VA-{x}", "tags": tags.get(f"VA-{x}", [])},
                                      b["nozzle"]: {"tipo": "tobera de salida (emisor)", "elemento_modelo": b["nozzle"], "cota_m": b["z_nozzle"]}}}
    instrumentos = {t["id"]: {"tipo": f"instrumento ({t['descripcion']})", "tags": [t["id"]], "ubicacion_modelo": t["elemento"], "unidad": t["unidad"],
                              "rango": t["rango"], "as_built": asbuilt()}
                    for t in catalogo()["tags"] if t["clase"] == "medidas"}
    return {"version": "1.0", "convenio_ids": "IDs = elementos del modelo EPANET (model/base_aquatwin.inp) y tags del catálogo (config/catalogo_tags.yaml)",
            "SITIO": {"PARQUE-GAL-01": {"tipo": "parque acuático ficticio (Galicia)", "nota": "El resto del parque es entorno contextual no simulado",
                      "AREAS": {"ZONA-TOBOGANES": {"tipo": "zona modelada",
                                "SISTEMAS": {"SALA-BOMBAS": {"tipo": "sala de bombas", "EQUIPOS": {
                                                **bombas,
                                                "PF-01": {"tipo": "prefiltro de cesta", "elemento_modelo": "PF-01"},
                                                "COL-ASP": {"tipo": "aspiración común", "elemento_modelo": "J-ASP", "tags": tags.get("COL-ASP", [])},
                                                "COL-01": {"tipo": "colector de impulsión", "elemento_modelo": "T-COL", "tags": tags.get("COL-01", [])},
                                                "BP-01": {"tipo": "bypass DN20 de reserva", "elemento_modelo": "BP-01"}}},
                                             "DISTRIBUCION-Y-ATRACCIONES": {"tipo": "ramales y toboganes", "EQUIPOS": ramales},
                                             "VASO": {"tipo": "vaso de recepción", "EQUIPOS": {"VASO-01": {"tipo": "vaso (depósito de carga constante)", "elemento_modelo": "R0", "tags": tags.get("VASO-01", [])}}},
                                             "INSTRUMENTACION": {"tipo": "instrumentación de campo", "EQUIPOS": instrumentos}}}}}}}


def _padres(est: dict) -> dict:
    out = {}

    def walk(d, parent):
        for k, v in d.items():
            if isinstance(v, dict):
                if k in ("SITIO", "AREAS", "SISTEMAS", "EQUIPOS", "componentes"):
                    walk(v, parent)
                elif "tipo" in v or k in ("PARQUE-GAL-01",):
                    out[k] = parent
                    walk(v, k)
    walk(est, None)
    return out


def glb(net: dict, est: dict, path: Path) -> dict:
    tags = _tags_por_elemento()
    padres = _padres(est)
    sc = trimesh.Scene()
    n_obj = 0

    def add(mesh, name, tipo, color):
        nonlocal n_obj
        mesh.visual.face_colors = color
        el = name
        if el not in padres:  # tramos y nodos auxiliares: a su ramal, a su tobogán, al vaso o a la sala de bombas
            m_ = re.match(r"^(?:T-([ABC])\d|LK-([ABC]))", el)
            padres[el] = (f"RAMAL-{m_.group(1) or m_.group(2)}" if m_ else f"TBG-{el[-1]}" if el.startswith("TORRE-")
                          else "VASO" if el == "R0" else "SALA-BOMBAS")
        mesh.metadata["extras"] = {"id": el, "tipo": tipo, "padre": padres.get(el), "tags": tags.get(el, [])}
        sc.add_geometry(mesh, node_name=el, geom_name=el, metadata={"id": el, "tipo": tipo, "padre": padres.get(el), "tags": tags.get(el, [])})
        n_obj += 1

    nodes = net["nodes"]
    for lid, l in net["links"].items():
        a, b = _pt(nodes[l["a"]]), _pt(nodes[l["b"]])
        if np.linalg.norm(b - a) < 1e-3:
            b = a + np.array([0.6, 0, 0])
        r = 3.0 * max(l["D"] / 2000.0, 0.03) * (1.0 if l["type"] == "PIPE" else 1.6)  # radio VISUAL ampliado ×3
        m = trimesh.creation.cylinder(radius=r, segment=[a, b], sections=12)
        add(m, lid, {"PIPE": "tubería", "TCV": "válvula de equilibrado", "PRV": "válvula"}.get(l["type"], l["type"].lower()),
            [70, 120, 200, 255] if l["type"] == "PIPE" else [230, 160, 30, 255])
    for pid, pu in net["pumps"].items():
        c = (_pt(nodes[pu["a"]]) + _pt(nodes[pu["b"]])) / 2
        m = trimesh.creation.box(extents=[1.6, 1.0, 1.0])
        m.apply_translation(c + np.array([0, 0.5, 0]))
        add(m, pid, "bomba", [90, 70, 150, 255])
    r0 = _pt(nodes["R0"])
    pool = trimesh.creation.box(extents=[14, 1.2, 8])
    pool.apply_translation(r0 + np.array([0, -0.6, 0]))
    add(pool, "R0", "vaso", [80, 190, 230, 255])
    for s, b in net["branches"].items():
        n = _pt(nodes[b["nozzle"]])
        tower = trimesh.creation.box(extents=[2.5, n[1], 2.5])
        tower.apply_translation([n[0] + 2.0, n[1] / 2, n[2]])
        add(tower, f"TORRE-{b['branch']}", "torre del tobogán", [190, 190, 190, 255])
        tub = trimesh.creation.cylinder(radius=0.55, segment=[n, np.array([r0[0] + {"A": -4, "B": 0, "C": 4}[b["branch"]], 0.6, r0[2]])], sections=16)
        add(tub, s, "tobogán", {"A": [228, 87, 46, 255], "B": [46, 134, 171, 255], "C": [59, 178, 115, 255]}[b["branch"]])
    for t in catalogo()["tags"]:
        if t["clase"] != "medidas" or t["id"].startswith("AT-"):
            continue
        el = t["elemento"]
        if el in nodes:
            pos = _pt(nodes[el])
        elif el in net["links"]:
            l = net["links"][el]
            pos = (_pt(nodes[l["a"]]) + _pt(nodes[l["b"]])) / 2
        elif el in net["pumps"]:
            pu = net["pumps"][el]
            pos = (_pt(nodes[pu["a"]]) + _pt(nodes[pu["b"]])) / 2 + np.array([0, 1.3, 0])
        else:
            continue
        m = trimesh.creation.icosphere(subdivisions=2, radius=0.25)
        m.apply_translation(pos + np.array([0, 0.45, 0]))
        add(m, t["id"], "instrumento", [255, 210, 0, 255])
    sc.export(path)
    return {"objetos": n_obj}


def main():
    p = load_params()
    net = build_network(p, ScenarioConfig())
    est = estructura(net, p)
    (AQUI / "estructura.yaml").write_text("# Generado por maqueta/generar_maqueta.py\n" + yaml.safe_dump(est, allow_unicode=True, sort_keys=False, width=140), encoding="utf-8")
    info = glb(net, est, AQUI / "zona_toboganes.glb")
    print(f"estructura.yaml + zona_toboganes.glb ({info['objetos']} objetos con ID)")


if __name__ == "__main__":
    main()
