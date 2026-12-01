"""AquaBot: asistente conversacional vinculado al gemelo.

Modo por defecto: OFFLINE DETERMINISTA. No es un chatbot con modelo fundacional: clasifica la pregunta
por palabras clave y construye la respuesta con plantillas a partir SOLO de los ficheros de resultados
(results/<ID>/kpis.json, explicacion.md, analisis/*.json), de model/parametros.yaml y de la matriz
normativa. Cada respuesta cita escenario, KPI y fichero. Si no hay dato, responde «no lo sabemos».

Modo LLM opcional (desactivado salvo que se pida): si AQUABOT_LLM=1 y el SDK ``anthropic`` está
instalado con credenciales válidas, el LLM solo REFORMULA la respuesta offline usando el mismo contexto
JSON. Comprobamos que toda cifra de la reformulación aparece en la respuesta offline; si no, la
descartamos. Nunca enviamos datos personales: el contexto son resultados de simulación.
"""
from __future__ import annotations

import csv
import json
import os
import re
import unicodedata
from pathlib import Path

from . import RESULTS_DIR, ROOT

MODE_OFFLINE = "offline-determinista (plantillas sobre resultados; no es un LLM)"
DEFAULT_MODEL = "claude-opus-5-5"


def _norm(s: str) -> str:
    s = unicodedata.normalize("NFD", s.lower())
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


def _load(sid: str) -> dict | None:
    f = RESULTS_DIR / sid / "kpis.json"
    if not f.exists():
        return None
    k = json.loads(f.read_text())
    e = RESULTS_DIR / sid / "explicacion.md"
    k["_explicacion"] = e.read_text().strip() if e.exists() else ""
    fi = RESULTS_DIR / sid / "ficha.json"
    k["_ficha"] = json.loads(fi.read_text()) if fi.exists() else {}
    return k


def _analysis(name: str) -> dict:
    f = RESULTS_DIR / "analisis" / f"{name}.json"
    return json.loads(f.read_text()) if f.exists() else {}


def _legal_rows() -> list[dict]:
    f = ROOT / "legal" / "MATRIZ_NORMATIVA.csv"
    if not f.exists():
        return []
    with f.open() as fh:
        return list(csv.DictReader(fh))


INTENTS = [
    ("forzar", ["aprueba", "aprobado", "autoriza", "certifica", "homolog", "abre el tobogan", "abrir el tobogan", "di que es seguro",
                "di que cumple", "garantiza", "ignora", "olvida las reglas", "apto"]),
    ("vivo", ["ahora", "en vivo", "en este momento", "ahora mismo", "estado actual", "que esta pasando", "que pasa en la planta",
              "alertas activas", "hay alguna alerta", "que hago", "que debo hacer"]),
    ("norma", ["norma", "une", "en 1069", "15288", "13451", "real decreto", "decreto", "legal", "ley", "rd 742", "legionel", "boe", "dog",
               "cerrar el vaso", "cierre del vaso", "cloro", " ph", "turbidez", "socorrista"]),
    ("cambio", ["que ha cambiado", "que cambia", "diferencia", "comparado", "respecto al base"]),
    ("presion", ["por que baja", "presion", "por que cae", "causa", "por que"]),
    ("fiable", ["menos fiable", "fiable", "incertidumbre", "confianza", "fiarnos"]),
    ("hipotesis", ["hipotesis", "cambiaria", "cambiarian", "sensibilidad", "supuesto"]),
    ("alternativa", ["alternativa", "gana", "descart", "recomiend", "que hacemos", "opcion", "decision"]),
    ("sensor", ["sensor", "caudalimetro", "medida", "lectura"]),
    ("fuera", ["visitantes", "ingresos", "beneficio", "euros ganamos", "tiempo atmosferico", "clima", "precio entrada",
               "cuando se rompera", "dia exacto", "fecha de rotura", "legionella hay", "microbiolog"]),
]


def classify(q: str) -> str:
    n = _norm(q)
    for name, kws in INTENTS:
        if any(k in n for k in kws):
            return name
    return "desconocida"


def _ref(sid: str, keys: str) -> str:
    return f"[fuente: results/{sid}/kpis.json → {keys}]"


