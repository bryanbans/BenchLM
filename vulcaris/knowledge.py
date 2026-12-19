"""Incremental, Space-local folder indexes. No original files are copied or modified."""
import array
import hashlib
import heapq
import operator
import math
import os
import re
import sqlite3
import stat
import threading
import time
from contextlib import contextmanager
from pathlib import Path

from vulcaris.airlock import AIRLOCK
from vulcaris.documents import extract_document, MAX_FILE_BYTES
from vulcaris.embeddings import Encoder
from vulcaris.spaces import _STOPWORDS, space_exists

TYPES = {".txt", ".md", ".csv", ".pdf", ".xlsx", ".docx", ".eml", ".tsv", ".log"}
SCHEMA = """
CREATE TABLE config(root TEXT, paused INTEGER DEFAULT 0, semantic INTEGER DEFAULT 0,
                    checked INTEGER DEFAULT 0, changes INTEGER DEFAULT 0);
CREATE TABLE files(name TEXT PRIMARY KEY, stamp TEXT, issue TEXT, changed INTEGER);
CREATE TABLE chunks(id INTEGER PRIMARY KEY, name TEXT, page INTEGER, body TEXT,
                    ref TEXT UNIQUE, vector BLOB);
CREATE INDEX source ON chunks(name);
CREATE INDEX pending ON chunks(id) WHERE vector IS NULL;
CREATE VIRTUAL TABLE terms USING fts5(name, body, tokenize='unicode61');
CREATE TRIGGER drop_chunk AFTER DELETE ON chunks BEGIN
    DELETE FROM terms WHERE rowid=old.id;
END;
"""


def safe(info):
    # Skip links, cloud placeholders, hidden files and reparse points.
    return not (stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x4406)


def local_root(value):
    root = Path(value)
    if not root.is_absolute() or str(value).startswith(("//", "\\\\")) or root.parent == root:
        raise ValueError("Choose a local subfolder, not a drive or network share.")
    if os.name == "nt":
        import ctypes
        if ctypes.windll.kernel32.GetDriveTypeW(root.anchor) == 4:
            raise ValueError("Choose a local drive.")
    if any(stat.S_ISLNK(p.lstat().st_mode) or getattr(p.lstat(), "st_file_attributes", 0) & 1024
           for p in (root, *root.parents)):
        raise ValueError("Choose a folder without links or junctions.")
    root = root.resolve(strict=True)
    if not root.is_dir() or root == root.parent:
        raise ValueError("Choose an existing local folder.")
    return root


def stamp(info):
    # Windows fstat reports a different creation timestamp than lstat.
    return f"{info.st_mtime_ns}:{0 if os.name == 'nt' else info.st_ctime_ns}:{info.st_size}:{info.st_ino}"


def current(root, name, expected):
    try:
        path = root / name
        if not path.is_relative_to(root) or path.resolve(strict=True) != path:
            return False
        info = path.lstat()
        return safe(info) and stat.S_ISREG(info.st_mode) and stamp(info) == expected
    except (OSError, RuntimeError):
        return False


def inventory(root, excluded, cancelled):
    pending = [root]
    while pending:
        if cancelled():
            return
        folder = pending.pop()
        if folder.resolve(strict=True) != folder:
            continue
        with os.scandir(folder) as entries:
            for entry in entries:
                if entry.name.startswith((".", "~$")) or re.search(r"[\[\]\r\n]", entry.name):
                    continue
                try:
                    info = entry.stat(follow_symlinks=False)
                except OSError:
                    continue
                if not safe(info):
                    continue
                path = Path(entry.path)
                if stat.S_ISDIR(info.st_mode):
                    if path != excluded and entry.name not in ("node_modules", "__pycache__"):
                        pending.append(path)
                elif stat.S_ISREG(info.st_mode) and path.suffix.lower() in TYPES:
                    # Windows DirEntry.stat omits file identity.
                    try:
                        version = stamp(path.lstat() if os.name == "nt" else info)
                    except OSError:
                        continue
                    yield path.relative_to(root).as_posix(), version


def extract(root, name, version):
    if not current(root, name, version):
        raise ValueError("File changed during sync.")
    with (root / name).open("rb") as stream:
        if stamp(os.fstat(stream.fileno())) != version:
            raise ValueError("File changed during sync.")
        data = stream.read(MAX_FILE_BYTES + 1)
    result = extract_document(name, data)
    if not current(root, name, version):
        raise ValueError("File changed during sync.")
    rows = []
    for number, text in enumerate(result["pages"], 1):
        start = 0
        while start < len(text):
            end = min(len(text), start + 800)
            if end < len(text):
                end = max(text.rfind(" ", start + 580, end), text.rfind("\n", start + 580, end))
                if end <= start:
                    end = start + 800
            body = text[start:end].strip()
            if body:
                key = f"{name}\0{version}\0{number}\0{start}\0{body}"
                rows.append((name, number, body, hashlib.sha256(key.encode()).hexdigest()))
            if end >= len(text):
                break
            start = end - 100
    return rows, "Some pages have no text" if result.get("scan_notice") else ""


