"""Transactional project history. SQLite connections stay on the calling thread."""
from contextlib import closing, contextmanager
import json
import sqlite3


@contextmanager
def database(path):
    try:
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("PRAGMA secure_delete=ON")
            yield db
    except sqlite3.Error as exc:
        raise OSError(f"Project database: {exc}") from exc


def searchable(thread):
    return " ".join([thread["title"], *(m["text"] for m in thread["messages"])]).lower()


class ProjectStore:
    def __init__(self, home):
        self.path = home / "projects.sqlite3"
        self.legacy = home / "projects.json"

    def load(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with database(self.path) as db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("CREATE TABLE IF NOT EXISTS workspace (id INTEGER PRIMARY KEY, body TEXT NOT NULL)")
            db.execute("CREATE TABLE IF NOT EXISTS threads (id TEXT PRIMARY KEY, body TEXT NOT NULL)")
            row = db.execute("SELECT body FROM workspace WHERE id=1").fetchone()
            if row:
                data = json.loads(row[0])
                data["threads"] = {k: json.loads(v) for k, v in db.execute("SELECT id,body FROM threads")}
                return data
            data = json.loads(self.legacy.read_text(encoding="utf8")) if self.legacy.exists() else {
                "threads": {}, "projects": {}, "queue": []}
            if not (isinstance(data, dict) and isinstance(data.get("threads"), dict)
                    and isinstance(data.get("projects"), dict) and isinstance(data.get("queue"), list)):
                raise ValueError("Invalid legacy Projects history.")
            try:
                db.execute("CREATE VIRTUAL TABLE replies USING fts5(id UNINDEXED, body, tokenize='trigram')")
            except sqlite3.OperationalError as exc:
                if "no such module" not in str(exc) and "tokenizer" not in str(exc):
                    raise
                db.execute("CREATE TABLE replies (id TEXT PRIMARY KEY, body TEXT)")
            self._write(db, data, data["threads"])
            return data

    def save(self, data, changed):
        with database(self.path) as db:
            if changed is None:
                db.execute("DELETE FROM threads")
                db.execute("DELETE FROM replies")
                changed = data["threads"]
            self._write(db, data, changed)

    @staticmethod
    def _write(db, data, changed):
        meta = {key: data[key] for key in ("projects", "queue")}
        db.execute("REPLACE INTO workspace VALUES (1,?)", (json.dumps(meta, ensure_ascii=False),))
        for key in changed:
            row = db.execute("SELECT rowid FROM threads WHERE id=?", (key,)).fetchone()
            if row:
                db.execute("DELETE FROM replies WHERE rowid=?", row)
                db.execute("DELETE FROM threads WHERE rowid=?", row)
            if key in data["threads"]:
                thread = data["threads"][key]
                cursor = db.execute("INSERT INTO threads VALUES (?,?)", (key, json.dumps(thread, ensure_ascii=False)))
                db.execute("INSERT INTO replies(rowid,id,body) VALUES (?,?,?)",
                           (cursor.lastrowid, key, searchable(thread)))

    def search(self, query):
        query = query.lower()
        with database(self.path) as db:
            schema = db.execute("SELECT sql FROM sqlite_master WHERE name='replies'").fetchone()[0]
            if len(query) >= 3 and "fts5" in schema and "\x00" not in query:
                phrase = '"' + query.replace('"', '""') + '"'
                rows = db.execute("SELECT id FROM replies WHERE replies MATCH ? AND instr(body,?)", (phrase, query))
            else:
                rows = db.execute("SELECT id FROM replies WHERE instr(body,?)", (query,))
            return [row[0] for row in rows]
