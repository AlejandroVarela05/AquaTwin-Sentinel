"""Lago de datos y histórico del gemelo.

Principio: TODO mensaje se guarda en bruto en el lago ANTES de procesarse (inmutable, JSON Lines por día),
incluidos los rechazados. Después, el procesamiento escribe la versión con calidad evaluada en el histórico
(SQLite, consultable por tag y ventana temporal). La auditoría de comandos (lazo de retorno) va aparte.

data/lake/raw/AAAA-MM-DD.jsonl       {"t_recv", "topic", "payload", "estado": "aceptado|rechazado", "motivo"}
data/lake/historico.sqlite           lecturas(tag, t, v, q_origen, q, motivo, t_recv, seq, retrasado)
data/lake/auditoria.jsonl            comandos enviados y respuestas del activo
"""
from __future__ import annotations

import json
import sqlite3
import threading
from datetime import datetime, timezone
from pathlib import Path

from .config import LAGO


class Lago:
    def __init__(self, raiz: Path = LAGO):
        self.raiz = Path(raiz)
        (self.raiz / "raw").mkdir(parents=True, exist_ok=True)
        self.lock = threading.Lock()
        self.db = sqlite3.connect(self.raiz / "historico.sqlite", check_same_thread=False)
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("""CREATE TABLE IF NOT EXISTS lecturas (tag TEXT, t TEXT, v REAL, q_origen TEXT, q TEXT,
                           motivo TEXT, t_recv TEXT, seq INTEGER, retrasado INTEGER)""")
        self.db.execute("CREATE INDEX IF NOT EXISTS ix_tag_t ON lecturas(tag, t)")
        self.db.commit()
        self._pend = 0

    def bruto(self, topic: str, payload: bytes, estado: str = "aceptado", motivo: str | None = None) -> None:
        now = datetime.now(timezone.utc)
        rec = {"t_recv": now.isoformat(timespec="milliseconds").replace("+00:00", "Z"), "topic": topic,
               "payload": payload.decode("utf-8", errors="replace"), "estado": estado}
        if motivo:
            rec["motivo"] = motivo
        with self.lock, open(self.raiz / "raw" / f"{now:%Y-%m-%d}.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")

    def historico(self, tag, t, v, q_origen, q, motivo, t_recv, seq, retrasado) -> None:
        with self.lock:
            self.db.execute("INSERT INTO lecturas VALUES (?,?,?,?,?,?,?,?,?)",
                            (tag, t, None if v is None else float(v), q_origen, q, motivo, t_recv, seq, int(retrasado)))
            self._pend += 1
            if self._pend >= 50:
                self.db.commit()
                self._pend = 0

    def consultar(self, tag: str, desde: str | None = None, hasta: str | None = None, limite: int = 5000) -> list[dict]:
        with self.lock:
            self.db.commit()
            sql = "SELECT t, v, q_origen, q, motivo, retrasado FROM lecturas WHERE tag=?"
            args: list = [tag]
            if desde:
                sql += " AND t>=?"
                args.append(desde)
            if hasta:
                sql += " AND t<=?"
                args.append(hasta)
            sql += " ORDER BY t DESC LIMIT ?"
            args.append(limite)
            rows = self.db.execute(sql, args).fetchall()
        return [{"t": r[0], "v": r[1], "q_origen": r[2], "q": r[3], "motivo": r[4], "retrasado": bool(r[5])} for r in reversed(rows)]

    def auditoria(self, rec: dict) -> None:
        with self.lock, open(self.raiz / "auditoria.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")

    def leer_auditoria(self, n: int = 50) -> list[dict]:
        f = self.raiz / "auditoria.jsonl"
        if not f.exists():
            return []
        return [json.loads(l) for l in f.read_text(encoding="utf-8").splitlines()[-n:]]

    def estadisticas(self) -> dict:
        with self.lock:
            self.db.commit()
            n = self.db.execute("SELECT COUNT(*) FROM lecturas").fetchone()[0]
        raw = sorted((self.raiz / "raw").glob("*.jsonl"))
        return {"lecturas_historico": n, "ficheros_lago": [p.name for p in raw],
                "bytes_lago": sum(p.stat().st_size for p in raw)}
