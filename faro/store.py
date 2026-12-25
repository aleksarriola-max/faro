"""SQLite storage: the queue, the cases and the audit trail live in one file on the agent's disk."""
import hashlib
import json
import sqlite3
import threading

SCHEMA = """
CREATE TABLE IF NOT EXISTS inbox(id TEXT PRIMARY KEY, mail TEXT, status TEXT DEFAULT 'new', attempts INT DEFAULT 0,
  next_at REAL DEFAULT 0, error TEXT, created REAL);
CREATE TABLE IF NOT EXISTS outbox(key TEXT PRIMARY KEY, case_id INT, recipient TEXT, inbox_id TEXT, message_id TEXT, text TEXT,
  status TEXT DEFAULT 'new', attempts INT DEFAULT 0, next_at REAL DEFAULT 0, error TEXT, created REAL, sent REAL);
CREATE TABLE IF NOT EXISTS cases(id INTEGER PRIMARY KEY AUTOINCREMENT, sender TEXT, thread_id TEXT, inbox_id TEXT, message_id TEXT,
  text TEXT, facts TEXT, status TEXT DEFAULT 'open', review TEXT, trusted INT DEFAULT 1, pre_ok INT DEFAULT 0,
  self_report INT DEFAULT 1, created REAL, updated REAL);
CREATE TABLE IF NOT EXISTS names(key TEXT, case_id INT, side TEXT);
CREATE TABLE IF NOT EXISTS matches(id INTEGER PRIMARY KEY AUTOINCREMENT, sought INT, found INT, sought_person TEXT, found_person TEXT,
  level TEXT, score REAL, reasons TEXT, state TEXT, said_yes INT DEFAULT 0, proxy INT DEFAULT 0, approvals TEXT DEFAULT '[]',
  created REAL, updated REAL, UNIQUE(sought, found, sought_person));
CREATE TABLE IF NOT EXISTS blocks(seeker TEXT, found TEXT, at REAL, UNIQUE(seeker, found));
CREATE TABLE IF NOT EXISTS words(sender TEXT, mark TEXT, at REAL, UNIQUE(sender, mark));
CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY AUTOINCREMENT, at REAL, actor TEXT, action TEXT, case_id INT, detail TEXT, hash TEXT);
CREATE INDEX IF NOT EXISTS cases_thread ON cases(thread_id);
CREATE INDEX IF NOT EXISTS cases_sender ON cases(sender);
CREATE INDEX IF NOT EXISTS names_key ON names(key, side);
CREATE TABLE IF NOT EXISTS hints(sought INT, found INT, reasons TEXT, created REAL, PRIMARY KEY(sought, found));
CREATE INDEX IF NOT EXISTS matches_found ON matches(found, state);
CREATE INDEX IF NOT EXISTS matches_sought ON matches(sought, state);
"""


def link(prev: str, at, actor, action, case_id, detail) -> str:
    return hashlib.sha256((prev + json.dumps([float(at), actor, action, case_id, detail], ensure_ascii=False)).encode()).hexdigest()


class Store:
    def __init__(self, path: str):
        self.lock = threading.RLock()
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("PRAGMA synchronous=FULL")
        self.db.executescript(SCHEMA)
        have = {r["name"] for r in self.db.execute("PRAGMA table_info(cases)")}
        for col in ("taken_by TEXT", "alerted REAL DEFAULT 0"):  # added after the first release
            if col.split()[0] not in have:
                self.db.execute(f"ALTER TABLE cases ADD COLUMN {col}")

    def rows(self, sql: str, *args) -> list[dict]:
        with self.lock:
            return [self._load(dict(r)) for r in self.db.execute(sql, args)]

    def row(self, sql: str, *args) -> dict | None:
        found = self.rows(sql, *args)
        return found[0] if found else None

    @staticmethod
    def _load(r: dict) -> dict:
        for k in ("mail", "facts", "sought_person", "found_person", "reasons", "approvals"):
            if isinstance(r.get(k), str):
                r[k] = json.loads(r[k])
        return r

    def run(self, sql: str, *args) -> int:
        return self.db.execute(sql, [json.dumps(a, ensure_ascii=False) if isinstance(a, (dict, list)) else a for a in args]).lastrowid

    # The audit trail is a hash chain: changing or removing any past line breaks every line after it.

    def head(self) -> str:
        r = self.row("SELECT hash FROM audit ORDER BY id DESC LIMIT 1")
        return r["hash"] if r else "0" * 64

    def audit(self, at, actor, action, case_id, detail):
        self.run("INSERT INTO audit(at,actor,action,case_id,detail,hash) VALUES(?,?,?,?,?,?)", at, actor, action, case_id, detail,
                 link(self.head(), at, actor, action, case_id, detail))

    def verify_audit(self) -> int | None:
        """The id of the first line that does not fit the chain, or None if the trail is intact."""
        prev = "0" * 64
        for r in self.rows("SELECT * FROM audit ORDER BY id"):
            if r["hash"] != link(prev, r["at"], r["actor"], r["action"], r["case_id"], r["detail"]):
                return r["id"]
            prev = r["hash"]
        return None
