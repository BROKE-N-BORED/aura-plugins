#!/usr/bin/env python3
"""LCM Compaction — Groq-powered DAG summarization for lossless-context plugin."""

import json
import sys
import os
import urllib.request
from pathlib import Path

# Add scripts dir so lcm_db is importable
sys.path.insert(0, str(Path(__file__).parent))
import lcm_db

GROQ_CONFIG = Path.home() / "groqapiconfig.json"
GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
MODEL = "llama-3.3-70b-versatile"
COMPACT_CHUNK = 20      # messages per compaction run
L1_THRESHOLD = 5        # level-1 summaries before building level-2
L2_THRESHOLD = 5        # level-2 summaries before building level-3
MAX_LEVEL = 3


def load_key():
    with open(GROQ_CONFIG) as f:
        cfg = json.load(f)
    # Support various key names
    for k in ("key", "groq_api_key", "api_key", "GROQ_API_KEY"):
        if k in cfg:
            return cfg[k]
    return list(cfg.values())[0]


def groq(messages, max_tokens=600):
    payload = json.dumps({
        "model": MODEL,
        "messages": messages,
        "max_tokens": max_tokens,
        "temperature": 0.2
    }).encode()
    req = urllib.request.Request(GROQ_URL, data=payload, headers={
        "Authorization": f"Bearer {load_key()}",
        "Content-Type": "application/json"
    })
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read())["choices"][0]["message"]["content"].strip()


def summarize_messages(msgs):
    convo = "\n".join(f"[{m['role'].upper()}]: {m['content'][:800]}" for m in msgs)
    return groq([
        {"role": "system", "content":
            "You are a precise conversation summarizer. Preserve ALL key decisions, "
            "file paths, code snippets, facts, and technical details. Output a dense "
            "but readable plain-text summary. Never omit technical specifics."},
        {"role": "user", "content": f"Summarize this conversation chunk:\n\n{convo}"}
    ])


def summarize_summaries(sums, level):
    combined = "\n\n---\n\n".join(s["content"] for s in sums)
    return groq([
        {"role": "system", "content":
            f"You are compressing level-{level} conversation summaries into a single "
            f"higher-level summary. Preserve all important decisions and technical details. "
            "Be thorough and dense."},
        {"role": "user", "content": f"Create a unified summary:\n\n{combined}"}
    ])


def compact(session_id):
    lcm_db.init_db()
    result = {"session_id": session_id, "steps": []}

    # Step 1: compact oldest raw messages → level-1 summary
    msgs = lcm_db.get_oldest_active(session_id, limit=COMPACT_CHUNK)
    if len(msgs) >= 5:
        summary = summarize_messages(msgs)
        ids = [m["id"] for m in msgs]
        lcm_db.save_summary(session_id, summary, ids, level=1)
        lcm_db.mark_compacted(ids)
        result["steps"].append({
            "action": "messages→L1",
            "compacted": len(ids),
            "summary_tokens": lcm_db.tokens(summary)
        })

    # Step 2: if enough level-1 summaries, merge into level-2
    l1 = lcm_db.get_summaries(session_id, level=1)
    if len(l1) >= L1_THRESHOLD:
        batch = l1[-L1_THRESHOLD:]
        summary = summarize_summaries(batch, level=1)
        ids = [s["id"] for s in batch]
        lcm_db.save_summary(session_id, summary, ids, level=2)
        result["steps"].append({
            "action": "L1→L2",
            "merged": len(ids),
            "summary_tokens": lcm_db.tokens(summary)
        })

    # Step 3: if enough level-2 summaries, merge into level-3
    if MAX_LEVEL >= 3:
        l2 = lcm_db.get_summaries(session_id, level=2)
        if len(l2) >= L2_THRESHOLD:
            batch = l2[-L2_THRESHOLD:]
            summary = summarize_summaries(batch, level=2)
            ids = [s["id"] for s in batch]
            lcm_db.save_summary(session_id, summary, ids, level=3)
            result["steps"].append({
                "action": "L2→L3",
                "merged": len(ids),
                "summary_tokens": lcm_db.tokens(summary)
            })

    result["tokens_after"] = lcm_db.session_tokens(session_id)
    result["status"] = "ok" if result["steps"] else "skipped"
    return result


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: lcm_compact.py <session_id>", file=sys.stderr)
        sys.exit(1)
    print(json.dumps(compact(sys.argv[1]), indent=2))
