#!/usr/bin/env python3
"""LCM Status — token usage and DAG health report."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import lcm_db

lcm_db.init_db()

session_id = sys.argv[1] if len(sys.argv) > 1 else "default"
s = lcm_db.status(session_id)

bar_len = 30
filled = int(s["usage_pct"] / 100 * bar_len)
bar = "█" * filled + "░" * (bar_len - filled)

print(f"""
╔══════════════════════════════════╗
║   LCM Context Status             ║
╠══════════════════════════════════╣
║ Session : {s['session_id'][:24]:<24} ║
║ Tokens  : {s['estimated_tokens']:>6} / 40000           ║
║ Usage   : [{bar}] {s['usage_pct']:>5}% ║
╠══════════════════════════════════╣
║ Active messages  : {s['active_messages']:<14} ║
║ Archived messages: {s['archived_messages']:<14} ║
║ Summaries (L1)  : {s['summaries_by_level'].get('1', 0):<14} ║
║ Summaries (L2)  : {s['summaries_by_level'].get('2', 0):<14} ║
║ Summaries (L3)  : {s['summaries_by_level'].get('3', 0):<14} ║
╠══════════════════════════════════╣
║ Compaction needed: {'YES ⚠' if s['compaction_needed'] else 'No  ✓':<14} ║
╚══════════════════════════════════╝
""")
