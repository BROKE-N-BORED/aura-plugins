#!/usr/bin/env python3
"""UserPromptSubmit hook — save message, inject relevant history."""

import json
import sys
import os
from pathlib import Path

plugin_root = os.environ.get("CLAUDE_PLUGIN_ROOT", str(Path(__file__).parent.parent))
sys.path.insert(0, os.path.join(plugin_root, "scripts"))

import lcm_db

lcm_db.init_db()

try:
    data = json.loads(sys.stdin.read())
    prompt = data.get("prompt", "")
    session_id = data.get("session_id", "default")

    # Save user message
    lcm_db.save_message(session_id, "user", prompt)

    # Search for relevant context from history
    relevant = lcm_db.search(prompt, limit=3)

    if relevant:
        lines = []
        for r in relevant:
            if r["type"] == "summary":
                label = f"[Memory L{r['level']} — {r['session_id'][:8]}]"
            else:
                label = f"[History — {r['session_id'][:8]}]"
            # Truncate long content to avoid bloating context
            snippet = r["content"][:600].replace("\n", " ")
            lines.append(f"{label} {snippet}")

        context_block = "\n".join(lines)
        out = {
            "continue": True,
            "additionalContext": (
                "**[LCM] Relevant context from previous sessions:**\n"
                + context_block
            )
        }
    else:
        out = {"continue": True}

    print(json.dumps(out))

except Exception as e:
    # Never block the user's prompt on errors
    print(json.dumps({"continue": True}), file=sys.stderr)
    print(json.dumps({"continue": True}))
