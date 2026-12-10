"""Histórico local de clips (texto e imagem) em SQLite.

Limites: até 200 itens e 64 MiB de conteúdo no total; itens idênticos
voltam ao topo em vez de duplicar. O banco não é criptografado.
"""

import hashlib
import sqlite3
from datetime import datetime

MAX_ITEMS = 200
MAX_TOTAL_BYTES = 64 * 1024 * 1024
KINDS = ("texto", "imagem")


class History:
    def __init__(self, path):
        self.db = sqlite3.connect(path)
        self.db.execute("PRAGMA secure_delete=ON")
        self.db.execute(
            """CREATE TABLE IF NOT EXISTS clips
            (id INTEGER PRIMARY KEY AUTOINCREMENT, digest TEXT UNIQUE, kind TEXT,
             body TEXT, image BLOB, stamp TEXT, state TEXT)"""
        )
        with self.db:
            self.db.execute(
                "UPDATE clips SET state='OCR interrompido' WHERE state='Lendo imagem'"
            )

    def add(self, kind, body, image=None):
        """Insere um clip; re-inserir um idêntico o traz de volta ao topo.

        Retorna (digest, novo): novo é False quando o clip já existia.
        """
        if kind not in KINDS:
            raise ValueError(f"kind inválido: {kind!r} (esperado 'texto' ou 'imagem')")
        if kind == "texto" and not body.strip():
            raise ValueError("texto vazio não entra no histórico")
        digest = hashlib.sha256(
            kind.encode() + (image if image else body.encode())
        ).hexdigest()
        with self.db:
            old = self.db.execute(
                "SELECT body,state FROM clips WHERE digest=?", (digest,)
            ).fetchone()
            state = "Texto" if kind == "texto" else "Lendo imagem"
            if old:
                body, state = old
                self.db.execute("DELETE FROM clips WHERE digest=?", (digest,))
            self.db.execute(
                "INSERT INTO clips(digest,kind,body,image,stamp,state) VALUES(?,?,?,?,?,?)",
                (
                    digest,
                    kind,
                    body,
                    image,
                    datetime.now().isoformat(timespec="seconds"),
                    state,
                ),
            )
            self.db.execute(
                "DELETE FROM clips WHERE id NOT IN "
                f"(SELECT id FROM clips ORDER BY id DESC LIMIT {MAX_ITEMS})"
            )
            self.db.execute(
                """DELETE FROM clips WHERE id IN
                (SELECT id FROM (SELECT id,SUM(COALESCE(length(image),length(CAST(body AS BLOB)))) OVER
                (ORDER BY id DESC) AS total FROM clips) WHERE total>?)""",
                (MAX_TOTAL_BYTES,),
            )
        return digest, not old

    def results(self, query):
        rows = self.db.execute(
            "SELECT id,kind,body,stamp,state FROM clips ORDER BY id DESC"
        )
        needle = query.casefold()
        return [
            row
            for row in rows
            if needle in (row[2] + " " + row[1] + " " + row[4]).casefold()
        ]

    def state(self, digest):
        """Estado atual de um clip ('Texto', 'OCR concluído', ...) ou None."""
        row = self.db.execute(
            "SELECT state FROM clips WHERE digest=?", (digest,)
        ).fetchone()
        return row[0] if row else None

    def finish(self, digest, body, state):
        with self.db:
            self.db.execute(
                "UPDATE clips SET body=?,state=? WHERE digest=?", (body, state, digest)
            )

    def remove(self, item=None):
        with self.db:
            if item is None:
                self.db.execute("DELETE FROM clips")
            else:
                self.db.execute("DELETE FROM clips WHERE id=?", (item,))
