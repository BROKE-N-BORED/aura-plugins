---
name: gitnexus-setup
description: Install GitNexus CLI globally and index the current repository for the first time
argument-hint: ""
allowed-tools: Bash
---

Install GitNexus globally and run the first index on the current working directory.

Step 1 — Install globally (only needed once):
```bash
npm install -g gitnexus
```

Step 2 — Verify install:
```bash
gitnexus --version
```

Step 3 — Index the current repo:
```bash
gitnexus analyze
```

This creates a `.gitnexus/` directory in the project root containing the knowledge graph. It may take 30–120 seconds for large repos.

After indexing, tell the user:
- What was indexed (files, functions, dependencies found)
- That future searches will be automatically augmented with graph context
- That they can run `/gitnexus-analyze` any time to reindex after major changes
- That the MCP server is now available for deep graph queries
