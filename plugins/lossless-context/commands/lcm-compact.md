---
name: lcm-compact
description: Manually trigger LCM compaction — compresses oldest messages into DAG summaries using Groq
argument-hint: "[session_id]"
allowed-tools: Bash
---

Manually trigger LCM compaction for the given session (or "default" if not specified).

First, show current status:
```bash
python3 $CLAUDE_PLUGIN_ROOT/scripts/lcm_db.py status <session_id>
```

Then run compaction:
```bash
python3 $CLAUDE_PLUGIN_ROOT/scripts/lcm_compact.py <session_id>
```

This may take 5–15 seconds as it calls the Groq API. Let the user know it's running.

Parse the JSON result and report:
- How many messages were compacted
- Whether L1→L2 or L2→L3 merging happened
- Token count before and after
- If status was "skipped": explain that not enough messages exist yet to compact (minimum 5 needed)

After compaction, run status again to show the new token usage:
```bash
python3 $CLAUDE_PLUGIN_ROOT/scripts/lcm_status.py <session_id>
```

Reassure the user: "All original messages are preserved in the database — only the active context window was compressed."