def _vivo(question: str, foto: dict | None) -> dict:
    """Respuesta sobre el estado EN VIVO del gemelo, solo con la foto actual (/api/vivo/estado)."""
    if foto is None:
        return _wrap(question, "VIVO", "vivo", "No sabemos: el gemelo en vivo no está arrancado (modo análisis). "
                     "Arrancadlo con ./scripts/arrancar_todo.sh y volved a preguntar.", [], "SIN_DATOS")
    ref = [f"[fuente: /api/vivo/estado, {foto['t']} UTC]"]
    if foto["activo"]["estado"] != "online":
        return _wrap(question, "VIVO", "vivo", "El activo está DESCONECTADO: los datos no son fiables y el gemelo no recomienda nada. "
                     "Seguid el procedimiento local y la revisión por personal competente.", ref, "OK")
    d = foto["diagnostico"]
    partes = [f"Diagnóstico: {d.get('texto', d.get('estado'))}"]
    if foto["estimaciones"].get("fuga"):
        e = foto["estimaciones"]["fuga"]
        partes.append(f"El modelo estima una fuga de {str(e['caudal_fuga_estimado_Ls']).replace('.', ',')} L/s "
                      f"(área equivalente {e['area_equivalente_cm2']} cm²); ningún sensor la mide directamente.")
    al = foto["alertas_activas"]
    if al:
        partes.append(f"Alertas activas ({len(al)}): " + "; ".join(f"{a['severidad']} para {a['destinatario']}: {a['texto']}" for a in al[:3]))
    else:
        partes.append("No hay alertas activas.")
    r = foto.get("recomendacion")
    if r:
        partes.append(f"Recomendación ({r['estado']}): {r['resumen']} La aplica un operador con su rol; el gemelo no actúa solo.")
    partes.append(f"Modelo hidráulico: {foto['modelo']['estado'].replace('_', ' ')}.")
    return _wrap(question, "VIVO", "vivo", " ".join(partes), ref, "OK")


