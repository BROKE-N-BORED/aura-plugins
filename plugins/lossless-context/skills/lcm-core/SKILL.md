---
name: LCM Core
description: Use this skill when working with lossless context management — recalling history, understanding the DAG structure, injecting past decisions, or responding to questions about what was discussed or decided in previous sessions.
version: 0.1.0
---

## What is LCM

The lossless-context plugin maintains a SQLite database (`~/.claude/lcm_context.db`) that persists every conversation message. When context grows large, older messages are compressed into a DAG (Directed Acyclic Graph) of summaries using Groq:

- **Level 0**: Raw messages (exact text, recent turns)
- **Level 1**: Chunk summaries (every 20 messages → 1 summary)
- **Level 2**: Meta-summaries (every 5 L1 summaries → 1 summary)
- **Level 3**: Session-level summary (every 5 L2 summaries → 1 summary)

Nothing is ever deleted. Compacted messages stay in the DB marked `compacted=1`. Summaries link back to their source IDs.

## Proactive Recall Behavior

When the `UserPromptSubmit` hook fires, relevant history is automatically searched and injected as `additionalContext`. When you see a block starting with `**[LCM] Relevant context from previous sessions:**`, treat it as authoritative background — reference it naturally without announcing "according to my memory".

If a user asks about something that may have been discussed before and no context was injected, proactively run:

```bash
python3 $CLAUDE_PLUGIN_ROOT/scripts/lcm_db.py search "<keywords>"
```

## Key Behaviors

- **Reference injected context naturally** — don't expose the LCM machinery unless asked
- **When unsure if history exists**, search before saying "I don't know"
- **After important decisions**, note them explicitly so they're captured in the next compaction
- **Token awareness**: When `/lcm:status` shows usage >80%, warn the user and suggest `/lcm:compact`

## Database Schema Reference

```sql
messages(id, session_id, role, content, token_estimate, timestamp, compacted)
summaries(id, session_id, content, source_ids, parent_id, level, timestamp, token_estimate)
sessions(id, created_at, last_active)
```

## When to Search History

Search history proactively when user:
- References a previous decision ("like we decided before", "what did we pick for X")
- Asks about something that sounds like prior work ("remember when we fixed...")
- Continues a project that may have history in the DB
- Asks "what was the plan for X" or "how did we set up Y"
