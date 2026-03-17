# gitnexus

Code intelligence powered by a knowledge graph. Indexes every function, dependency, call chain, and execution flow in your codebase — then automatically enriches Claude's searches and analysis with graph context.

Ported from [abhigyanpatwari/GitNexus](https://github.com/abhigyanpatwari/GitNexus) for the aura-marketplace.

## What it does

- **Knowledge graph indexing** — maps every file, function, import, and call relationship
- **Augmented search** — automatically enriches Grep/Glob/Bash searches with graph context
- **Stale index detection** — notifies you to reindex after git commits/merges
- **7 specialized skills** — debugging, exploring, impact analysis, PR review, refactoring, and more
- **MCP server** — exposes graph tools directly to Claude for deep codebase queries

## Prerequisites

- Node.js 18+ (`node --version`)
- GitNexus CLI: `npm install -g gitnexus`

## Quick start

```
/gitnexus-setup
```

This installs the CLI and indexes your current repo. That's it — graph context will automatically enrich all searches from that point on.

## Commands

| Command | Description |
|---------|-------------|
| `/gitnexus-setup` | Install CLI + first-time index |
| `/gitnexus-analyze` | Reindex after code changes |

## Skills (auto-activate)

| Skill | Triggers when... |
|-------|-----------------|
| `gitnexus-cli` | Indexing, status, wiki generation |
| `gitnexus-exploring` | "How does X work?", architecture questions |
| `gitnexus-debugging` | "Why is X failing?", tracing errors |
| `gitnexus-impact-analysis` | "What breaks if I change X?" |
| `gitnexus-pr-review` | Reviewing pull requests |
| `gitnexus-refactoring` | Renaming, extracting, restructuring code |
| `gitnexus-guide` | "What tools does GitNexus have?" |

## Notes

- The MCP server requires `gitnexus` to be installed globally
- Index is stored in `.gitnexus/` in your project root (add to `.gitignore`)
- Reindex with `/gitnexus-analyze` after significant changes

## License

PolyForm Noncommercial — original work by [abhigyanpatwari](https://github.com/abhigyanpatwari)