def similarity(blob, query):
    return sum(map(operator.mul, array.array("f", blob), query))


def rank(db, query, vector):
    """Fuse indexed BM25 matches and the best cosine scores, preserving exact IDs."""
    ignore = _STOPWORDS | {"to", "of", "on", "in", "at", "is", "it", "my", "me", "we", "do", "an", "be"}
    words = [w for w in dict.fromkeys(re.findall(r"\w+", query.lower()))
             if len(w) > 1 and w not in ignore][:32]
    exact = [word for word in words if any(c.isdigit() for c in word)]
    lexical = {}
    if words:
        expr = " OR ".join(f'"{word}"' for word in (exact or words))
        for i, (key,) in enumerate(db.execute(
                "SELECT rowid FROM terms WHERE terms MATCH ? ORDER BY rank LIMIT 60", (expr,))):
            lexical[key] = 1 / (10 + i)
    scores = dict(lexical)
    dense = {}
    if vector is not None and not (exact and lexical):
        # Stream vectors, keeping only top scores. Near-duplicate business records
        # can crowd out the best match in a binary nearest-neighbor shortlist.
        rows = db.execute("SELECT id,vector FROM chunks WHERE vector IS NOT NULL")
        best = heapq.nlargest(60, ((similarity(blob, vector), key) for key, blob in rows))
        for i, (cosine, key) in enumerate(best):
            if cosine < .60 or cosine < best[0][0] - .04:
                break
            dense[key] = cosine
            scores[key] = scores.get(key, 0) + (cosine - .55) + .5 / (10 + i)
    hits = []
    for key, score in scores.items():
        row = dict(db.execute("""SELECT c.name, page, body, ref, stamp FROM chunks c
            JOIN files f ON f.name=c.name WHERE c.id=?""", (key,)).fetchone())
        if key in lexical and exact and all(w in (row["name"] + " " + row["body"]).lower() for w in exact):
            score += .25
        row["match"] = ("Keyword + semantic" if key in lexical else "Semantic") if key in dense else "Keyword"
        hits.append((score, row))
    return [row for _, row in sorted(hits, reverse=True, key=lambda h: h[0])]


