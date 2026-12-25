"""Conversation Store: multi-turn history in SQL + hybrid compaction.

Hybrid compaction = last KEEP_LAST_MESSAGES verbatim + one rolling summary of everything older.
PoC summary is extractive (older user questions, truncated); production asks the small model via the
LLM Gateway. Also holds the HITL `approvals` table used by the Section E hooks."""
import sqlite3
import time
from . import config
from .textutil import n_tokens

_SCHEMA = """
CREATE TABLE IF NOT EXISTS messages (
  id INTEGER PRIMARY KEY AUTOINCREMENT, conversation_id TEXT NOT NULL, user_id TEXT NOT NULL,
  role TEXT NOT NULL CHECK (role IN ('user','assistant')), content TEXT NOT NULL,
  tokens INTEGER NOT NULL, compacted INTEGER NOT NULL DEFAULT 0, created_at REAL NOT NULL);
CREATE INDEX IF NOT EXISTS ix_messages_conv ON messages (conversation_id, id);
CREATE TABLE IF NOT EXISTS summaries (
  conversation_id TEXT PRIMARY KEY, summary TEXT NOT NULL, upto_message_id INTEGER NOT NULL, updated_at REAL NOT NULL);
CREATE TABLE IF NOT EXISTS approvals (
  id INTEGER PRIMARY KEY AUTOINCREMENT, conversation_id TEXT, user_id TEXT NOT NULL, tool TEXT NOT NULL,
  args TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'pending', decided_by TEXT, created_at REAL NOT NULL);
"""


class History:
    def __init__(self, path=None):
        path = path or config.SQLITE_FILE
        if str(path) != ":memory:":
            path.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(str(path))
        self.db.executescript(_SCHEMA)

    def add(self, conv: str, user_id: str, role: str, content: str):
        """Only PII-masked text is ever stored."""
        self.db.execute("INSERT INTO messages (conversation_id,user_id,role,content,tokens,created_at) "
                        "VALUES (?,?,?,?,?,?)", (conv, user_id, role, content, n_tokens(content), time.time()))
        self.db.commit()
        self._compact(conv)

    def _compact(self, conv: str):
        rows = self.db.execute("SELECT id, role, content, tokens FROM messages WHERE conversation_id=? "
                               "AND compacted=0 ORDER BY id", (conv,)).fetchall()
        if sum(r[3] for r in rows) <= config.COMPACT_OVER_TOKENS or len(rows) <= config.KEEP_LAST_MESSAGES:
            return
        old = rows[:-config.KEEP_LAST_MESSAGES]
        prev = self.db.execute("SELECT summary FROM summaries WHERE conversation_id=?", (conv,)).fetchone()
        bits = [prev[0]] if prev else []
        bits += [f"User asked: {c[:120]}" for _, role, c, _ in old if role == "user"]
        self.db.execute("INSERT OR REPLACE INTO summaries VALUES (?,?,?,?)",
                        (conv, " | ".join(bits)[-800:], old[-1][0], time.time()))
        self.db.execute(f"UPDATE messages SET compacted=1 WHERE id IN ({','.join('?' * len(old))})",
                        [r[0] for r in old])
        self.db.commit()

    def context(self, conv: str) -> dict:
        s = self.db.execute("SELECT summary FROM summaries WHERE conversation_id=?", (conv,)).fetchone()
        recent = self.db.execute("SELECT role, content FROM messages WHERE conversation_id=? AND compacted=0 "
                                 "ORDER BY id", (conv,)).fetchall()
        return {"summary": s[0] if s else "", "recent": [{"role": r, "content": c} for r, c in recent]}

    def last_user_question(self, conv: str):
        r = self.db.execute("SELECT content FROM messages WHERE conversation_id=? AND role='user' "
                            "ORDER BY id DESC LIMIT 1", (conv,)).fetchone()
        return r[0] if r else None
