---
name: Token Awareness
description: Use this skill when monitoring context token usage, deciding when to trigger LCM compaction, or explaining token budget to the user. Activates when the user asks about context size, token usage, memory limits, or when status shows high usage.
version: 0.1.0
---

## Token Budget Model

Claude Code sessions have a finite context window. The lossless-context plugin tracks token usage via:

```bash
python3 $CLAUDE_PLUGIN_ROOT/scripts/lcm_db.py tokens <session_id>
```

**Thresholds:**
| Usage | Status | Action |
|-------|--------|--------|
| 0–60% | Normal | No action needed |
| 60–80% | Caution | Mention to user if asked |
| 80–95% | Warning | Suggest `/lcm:compact` |
| 95%+ | Critical | Trigger compaction immediately |

## Token Estimation

The plugin estimates tokens as `len(text) // 4`, which is accurate to within ~10% for English text. This is intentionally conservative — actual token counts may be slightly lower.

## Compaction Is Lossless

Reassure users: compaction does NOT delete information. Every original message stays in the database. Only the active context window is compressed. Users can always recall any detail with `/lcm:recall <query>`.

## What Counts Toward Token Budget

- Active (non-compacted) messages in the current session
- All summary nodes for the session
- Does NOT include: compacted raw messages (they're archived, not in active context)

## Proactive Warnings

When running any tool that reads `/lcm:status` output, check `usage_pct`. If >80%, add a brief inline warning:
> ⚠ Context at 84% — consider running `/lcm:compact` to free space.

Don't repeat this warning more than once per session unless usage increases further.