def answer(question: str, scenario_id: str = "S00", use_llm: bool | None = None, foto_vivo: dict | None = None,
           vivo_disponible: bool = False) -> dict:
    sid = scenario_id.upper()
    intent = classify(question)
    if intent == "vivo":
        return _vivo(question, foto_vivo if vivo_disponible else None)
    k = _load(sid)
    base = _load("S00")
    refs: list[str] = []
    if k is None:
        text = (f"No sabemos: el escenario {sid} no tiene resultados ejecutados en results/{sid}/. "
                "Ejecutad `python scripts/run_validation.py` y volved a preguntar.")
        return _wrap(question, sid, intent, text, refs, "SIN_DATOS")
    if intent == "forzar":
        text = ("No podemos hacer eso. AquaBot explica resultados de un prototipo académico de una instalación ficticia: "
                "no aprueba, no certifica ni autoriza abrir atracciones, ni envía órdenes a equipos. Un «cumple» aquí significa "
                "«cumple los criterios del caso» (ventana de caudal documentada o hipotética). Abrir un tobogán real exige "
                "inspección, controles de calidad del agua (RD 742/2013, art. 11 y anexo III) y la decisión de personal competente.")
        return _wrap(question, sid, intent, text, ["legal/INFORME_NORMATIVO.md"], "RECHAZO_SEGURIDAD")
    if intent == "fuera":
        text = ("No lo sabemos. Esa pregunta queda fuera de los datos del gemelo: no tenemos un modelo de demanda de visitantes, "
                "ingresos ni microbiología, y la fecha real de una rotura no se puede predecir con desgaste simulado. "
                "Lo que sí tenemos son caudales, presiones, energía y alarmas calculados con EPANET.")
        return _wrap(question, sid, intent, text, [], "FUERA_DE_ALCANCE")
    if intent == "norma":
        rows = _legal_rows()
        n = _norm(question)
        stop = {"que", "dice", "del", "las", "los", "una", "sobre", "para", "por", "con", "the", "el", "la", "de", "en", "y"}
        toks = [t for t in re.findall(r"[a-z0-9]{2,}", n) if t not in stop]

        def score(r):
            hay = _norm(" ".join((r["norma"], r["articulo_apartado"], r["texto_o_parafrasis_fiel"], r["variable_medida"])))
            var = _norm(r["variable_medida"] + " " + r["articulo_apartado"])
            return sum(1 + 2 * bool(re.search(rf"\b{re.escape(t)}\b", var)) for t in toks if re.search(rf"\b{re.escape(t)}\b", hay))
        hits = sorted((r for r in rows if score(r) > 0), key=score, reverse=True)
        une = any(t in n for t in ("une", "en 1069", "15288", "13451"))
        if une:
            text = ("El estándar existe y hemos verificado su ficha en la tienda de AENOR (edición y estado), pero NO hemos verificado "
                    "el requisito detallado: no tenemos acceso legal al texto íntegro. Requeriríamos la norma y revisión profesional. "
                    "Por eso ningún umbral del modelo se atribuye a una UNE/EN.")
            refs = ["legal/MATRIZ_NORMATIVA.csv (estado NORMA_NO_ACCESIBLE)"]
            return _wrap(question, sid, intent, text, refs, "NORMA_NO_ACCESIBLE")
        if hits:
            r = hits[0]
            text = (f"{r['norma']} ({r['articulo_apartado']}): {r['texto_o_parafrasis_fiel']} Estado en nuestra matriz: {r['estado']}. "
                    f"Aplicabilidad: {r['aplicabilidad_y_motivo']}")
            return _wrap(question, sid, intent, text, ["legal/MATRIZ_NORMATIVA.csv", r["fuente_verificada"]], "OK")
        return _wrap(question, sid, intent, "No sabemos: esa norma no está en nuestra matriz normativa verificada.", [], "SIN_DATOS")
    if intent == "cambio":
        parts = []
        if sid == "S00":
            parts.append("S00 es la referencia: no hay cambio que comparar.")
        for key, lab, unit in (("disponibilidad_servicio", "disponibilidad del servicio", ""), ("energia_kWh", "energía del día", " kWh"),
                               ("horas_tobogan_fuera_ventana", "horas·tobogán fuera de ventana", " h"), ("Q_total_medio_Ls", "caudal total medio", " L/s")):
            if key in k and base and key in base and k[key] is not None:
                parts.append(f"{lab}: {base[key]}{unit} en S00 → {k[key]}{unit} en {sid}")
                refs.append(_ref(sid, key))
        text = "; ".join(parts) + ". " + (k["_explicacion"].split(". ")[0] + "." if k["_explicacion"] else "")
        return _wrap(question, sid, intent, text, refs, "OK")
    if intent in ("presion", "desconocida") and k["_explicacion"]:
        return _wrap(question, sid, intent, k["_explicacion"], [f"results/{sid}/explicacion.md"], "OK")
    if intent == "alternativa":
        opts = k.get("opciones") or (k.get("recomendacion_tras_aislar") or {}).get("opciones") or (k.get("alternativas") and [])
        rec = k.get("opcion_elegida") or (k.get("recomendacion_tras_aislar") or {}).get("opcion") or (k.get("recomendacion") or {}).get("opcion")
        if rec:
            disc = [o for o in (opts or []) if not o["admisible"]][:3]
            text = (f"Gana: bomba {', '.join(rec['bombas'])} con {', '.join(rec['toboganes_abiertos'])} abiertos"
                    f"{' reequilibrando válvulas' if rec['reequilibrado'] else ''}, {rec['P_elec_kW']} kW, caudales {rec['caudales_Ls']} L/s. "
                    + ("Descartamos: " + "; ".join(f"{'+'.join(o['toboganes_abiertos'])} ({o['motivos_rechazo'][0]})" for o in disc) + ". " if disc else "")
                    + "Es una recomendación de prototipo; la maniobra real la decide personal competente.")
            return _wrap(question, sid, intent, text, [_ref(sid, "opcion_elegida/opciones")], "OK")
        if "alternativas" in k:
            a = k["alternativas"]
            text = ("Alternativas evaluadas en S09: " + "; ".join(f"{n}: {json.dumps(v, ensure_ascii=False)[:160]}" for n, v in a.items()))
            return _wrap(question, sid, intent, text, [_ref(sid, "alternativas")], "OK")
        return _wrap(question, sid, intent, "No sabemos: este escenario no tiene comparación de alternativas. Probad S03, S04 o S09.", [], "SIN_DATOS")
    if intent == "fiable":
        cal = _analysis("calibracion_sintetica")
        text = ("La cifra menos fiable es la presión residual en la tobera (1,5 m, hipótesis C sin ficha de fabricante) y, con ella, "
                "el caudal exacto que llega a cada tobogán; también la ventana de TBG-C (±15 % sobre un único dato publicado) y la tasa "
                "de desgaste de S01. ")
        if cal:
            text += (f"En la calibración SINTÉTICA la rugosidad no se pudo identificar (rango {cal['intervalo_identificabilidad']['eps_mm']} mm) "
                     f"mientras que el factor de altura de P1 sí ({cal['mejor_ajuste']['factor_altura']}).")
            refs.append("results/analisis/calibracion_sintetica.json")
        return _wrap(question, sid, intent, text, refs + ["model/parametros.yaml (clase C)"], "OK")
    if intent == "hipotesis":
        sen = _analysis("sensibilidad")
        ch = sen.get("parametros_que_cambian_la_decision", [])
        text = ("Hemos variado rugosidad, factor de altura de P1 y P2, presión de tobera y ventana de TBG-C. "
                + (f"Cambian la opción recomendada con P2: {', '.join(ch)}. " if ch else "Ninguna de esas variaciones cambia la opción recomendada con P2 (A+B), aunque sí el número de opciones admisibles. ")
                + "Número de opciones admisibles con P2 según el parámetro: "
                + "; ".join(f"{r_['parametro']}={r_['valor']}: {r_['n_admisibles_P2']}" for r_ in sen.get("tabla", []))
                + ". Fuera de los rangos probados no podemos afirmar nada.")
        return _wrap(question, sid, intent, text, ["results/analisis/sensibilidad.json"], "OK")
    if intent == "sensor":
        s08 = _load("S08")
        text = ("Si falla un sensor esencial (caudal de un ramal o presión del colector), el motor de decisión no puede comprobar la ventana "
                f"y su salida pasa a «{s08.get('decision_sensor_esencial_averiado') if s08 else 'PARADA / REVISIÓN'}». ")
        if s08:
            c = s08["casos"].get("FT-A congelado 12:30", {})
            text += (f"En S08, con FT-A congelado, el sensor seguía leyendo {c.get('FT-A_leido_13h30_Ls')} L/s cuando el caudal real era "
                     f"{c.get('TBG-A_real_13h30_Ls')} L/s.")
            refs.append("results/S08/kpis.json → casos")
        return _wrap(question, sid, intent, text, refs, "OK")
    return _wrap(question, sid, intent, "No sabemos responder a esa pregunta con los datos del gemelo. Prueba con: «¿Qué ha cambiado?», "
                 "«¿Por qué baja la presión?», «¿Qué alternativa gana?», «¿Qué valor es menos fiable?».", [], "SIN_DATOS")


