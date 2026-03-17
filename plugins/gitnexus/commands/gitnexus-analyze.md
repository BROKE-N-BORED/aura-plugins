---
name: gitnexus-analyze
description: Reindex the current repository with GitNexus to update the knowledge graph after code changes
argument-hint: "[--embeddings]"
allowed-tools: Bash
---

Reindex the current repository to refresh the GitNexus knowledge graph.

Run:
```bash
gitnexus analyze
```

If the user passed `--embeddings` as an argument, run:
```bash
gitnexus analyze --embeddings
```

This updates the `.gitnexus/` knowledge graph with any code changes since the last index. Recommended after:
- Large refactors
- Adding new modules or packages
- Merging branches with significant changes

After indexing completes, summarize what changed (new files, updated dependencies, etc.) from the CLI output.

If `gitnexus` is not found, tell the user to run `/gitnexus-setup` first.
