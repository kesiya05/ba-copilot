"""Saved meetings, in one SQLite file."""
import json
import sqlite3
from pathlib import Path

from .models import Spec


class Store:
    def __init__(self, path: str):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.path = path
        self._run("CREATE TABLE IF NOT EXISTS meetings "
                  "(id INTEGER PRIMARY KEY, title TEXT, transcript TEXT, spec TEXT)")

    def _run(self, sql: str, args: tuple = ()):
        con = sqlite3.connect(self.path)
        try:
            with con:
                cur = con.execute(sql, args)
                return cur.lastrowid, cur.fetchall()
        finally:
            con.close()

    def save(self, title: str, transcript: str, spec: Spec) -> int:
        return self._run("INSERT INTO meetings (title, transcript, spec) VALUES (?,?,?)",
                         (title, transcript, spec.model_dump_json()))[0]

    def list(self) -> list[dict]:
        rows = self._run("SELECT id, title FROM meetings ORDER BY id DESC")[1]
        return [{"id": i, "title": t} for i, t in rows]

    def get(self, meeting_id: int) -> dict | None:
        rows = self._run("SELECT id, title, transcript, spec FROM meetings WHERE id=?",
                         (meeting_id,))[1]
        if not rows:
            return None
        i, title, transcript, spec = rows[0]
        return {"id": i, "title": title, "transcript": transcript,
                "spec": json.loads(spec)}
