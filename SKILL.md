---
name: claude-code-times
description: Shows per-prompt timing statistics for Claude Code sessions — when Enter was pressed, when the first response byte arrived, streaming stalls, connection retries, and elapsed durations. Reads from ~/.claude/history.jsonl and ~/.claude/telemetry/. Use when the user runs /claude-code-times or asks about Claude Code response times, session timing, or how long Claude took to respond.
---

# Claude Code Times

Show per-prompt timing statistics for Claude Code sessions across all projects.

## What to do

Run the script using the Bash tool. Do not modify the output — print it as-is.

The script lives alongside this skill file. The base directory is shown in the skill header — use it to build the path:

```
python3 <base_dir>/timing.py [args]
```

For example, with no args (past 24h):

```
python3 ~/.claude/skills/claude-code-times/timing.py
```

## Data sources

| Signal | Source | Availability |
|--------|--------|-------------|
| (a) Enter pressed | `~/.claude/history.jsonl` → `timestamp` | Always |
| → Query dispatched | `tengu_api_query` event | Only slow/failed requests |
| (b) First byte | `tengu_api_slow_first_byte` → `elapsed_ms` + query ts | Only when first byte >30s |
| → Streaming stall | `tengu_spinner_stalled_ui` → `time_since_last_token_ms` | Only during stalled streams |
| → Connection retry | `tengu_api_retry` → `error`, `attempt_duration_ms` | Only on network failures |
| (c) Last byte | Not stored locally | Never available |

Telemetry is only written for slow or failed requests. Fast successful responses show (a) only.

## Usage

- `/claude-code-times` — past 24 hours (default)
- `/claude-code-times 48` — past 48 hours
- `/claude-code-times all` — full history