class Knowledge:
    def __init__(self, spaces, encoder=None, interval=30):
        self.spaces = spaces.resolve()
        self.folder = self.spaces / "knowledge"
        self.encoder = encoder or Encoder(self.folder)
        self.interval = interval
        self.lock = threading.RLock()
        self.stop = threading.Event()
        self.wake = threading.Event()
        self.worker = None
        self.states = {}
        self.download = ""
        self.recent = {}
        for path in self.folder.glob("*.sqlite3"):
            if space_exists(path.stem, self.spaces):
                self.states[path.stem] = self._state()
        if self.states:
            self._start()

    @staticmethod
    def _state():
        return dict(due=0, status="Waiting", error="", next_batch=0)

    def _start(self):
        if not self.worker:
            self.worker = threading.Thread(target=self._run, daemon=True, name="Knowledge sync")
            self.worker.start()
        self.wake.set()

    def close(self):
        self.stop.set()
        self.wake.set()
        self.encoder.release(closing=True)
        if self.worker:
            self.worker.join(3)

    @contextmanager
    def database(self, sid, create=False):
        path = self.folder / (sid + ".sqlite3")
        if not create and not path.exists():
            raise ValueError("Link a folder first.")
        db = sqlite3.connect(path)
        try:
            db.row_factory = sqlite3.Row
            db.execute("PRAGMA secure_delete=ON")
            with db:
                yield db
        finally:
            db.close()

    def unlink(self, sid):
        with self.lock:
            if sid in self.states:
                (self.folder / (sid + ".sqlite3")).unlink(missing_ok=True)
                del self.states[sid]
                self.recent.pop(sid, None)

    def _run(self):
        while not self.stop.is_set():
            self.wake.clear()
            with self.lock:
                jobs = list(self.states.items())
            busy = False
            for sid, state in jobs:
                if self.stop.is_set() or AIRLOCK.ephemeral_mode:
                    break
                try:
                    busy |= self._step(sid, state)
                except Exception:
                    state.update(status="Sync interrupted", error="Check folder access and available disk space.",
                                 due=time.monotonic() + self.interval, next_batch=time.monotonic() + self.interval)
            self.encoder.release()
            if not busy:
                self.wake.wait(min(2, self.interval))

    def _step(self, sid, state):
        def cancelled():
            return self.stop.is_set() or AIRLOCK.ephemeral_mode or self.states.get(sid) is not state

        with self.lock:
            if cancelled() or min(state["due"], state["next_batch"]) > time.monotonic():
                return False
            with self.database(sid) as db:
                config = db.execute("SELECT * FROM config").fetchone()
                if config["paused"]:
                    state.update(due=math.inf, next_batch=math.inf)
                    return False
                if not config["semantic"]:
                    state["next_batch"] = math.inf
        if time.monotonic() >= state["due"]:
            state.update(status="Scanning", error="")
            root = local_root(config["root"])
            found = dict(inventory(root, self.spaces.parent, cancelled))
            with self.lock:
                if cancelled():
                    return False
                with self.database(sid) as db:
                    old = dict(db.execute("SELECT name,stamp FROM files"))
                    remove = [n for n in old if old[n] != found.get(n)]
                    db.executemany("DELETE FROM chunks WHERE name=?", [(n,) for n in remove])
                    db.executemany("DELETE FROM files WHERE name=?", [(n,) for n in remove])
            todo = [n for n in found if old.get(n) != found[n]]
            for start in range(0, len(todo), 32):
                batch = []
                for name in todo[start:start+32]:
                    if cancelled():
                        return False
                    try:
                        rows, issue = extract(root, name, found[name])
                    except Exception:
                        rows, issue = [], "Unreadable, scanned or over size limit"
                    batch.append((name, found[name], rows, issue))
                with self.lock:
                    if cancelled():
                        return False
                    with self.database(sid) as db:
                        for name, version, rows, issue in batch:
                            db.execute("INSERT INTO files VALUES (?,?,?,?)", (name, version, issue, int(time.time())))
                            for row in rows:
                                key = db.execute("INSERT INTO chunks(name,page,body,ref) VALUES (?,?,?,?)", row).lastrowid
                                db.execute("INSERT INTO terms(rowid,name,body) VALUES (?,?,?)", (key, name, row[2]))
                state["status"] = f"Indexing {start + len(batch)} of {len(todo)}"
            with self.lock:
                if cancelled():
                    return False
                with self.database(sid) as db:
                    changes = len(set(remove + todo))
                    if changes:
                        self.recent[sid] = [("Updated" if n in old else "Added") + " · " + n for n in todo[:10]]
                        removed = len(old.keys() - found.keys())
                        if removed:
                            self.recent[sid].insert(0, f"Removed · {removed} files")
                    db.execute("UPDATE config SET checked=?,changes=?", (int(time.time()), changes))
            state.update(status="Up to date", due=time.monotonic() + self.interval)
        if config["semantic"] and time.monotonic() >= state["next_batch"]:
            with self.lock:
                if cancelled():
                    return False
                with self.database(sid) as db:
                    batch = db.execute("SELECT ref,body FROM chunks WHERE vector IS NULL LIMIT 8").fetchall()
            if batch:
                state["status"] = "Building semantic index"
                try:
                    vectors = self.encoder.encode([row["body"] for row in batch])
                except Exception:
                    state.update(status="Keyword only", error="Check the local engine and embedding model.",
                                 next_batch=time.monotonic() + 30)
                    return False
                with self.lock:
                    if cancelled():
                        return False
                    with self.database(sid) as db:
                        db.executemany("UPDATE chunks SET vector=? WHERE ref=?",
                                       [(v.tobytes(), r["ref"]) for r, v in zip(batch, vectors)])
                return True
            state.update(status="Up to date", next_batch=state["due"])
        return False

    def _install(self):
        def progress(done, total, *_):
            self.download = f"Downloading {round(done / 1e6)} of 84 MB"
            if AIRLOCK.locked or AIRLOCK.ephemeral_mode:
                raise ValueError("Paused")

        try:
            self.encoder.install(self.stop, progress)
            self.download = ""
        except Exception:
            self.download = "Download interrupted. Check network and privacy settings, then retry."

    def api(self, request):
        sid, action = request["space_id"], request["action"]
        with self.lock:
            if not isinstance(sid, str) or not space_exists(sid, self.spaces):
                raise ValueError("Choose an existing Private Space.")
            if AIRLOCK.ephemeral_mode:
                raise ValueError("Folder sync and search are off in Private Session.")
            if action == "install":
                if AIRLOCK.locked:
                    raise ValueError("Offline Lock is on.")
                if sid not in self.states:
                    raise ValueError("Link a folder first.")
                if not self.encoder.path.exists() and not self.download.startswith("Downloading"):
                    self.download = "Downloading…"
                    threading.Thread(target=self._install, daemon=True).start()
            elif action == "link":
                if sid in self.states or (self.folder / (sid + ".sqlite3")).exists():
                    raise ValueError("Disconnect the current folder first.")
                root = local_root(request["path"])
                if root.is_relative_to(self.spaces.parent) or root == Path.home().resolve():
                    raise ValueError("Choose a document folder outside Vulcaris's data directory.")
                self.folder.mkdir(mode=0o700, parents=True, exist_ok=True)
                with self.database(sid, True) as db:
                    db.executescript(SCHEMA)
                    if sqlite3.sqlite_version_info >= (3, 42, 0):
                        db.execute("INSERT INTO terms(terms,rank) VALUES('secure-delete',1)")
                    db.execute("INSERT INTO config(root) VALUES (?)", (str(root),))
                self.states[sid] = self._state()
                self._start()
            elif action == "unlink":
                self.unlink(sid)
            elif action in ("pause", "resume", "sync", "enable", "disable"):
                if sid not in self.states:
                    raise ValueError("Link a folder first.")
                with self.database(sid) as db:
                    if action in ("enable", "disable"):
                        if action == "enable" and not self.encoder.path.is_file():
                            raise ValueError("Install the embedding model first.")
                        db.execute("UPDATE config SET semantic=?", (int(action == "enable"),))
                        if action == "disable":
                            db.execute("UPDATE chunks SET vector=NULL")
                    elif action != "sync":
                        db.execute("UPDATE config SET paused=?", (int(action == "pause"),))
                self.states[sid] = self._state()
                self.wake.set()
            elif action not in ("status", "linked", "search", "inspect"):
                raise ValueError("Unknown folder action.")
            state = self.states.get(sid)
            if state is None:
                if action in ("inspect", "search"):
                    raise ValueError("Folder disconnected.")
                return {"linked": False}
            with self.database(sid) as db:
                config = dict(db.execute("SELECT * FROM config").fetchone())
                if action == "linked":
                    return {"linked": True, "paused": config["paused"]}
                if action not in ("search", "inspect"):
                    total, issues = db.execute("SELECT count(*),sum(issue!='') FROM files").fetchone()
                    chunks = db.execute("SELECT count(*) FROM chunks").fetchone()[0]
                    remaining = db.execute("SELECT count(*) FROM chunks WHERE vector IS NULL").fetchone()[0]
                    return dict(config, linked=True, status="Paused" if config["paused"] else state["status"],
                                recent=self.recent.get(sid, []), error=state["error"], files=total, issues=issues or 0, chunks=chunks,
                                embedded=chunks-remaining, installed=self.encoder.path.is_file(), download=self.download,
                                warnings=[dict(row) for row in db.execute(
                                    "SELECT name,issue FROM files WHERE issue!='' LIMIT 10")])
                if config["paused"]:
                    raise ValueError("Resume sync to search this folder.")
        root = local_root(config["root"])
        vector = None
        warning = ""
        if action == "search":
            query = request["query"].strip()[:2000]
            if not query:
                raise ValueError("Enter a question or search term.")
            if config["semantic"]:
                try:
                    vector = self.encoder.encode([query], query=True)[0]
                except Exception:
                    warning = "Semantic search unavailable. Showing keyword matches."
        with self.lock:
            if self.states.get(sid) is not state or AIRLOCK.ephemeral_mode:
                raise ValueError("Folder settings changed. Retry.")
            with self.database(sid) as db:
                if action == "inspect":
                    row = db.execute("""SELECT c.name,page,body,stamp FROM chunks c
                        JOIN files f ON f.name=c.name WHERE ref=?""", (request["ref"],)).fetchone()
                    if not row or not current(root, row["name"], row["stamp"]):
                        raise ValueError("This passage changed or was removed. Search again.")
                    return dict(name=row["name"], page=row["page"], body=row["body"])
                hits = []
                used = 0
                budget = max(300, min(4800, int(request.get("budget", 2400))))
                for item in rank(db, query, vector):
                    if any(r["name"] == item["name"] and r["page"] == item["page"] for r in hits):
                        continue
                    if not current(root, item["name"], item.pop("stamp")):
                        continue
                    cost = math.ceil((len(item["body"]) + len(item["name"])) / 3) + 20
                    if used + cost > budget:
                        continue
                    used += cost
                    hits.append(item)
                    if len(hits) == 8:
                        break
                return {"hits": hits, "warning": warning, "tokens": used}
