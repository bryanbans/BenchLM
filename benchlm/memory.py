"""Consent-based Studio notes. Only opaque IDs travel with queued jobs."""
import secrets
import sqlite3
import time
from contextlib import closing
from pathlib import Path

from benchlm.airlock import AIRLOCK


def memories(home: Path, scope: str, request: dict):
    if AIRLOCK.ephemeral_mode:
        raise ValueError("Memory is unavailable in Private Session.")
    action = request.get("action")
    path = home / "memory.sqlite3"
    if not path.exists() and action in ("list", "clear"):
        return {"items": []}
    with closing(sqlite3.connect(path)) as db, db:
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA secure_delete=ON")
        db.execute("""CREATE TABLE IF NOT EXISTS notes(
            id TEXT PRIMARY KEY, scope TEXT NOT NULL, text TEXT NOT NULL,
            approved INTEGER NOT NULL, expires INTEGER)""")
        db.execute("CREATE INDEX IF NOT EXISTS by_scope ON notes(scope)")
        db.execute("CREATE INDEX IF NOT EXISTS expiry ON notes(expires)")
        now = int(time.time())
        db.execute("DELETE FROM notes WHERE expires <= ?", (now,))
        if action == "clear":
            db.execute("DELETE FROM notes WHERE scope=?", (scope,))
        elif action == "recall":
            ids = request.get("ids")
            if not isinstance(ids, list) or not 1 <= len(ids) <= 4 or not all(isinstance(i, str) for i in ids):
                raise ValueError("Select one to four memories.")
            rows = db.execute("""SELECT id,text FROM notes WHERE scope=? AND approved=1
                AND id IN (?,?,?,?) ORDER BY rowid DESC""", (scope, *ids, *([None]*(4-len(ids))))).fetchall()
            if len(rows) != len(ids):
                raise ValueError("Memory changed or expired. Open Memory to reselect.")
            return {"items": [dict(row) for row in rows]}
        elif action != "list":
            key = request.get("id")
            if action != "create":
                if not isinstance(key, str) or not db.execute(
                        "SELECT 1 FROM notes WHERE scope=? AND id=?", (scope, key)).fetchone():
                    raise ValueError("Memory changed. Reopen Memory.")
            if action in ("create", "edit"):
                text, days = request.get("text"), request.get("days")
                if not isinstance(text, str) or not 1 <= len(text.strip()) <= 400 or type(days) is not int or days not in (0, 1, 7, 30, 90):
                    raise ValueError("Choose retention and enter 1 to 400 characters.")
                if action == "edit":
                    db.execute("DELETE FROM notes WHERE id=?", (key,))
                if db.execute("SELECT count(*) FROM notes WHERE scope=?", (scope,)).fetchone()[0] >= 100:
                    raise ValueError("Delete a note first. Each scope holds up to 100.")
                db.execute("INSERT INTO notes VALUES (?,?,?,0,?)",
                           (secrets.token_hex(16), scope, text.strip(), now + days*86400 if days else None))
            elif action == "approve":
                db.execute("UPDATE notes SET approved=1 WHERE id=?", (key,))
            elif action in ("delete", "reject"):
                db.execute("DELETE FROM notes WHERE id=?", (key,))
            else:
                raise ValueError("Unknown memory action.")
        return {"items": [dict(row) for row in db.execute(
            "SELECT * FROM notes WHERE scope=? ORDER BY approved, rowid DESC", (scope,))]}
