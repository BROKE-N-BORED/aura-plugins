#!/usr/bin/env python3
"""Stop hook — check token usage, trigger background compaction if needed."""

import json
import sys
import os
import subprocess
from pathlib import Path

plugin_root = os.environ.get("CLAUDE_PLUGIN_ROOT", str(Path(__file__).parent.parent))
sys.path.insert(0, os.path.join(plugin_root, "scripts"))

import lcm_db

lcm_db.init_db()

try:
    data = json.loads(sys.stdin.read())
    session_id = data.get("session_id", "default")

    # Save any assistant message content if provided in transcript
    transcript = data.get("transcript", [])
    if transcript:
        last = transcript[-1] if isinstance(transcript, list) else None
        if last and isinstance(last, dict):
            role = last.get("role", "")
            content = last.get("content", "")
            if role == "assistant" and content:
                if isinstance(content, list):
                    # Content blocks format
                    text = " ".join(
                        b.get("text", "") for b in content
                        if isinstance(b, dict) and b.get("type") == "text"
                    )
                else:
                    text = str(content)
                if text.strip():
                    lcm_db.save_message(session_id, "assistant", text)

    # Check token count and compact if over threshold
    tok = lcm_db.session_tokens(session_id)
    if tok >= 40000:
        compact_script = os.path.join(plugin_root, "scripts", "lcm_compact.py")
        subprocess.Popen(
            ["python3", compact_script, session_id],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True
        )

except Exception:
    pass  # Never block on errors
