#!/usr/bin/env node
/**
 * GitNexus Claude Code Plugin Hook (aura-marketplace port)
 *
 * PreToolUse  — intercepts Grep/Glob/Bash searches and augments
 *               with graph context from the GitNexus index.
 * PostToolUse — detects stale index after git mutations and notifies
 *               the agent to reindex.
 */

const fs = require('fs');
const path = require('path');
const { spawnSync } = require('child_process');

function readInput() {
  try {
    return JSON.parse(fs.readFileSync(0, 'utf-8'));
  } catch {
    return {};
  }
}

function findGitNexusDir(startDir) {
  let dir = startDir || process.cwd();
  for (let i = 0; i < 5; i++) {
    const candidate = path.join(dir, '.gitnexus');
    if (fs.existsSync(candidate)) return candidate;
    const parent = path.dirname(dir);
    if (parent === dir) break;
    dir = parent;
  }
  return null;
}

function extractPattern(toolName, toolInput) {
  if (toolName === 'Grep') return toolInput.pattern || null;

  if (toolName === 'Glob') {
    const raw = toolInput.pattern || '';
    const match = raw.match(/[*\/]([a-zA-Z][a-zA-Z0-9_-]{2,})/);
    return match ? match[1] : null;
  }

  if (toolName === 'Bash') {
    const cmd = toolInput.command || '';
    if (!/\brg\b|\bgrep\b/.test(cmd)) return null;
    const tokens = cmd.split(/\s+/);
    let foundCmd = false, skipNext = false;
    const flagsWithValues = new Set(['-e','-f','-m','-A','-B','-C','-g','--glob','-t','--type','--include','--exclude']);
    for (const token of tokens) {
      if (skipNext) { skipNext = false; continue; }
      if (!foundCmd) { if (/\brg$|\bgrep$/.test(token)) foundCmd = true; continue; }
      if (token.startsWith('-')) { if (flagsWithValues.has(token)) skipNext = true; continue; }
      const cleaned = token.replace(/['"]/g, '');
      return cleaned.length >= 3 ? cleaned : null;
    }
  }
  return null;
}

function runGitNexusCli(args, cwd, timeout) {
  // Prefer globally installed binary; no npx -y auto-install
  try {
    const which = spawnSync('which', ['gitnexus'], { encoding: 'utf-8', timeout: 3000, stdio: ['pipe','pipe','pipe'] });
    if (which.status === 0) {
      return spawnSync('gitnexus', args, { encoding: 'utf-8', timeout, cwd, stdio: ['pipe','pipe','pipe'] });
    }
  } catch { /* not on PATH */ }

  // npx fallback (no -y flag to avoid auto-install; uses cached version only)
  return spawnSync('npx', ['gitnexus', ...args], { encoding: 'utf-8', timeout: timeout + 5000, cwd, stdio: ['pipe','pipe','pipe'] });
}

function sendHookResponse(hookEventName, message) {
  console.log(JSON.stringify({ hookSpecificOutput: { hookEventName, additionalContext: message } }));
}

function handlePreToolUse(input) {
  const cwd = input.cwd || process.cwd();
  if (!path.isAbsolute(cwd) || !findGitNexusDir(cwd)) return;

  const toolName = input.tool_name || '';
  if (!['Grep','Glob','Bash'].includes(toolName)) return;

  const pattern = extractPattern(toolName, input.tool_input || {});
  if (!pattern || pattern.length < 3) return;

  try {
    const child = runGitNexusCli(['augment', '--', pattern], cwd, 7000);
    const result = child.status === 0 ? (child.stderr || '').trim() : '';
    if (result) sendHookResponse('PreToolUse', result);
  } catch { /* graceful failure */ }
}

function handlePostToolUse(input) {
  if ((input.tool_name || '') !== 'Bash') return;
  const command = (input.tool_input || {}).command || '';
  if (!/\bgit\s+(commit|merge|rebase|cherry-pick|pull)(\s|$)/.test(command)) return;
  if ((input.tool_output || {}).exit_code !== undefined && input.tool_output.exit_code !== 0) return;

  const cwd = input.cwd || process.cwd();
  if (!path.isAbsolute(cwd)) return;
  const gitNexusDir = findGitNexusDir(cwd);
  if (!gitNexusDir) return;

  let currentHead = '';
  try {
    currentHead = spawnSync('git', ['rev-parse', 'HEAD'], { encoding: 'utf-8', timeout: 3000, cwd, stdio: ['pipe','pipe','pipe'] }).stdout.trim();
  } catch { return; }

  let lastCommit = '', hadEmbeddings = false;
  try {
    const meta = JSON.parse(fs.readFileSync(path.join(gitNexusDir, 'meta.json'), 'utf-8'));
    lastCommit = meta.lastCommit || '';
    hadEmbeddings = (meta.stats && meta.stats.embeddings > 0);
  } catch { /* no meta */ }

  if (currentHead && currentHead === lastCommit) return;

  const analyzeCmd = `gitnexus analyze${hadEmbeddings ? ' --embeddings' : ''}`;
  sendHookResponse('PostToolUse',
    `GitNexus index is stale (last indexed: ${lastCommit ? lastCommit.slice(0,7) : 'never'}). ` +
    `Run \`${analyzeCmd}\` to update the knowledge graph.`
  );
}

const handlers = { PreToolUse: handlePreToolUse, PostToolUse: handlePostToolUse };

try {
  const input = readInput();
  const handler = handlers[input.hook_event_name || ''];
  if (handler) handler(input);
} catch (err) {
  if (process.env.GITNEXUS_DEBUG) console.error('GitNexus hook error:', (err.message || '').slice(0, 200));
}
