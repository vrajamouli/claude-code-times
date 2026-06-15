# claude-code-times

A [Claude Code](https://claude.ai/code) skill that shows per-prompt timing statistics for your sessions — when you pressed Enter, when the first response byte arrived, streaming stalls, and connection retries.

## Installation

Clone this repo directly into your Claude Code skills directory:

```bash
git clone https://github.com/YOUR_USERNAME/claude-code-times ~/.claude/skills/claude-code-times
```

Restart Claude Code (or start a new session) to pick up the skill.

## Usage

In any Claude Code session, run:

```
/claude-code-times          # past 24 hours (default)
/claude-code-times 48       # past 48 hours
/claude-code-times all      # full history
```

## Example output

```
╔════════════════════════════════════════════════════════════════════════╗
║  Claude Code Timing — past 24h                                         ║
╚════════════════════════════════════════════════════════════════════════╝

2 session(s), 5 prompt(s)

┌─ Session cbf61005  │  my-project
│
│  [1] "Stop the app"
│      (a) Enter:      2026-06-10 11:12:34 IST
│      → Query sent:   11:12:34  (+173ms)
│      (b) 1st byte:   11:13:04  (+30.2s from Enter) ⚠ slow
│      → Stall:        11:13:19  (+45.1s from Enter, 45.1s since last token)
│      ⚠  Retry:       11:13:23  (after 49.0s — "Connection error.")
│      (c) Last byte:  n/a  (not stored locally)
│
│  [2] "What is running in the shell?"
│      (a) Enter:      2026-06-10 11:14:13 IST
│
└────────────────────────────────────────────────────────────────────────
```

## What it shows

Each session lists its prompts with available timing signals:

| Signal | When available |
|--------|----------------|
| (a) Enter pressed | Always — every prompt |
| → Query dispatched | Only slow/failed requests |
| (b) First byte received | Only when first byte took >30s |
| → Streaming stall | Only during stalled streams |
| → Connection retry | Only on network failures |
| (c) Last byte | Never — not stored by Claude Code |

Claude Code only writes telemetry for slow or failed requests. Fast successful responses show **(a) only** — that's expected, not missing data.

## Requirements

- [Claude Code](https://claude.ai/code) with skills support
- Python 3.6+

## Data sources

Reads two local files written by Claude Code:

- `~/.claude/history.jsonl` — prompt history with timestamps
- `~/.claude/telemetry/` — slow/failed request telemetry events

No data leaves your machine.

## How Claude Code skills work

Skills are Markdown files that Claude Code loads as instructions. When you type `/claude-code-times`, Claude Code reads `SKILL.md` from this directory and follows its instructions — in this case, running `timing.py` via the Bash tool and printing the output.

To learn more about building your own skills, see the [Claude Code documentation](https://docs.anthropic.com/en/docs/claude-code/skills).