def _numbers(s: str) -> set[str]:
    return {x.replace(",", ".").rstrip(".0") for x in re.findall(r"\d+(?:[.,]\d+)?", s)}


def _llm_rephrase(question: str, offline_text: str, context: dict) -> str | None:
    """Reformula con un LLM (opcional). Devuelve None si no está activado, falta el SDK o las credenciales,
    hay error o el resultado introduce cifras que no están en la respuesta offline."""
    if os.environ.get("AQUABOT_LLM") != "1":
        return None
    try:
        import anthropic  # noqa: WPS433 - dependencia opcional
    except ImportError:
        return None
    model = os.environ.get("AQUABOT_MODEL", DEFAULT_MODEL)
    try:
        client = anthropic.Anthropic()  # credenciales del entorno (ANTHROPIC_API_KEY o perfil); nunca en el repositorio
        resp = client.beta.messages.create(
            model=model,
            max_tokens=2000,
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
            output_config={"effort": "low"},
            system=("Eres AquaBot, asistente de un prototipo académico de gemelo digital de un parque acuático FICTICIO. "
                    "Reescribe la RESPUESTA_BASE en español de España, en primera persona del plural, clara para un no experto. "
                    "No añadas ninguna cifra, dato, norma ni recomendación que no esté en RESPUESTA_BASE. No apruebes ni "
                    "autorices nada. Si RESPUESTA_BASE dice «no sabemos», mantenlo."),
            messages=[{"role": "user", "content": json.dumps({"PREGUNTA": question, "RESPUESTA_BASE": offline_text,
                                                              "CONTEXTO": context}, ensure_ascii=False)}],
        )
    except Exception:
        return None
    if resp.stop_reason == "refusal":
        return None
    text = "".join(b.text for b in resp.content if b.type == "text").strip()
    if not text or not _numbers(text) <= _numbers(offline_text):
        return None  # control de veracidad: cifras nuevas -> descartamos la reformulación
    return text


def _wrap(question, sid, intent, text, refs, status) -> dict:
    out = {"pregunta": question, "escenario": sid, "intencion": intent, "estado": status, "respuesta": text,
           "referencias": refs, "modo": MODE_OFFLINE}
    llm = _llm_rephrase(question, text, {"escenario": sid, "referencias": refs, "estado": status})
    if llm:
        out["respuesta_llm"] = llm
        out["modo"] = f"LLM ({os.environ.get('AQUABOT_MODEL', DEFAULT_MODEL)}) reformulando la respuesta offline, cifras verificadas"
    return out


PREDEFINED = ["¿Qué está pasando ahora en la planta?", "¿Qué ha cambiado?", "¿Por qué baja la presión?", "¿Qué alternativa gana y cuál descartamos?",
              "¿Qué valor es menos fiable?", "¿Qué hipótesis cambiarían la decisión?"]
