# lossless-context

Lossless Context Management (LCM) for Claude Code. Never lose conversation history again.

Inspired by [lossless-claw](https://github.com/Martian-Engineering/lossless-claw) for OpenClaw — rebuilt as a native Claude Code plugin.

## What it does

When your conversation grows large, Claude Code normally compresses or truncates old messages. This plugin replaces that with a **DAG-based summarization system**:

1. Every message is saved to a local SQLite database
2. When token usage hits 40k, the oldest messages are summarized by Groq into compact nodes
3. Summaries are organized in a 3-level DAG (chunk → episode → session)
4. Relevant history is automatically injected at the start of each prompt
5. Nothing is ever deleted — all raw messages stay in the DB

## Prerequisites

- Claude Code with plugin support
- Python 3 (stdlib only — no pip installs needed)
- A Groq API key at `~/groqapiconfig.json` as `{"key": "gsk_..."}`

## Installation

```
/plugin install lossless-context@aura-marketplace
```

Or manually add to your `settings.json`:
```json
"enabledPlugins": {
  "lossless-context@aura-marketplace": true
}
```

## Commands

| Command | Description |
|---------|-------------|
| `/lcm-status [session_id]` | Show token usage and DAG health |
| `/lcm-recall <query>` | Search history for relevant context |
| `/lcm-compact [session_id]` | Manually trigger Groq compaction |

## How it works

```
Raw messages → (every 20 msgs) → L1 Summary → (every 5 L1s) → L2 Summary → (every 5 L2s) → L3 Summary
                                                    ↑                              ↑                  ↑
                                              chunk notes                   episode notes      session notes
```

All data stored at: `~/.claude/lcm_context.db`

## Token monitoring

The plugin tracks estimated token usage per session. At 40k tokens, background compaction fires automatically via the `Stop` hook. You can also run `/lcm-compact` manually at any time.

## License

MIT — XPRNC / broke.n.bored.studio
