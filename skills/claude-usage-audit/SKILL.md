---
name: claude-usage-audit
description: >-
  Use when asked to analyse Claude Code token usage or spend over a period, to re-measure after a cost change, or to find why Claude Code got slow: "analyse mon usage token", "combien j'ai consommé", "pourquoi je tape la limite", "c'est lent depuis 3 jours", "ça rame". Not for API pricing or model choice (claude-api).
---

# Claude usage audit

Five local scripts over `~/.claude/projects/**/*.jsonl` (main sessions and `subagents/`). Each API call is deduplicated on `(message.id, requestId)`; cost is the public API price per model, so on a subscription it reads as "API-equivalent", a proxy for plan quota.

## Run

```bash
python3 -I "${CLAUDE_SKILL_DIR}/scripts/usage.py" "<scratchpad>/usage.json"            # totals, daily, models, projects, sessions, cache rebuilds, tools, skills, agents
python3 -I "${CLAUDE_SKILL_DIR}/scripts/context_sources.py" "<scratchpad>/usage2.json" # Bash command families by output size, full vs partial Read, sdk entrypoints, idle gaps
python3 -I "${CLAUDE_SKILL_DIR}/scripts/cost_split.py"                         # cost by token type, cache-read tax above 200k / 300k context
python3 -I "${CLAUDE_SKILL_DIR}/scripts/history.py" "<scratchpad>/hist.json"            # weekly prompts, cost per prompt, slash commands, sessions, hour x weekday (default 90 days)
python3 -I "${CLAUDE_SKILL_DIR}/scripts/latency.py"                            # seconds per trivial Bash command and per model reply, by day, version, model (default 10 days)
```

Window: `AUDIT_DAYS=90` in the environment (default 30, 90 for `history.py`, 10 for `latency.py`). Transcripts only go back `cleanupPeriodDays` (set to 120 in settings; Claude Code defaults to 30), while `~/.claude/history.jsonl` keeps every prompt: beyond the retention, only prompt-level metrics are real. Mark weeks whose transcripts were partly deleted as partial, never as low-cost.

## Before quoting dollars

Prices live in one table, `PRICES` in `scripts/prices.py`. Check it against the `claude-api` skill first. A script that met a model missing from it prints a warning and exits 2: its totals undercount, so add the model and rerun before quoting a figure.

## When it got slow

Run `latency.py` first, find the day a number jumps, then list what changed that day (`git log` on the settings, hooks and skills, Claude Code version, model).

| What jumps | Where to look |
|---|---|
| `trivial` Bash (normally under 0.5 s) | Permission check or hooks: a PreToolUse hook that rewrites the command, a missing allow rule. Time each hook alone before blaming it |
| Model reply, with `out p50` up too | The model writes more: compare models or effort |
| Neither | A skill or subagent holding the session (`background: false`), a long wait in the foreground |

Times include any wait for a permission prompt, and today's row mixes before and after a fix: compare full days.

## What to look at, in order

| Signal | Field | Lever |
|---|---|---|
| Calls above 200k context | `ctx_cost`, `cost_split.py` tax | `autoCompactWindow` in settings, `/clear` per topic |
| Cold resumes (cache rebuilt after >1h idle) | `cache_miss` | `cold-resume-guard.sh` hook |
| Non-CLI entrypoints (`sdk-py`, `sdk-cli`) | `entry`, `sdk` in usage2 | a plugin or hook spawning Claude: pin its model (`SG_AGENTIC_MODEL` for security-guidance) |
| Biggest tool outputs | `tool_result_kchars`, `bash_fam`, `read` | targeted Read, capped command output |
| 1h vs 5m cache TTL | `w1h` vs the 5-60 min gap count in `gaps` | keep 1h while 5-60 min gaps x context x 1.25 exceeds the 0.75x premium on 1h writes |
| Subagent share and model | `main_sub`, `agents` | Sonnet for pattern work |

Session prompts in `top_sessions` are the user's own text: keep them out of anything shared.
