---
name: lcm-status
description: Show LCM context usage — token count, DAG summary counts, compaction status
argument-hint: "[session_id]"
allowed-tools: Bash
---

Run the LCM status display for the current session.

If a session_id argument was provided, use it. Otherwise use "default".

Run:
```bash
python3 $CLAUDE_PLUGIN_ROOT/scripts/lcm_status.py <session_id>
```

After showing the output, interpret it for the user:
- If usage_pct < 60: "Context is healthy, no action needed."
- If usage_pct 60–80: "Context is getting full. You may want to run `/lcm:compact` soon."
- If usage_pct > 80: "⚠ Context is nearly full. Run `/lcm:compact` to compress old messages."
- If summaries exist at L2 or L3: mention that deep history is preserved in the DAG.
