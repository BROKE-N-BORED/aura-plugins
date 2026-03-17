---
name: lcm-recall
description: Search LCM history for relevant context matching a query — searches across all sessions, all DAG levels
argument-hint: "<search query>"
allowed-tools: Bash
---

Search the LCM history database for context relevant to the user's query.

Run:
```bash
python3 $CLAUDE_PLUGIN_ROOT/scripts/lcm_db.py search "<the user's query argument>"
```

Parse the JSON output and present results clearly:
- Group by type (summary vs message)
- Show level for summaries (L1/L2/L3 — higher = older/more condensed)
- Show session_id prefix and timestamp
- Truncate content display to ~200 chars but offer to show full text

If no results found, say: "No matching history found for '<query>'. This may be a new topic or the relevant sessions may not have been active with LCM enabled."

If results found, synthesize them: "Based on your history, here's what I found about '<query>': ..." and incorporate the content naturally rather than just dumping raw JSON.
