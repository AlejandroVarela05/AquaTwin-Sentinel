"""Descarga trazable de fuentes públicas para la investigación de AquaTwin Sentinel.

Guardamos cada documento consultado en ``data/raw/web/<source_id>.<ext>`` junto con un
``.meta.json`` (URL, fecha real de consulta, código HTTP, SHA-256) y un ``.txt`` con el texto
extraído. Así cualquier cifra citada en ``research/`` puede rastrearse hasta el fichero exacto
que leímos y comprobar después si la web ha cambiado.

Uso:  python scripts/fetch_source.py SOURCE_ID URL
"""
from __future__ import annotations

import datetime as dt
import hashlib
import html
import io
import json
import re
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "raw" / "web"
UA = "Mozilla/5.0 (Macintosh; academic research client) AppleWebKit/537.36"


def html_to_text(raw: str) -> str:
    raw = re.sub(r"(?is)<(script|style|noscript).*?</\1>", " ", raw)
    raw = re.sub(r"(?i)<br\s*/?>|</p>|</div>|</li>|</h\d>|</tr>", "\n", raw)
    raw = re.sub(r"(?s)<[^>]+>", " ", raw)
    raw = html.unescape(raw)
    raw = re.sub(r"[ \t\r\f\v]+", " ", raw)
    return re.sub(r"\n\s*\n+", "\n", raw).strip()


def pdf_to_text(data: bytes) -> str:
    from pypdf import PdfReader

    reader = PdfReader(io.BytesIO(data))
    parts = []
    for i, page in enumerate(reader.pages, 1):
        parts.append(f"\n===== PAGINA {i} =====\n{page.extract_text() or ''}")
    return "".join(parts)


def fetch(source_id: str, url: str) -> dict:
    OUT.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "es-ES,es;q=0.9"})
    meta = {"source_id": source_id, "url": url,
            "fecha_consulta_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")}
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            data = resp.read()
            meta["http_status"] = resp.status
            meta["content_type"] = resp.headers.get("Content-Type", "")
            meta["final_url"] = resp.geturl()
    except Exception as exc:  # registramos el fallo: no fingimos haber leído la fuente
        meta["error"] = repr(exc)
        (OUT / f"{source_id}.meta.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False))
        print(json.dumps(meta, ensure_ascii=False))
        return meta
    is_pdf = data[:4] == b"%PDF" or "pdf" in meta["content_type"]
    ext = "pdf" if is_pdf else "html"
    (OUT / f"{source_id}.{ext}").write_bytes(data)
    meta["sha256"] = hashlib.sha256(data).hexdigest()
    meta["bytes"] = len(data)
    if is_pdf:
        text = pdf_to_text(data)
    else:
        charset = "utf-8"
        m = re.search(r"charset=([\w-]+)", meta["content_type"])
        if m:
            charset = m.group(1)
        text = html_to_text(data.decode(charset, errors="replace"))
    (OUT / f"{source_id}.txt").write_text(text)
    meta["chars_texto"] = len(text)
    (OUT / f"{source_id}.meta.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False))
    print(json.dumps(meta, ensure_ascii=False))
    return meta


if __name__ == "__main__":
    fetch(sys.argv[1], sys.argv[2])
