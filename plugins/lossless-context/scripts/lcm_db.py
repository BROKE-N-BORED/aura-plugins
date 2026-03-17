#!/usr/bin/env python3
"""LCM Database — SQLite storage for lossless-context plugin."""

import sqlite3
import json
import sys
from datetime import datetime
from pathlib import Path

DB_PATH = Path.home() / ".claude" / "lcm_context.db"


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


def init_db():
    conn = get_conn()
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS sessions (
            id TEXT PRIMARY KEY,
            created_at TEXT NOT NULL,
            last_active TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id TEXT NOT NULL,
            role TEXT NOT NULL,
            content TEXT NOT NULL,
            token_estimate INTEGER NOT NULL DEFAULT 0,
            timestamp TEXT NOT NULL,
            compacted INTEGER NOT NULL DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS summaries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id TEXT NOT NULL,
            content TEXT NOT NULL,
            source_ids TEXT NOT NULL,
            parent_id INTEGER,
            level INTEGER NOT NULL DEFAULT 1,
            timestamp TEXT NOT NULL,
            token_estimate INTEGER NOT NULL DEFAULT 0
        );
        CREATE INDEX IF NOT EXISTS idx_messages_session ON messages(session_id, compacted);
        CREATE INDEX IF NOT EXISTS idx_summaries_session ON summaries(session_id, level);
    """)
    conn.commit()
    conn.close()


def tokens(text):
    return max(1, len(text) // 4)


def ensure_session(conn, session_id):
    now = datetime.utcnow().isoformat()
    conn.execute(
        "INSERT OR IGNORE INTO sessions(id, created_at, last_active) VALUES(?,?,?)",
        (session_id, now, now)
    )
    conn.execute(
        "UPDATE sessions SET last_active=? WHERE id=?",
        (now, session_id)
    )


def save_message(session_id, role, content):
    conn = get_conn()
    ensure_session(conn, session_id)
    conn.execute(
        "INSERT INTO messages(session_id,role,content,token_estimate,timestamp) VALUES(?,?,?,?,?)",
        (session_id, role, content, tokens(content), datetime.utcnow().isoformat())
    )
    conn.commit()
    conn.close()


def get_oldest_active(session_id, limit=20):
    conn = get_conn()
    rows = conn.execute(
        "SELECT id,role,content FROM messages WHERE session_id=? AND compacted=0 ORDER BY id ASC LIMIT ?",
        (session_id, limit)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def mark_compacted(message_ids):
    if not message_ids:
        return
    conn = get_conn()
    conn.execute(
        f"UPDATE messages SET compacted=1 WHERE id IN ({','.join('?'*len(message_ids))})",
        message_ids
    )
    conn.commit()
    conn.close()


def save_summary(session_id, content, source_ids, parent_id=None, level=1):
    conn = get_conn()
    ensure_session(conn, session_id)
    conn.execute(
        "INSERT INTO summaries(session_id,content,source_ids,parent_id,level,timestamp,token_estimate) VALUES(?,?,?,?,?,?,?)",
        (session_id, content, json.dumps(source_ids), parent_id, level,
         datetime.utcnow().isoformat(), tokens(content))
    )
    conn.commit()
    conn.close()


def get_summaries(session_id, level=None):
    conn = get_conn()
    if level:
        rows = conn.execute(
            "SELECT * FROM summaries WHERE session_id=? AND level=? ORDER BY id ASC",
            (session_id, level)
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM summaries WHERE session_id=? ORDER BY level ASC, id ASC",
            (session_id,)
        ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def session_tokens(session_id):
    conn = get_conn()
    msg_t = conn.execute(
        "SELECT COALESCE(SUM(token_estimate),0) FROM messages WHERE session_id=? AND compacted=0",
        (session_id,)
    ).fetchone()[0]
    sum_t = conn.execute(
        "SELECT COALESCE(SUM(token_estimate),0) FROM summaries WHERE session_id=?",
        (session_id,)
    ).fetchone()[0]
    conn.close()
    return msg_t + sum_t


def search(query, limit=3):
    """Keyword search across summaries (high-level first) and recent messages."""
    words = [w for w in query.lower().split() if len(w) > 3][:6]
    if not words:
        return []
    conn = get_conn()
    results = []
    seen = set()
    for word in words:
        pat = f"%{word}%"
        for row in conn.execute(
            "SELECT 'summary' as type,content,level,session_id,timestamp FROM summaries "
            "WHERE LOWER(content) LIKE ? ORDER BY level DESC, id DESC LIMIT ?",
            (pat, limit)
        ).fetchall():
            r = dict(row)
            if r["content"] not in seen:
                seen.add(r["content"])
                results.append(r)
        for row in conn.execute(
            "SELECT 'message' as type,content,0 as level,session_id,timestamp FROM messages "
            "WHERE LOWER(content) LIKE ? AND compacted=0 ORDER BY id DESC LIMIT ?",
            (pat, limit)
        ).fetchall():
            r = dict(row)
            if r["content"] not in seen:
                seen.add(r["content"])
                results.append(r)
    conn.close()
    return results[:limit]


def status(session_id):
    conn = get_conn()
    active = conn.execute(
        "SELECT COUNT(*) FROM messages WHERE session_id=? AND compacted=0", (session_id,)
    ).fetchone()[0]
    archived = conn.execute(
        "SELECT COUNT(*) FROM messages WHERE session_id=? AND compacted=1", (session_id,)
    ).fetchone()[0]
    sums = conn.execute(
        "SELECT level, COUNT(*) as c FROM summaries WHERE session_id=? GROUP BY level",
        (session_id,)
    ).fetchall()
    conn.close()
    tok = session_tokens(session_id)
    return {
        "session_id": session_id,
        "active_messages": active,
        "archived_messages": archived,
        "summaries_by_level": {str(r[0]): r[1] for r in sums},
        "estimated_tokens": tok,
        "threshold": 40000,
        "compaction_needed": tok >= 40000,
        "usage_pct": round(tok / 40000 * 100, 1)
    }


if __name__ == "__main__":
    init_db()
    cmd = sys.argv[1] if len(sys.argv) > 1 else "help"
    if cmd == "init":
        print("DB ready.")
    elif cmd == "status":
        sid = sys.argv[2] if len(sys.argv) > 2 else "default"
        print(json.dumps(status(sid), indent=2))
    elif cmd == "search":
        q = " ".join(sys.argv[2:])
        print(json.dumps(search(q), indent=2))
    elif cmd == "save":
        d = json.loads(sys.stdin.read())
        save_message(d["session_id"], d["role"], d["content"])
    elif cmd == "tokens":
        print(session_tokens(sys.argv[2]))
