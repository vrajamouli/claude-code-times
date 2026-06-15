import json, base64, os, sys
from datetime import datetime, timedelta, timezone
from collections import defaultdict

HISTORY = os.path.expanduser('~/.claude/history.jsonl')
TELEMETRY_DIR = os.path.expanduser('~/.claude/telemetry')
CORR_WINDOW_MS = 300_000  # 5-min max window per prompt

args = sys.argv[1:] if len(sys.argv) > 1 else []
if args and args[0] == 'all':
    cutoff_ms = 0
    window_label = 'all time'
else:
    hours = int(args[0]) if args else 24
    cutoff_ms = (datetime.now(timezone.utc) - timedelta(hours=hours)).timestamp() * 1000
    window_label = f'past {hours}h'

if not os.path.exists(HISTORY):
    print('No history file found at ~/.claude/history.jsonl')
    sys.exit(0)

entries = []
with open(HISTORY) as f:
    for line in f:
        line = line.strip()
        if not line:
            continue
        try:
            e = json.loads(line)
            if e.get('timestamp', 0) >= cutoff_ms:
                entries.append(e)
        except:
            pass

by_session = defaultdict(list)
for e in sorted(entries, key=lambda x: x['timestamp']):
    by_session[e.get('sessionId', 'unknown')].append(e)

telemetry_by_session = defaultdict(list)
if os.path.isdir(TELEMETRY_DIR):
    for fname in sorted(os.listdir(TELEMETRY_DIR)):
        fpath = os.path.join(TELEMETRY_DIR, fname)
        try:
            with open(fpath) as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        ev = json.loads(line)
                        ed = ev.get('event_data', {})
                        name = ed.get('event_name', '')
                        sid = ed.get('session_id', '')
                        ts_str = ed.get('client_timestamp', '')
                        meta_raw = ed.get('additional_metadata', {})
                        if isinstance(meta_raw, str):
                            try:
                                meta = json.loads(base64.b64decode(meta_raw).decode())
                            except:
                                meta = {}
                        else:
                            meta = meta_raw
                        ts_ms = 0
                        if ts_str:
                            try:
                                ts_ms = datetime.fromisoformat(
                                    ts_str.replace('Z', '+00:00')
                                ).timestamp() * 1000
                            except:
                                pass
                        if name and sid:
                            telemetry_by_session[sid].append(
                                {'name': name, 'ts_ms': ts_ms, 'meta': meta}
                            )
                    except:
                        pass
        except:
            pass


def fmt_ts(ms):
    return datetime.fromtimestamp(ms / 1000, tz=timezone.utc).astimezone().strftime(
        '%Y-%m-%d %H:%M:%S %Z'
    )


def fmt_time(ms):
    return datetime.fromtimestamp(ms / 1000, tz=timezone.utc).astimezone().strftime('%H:%M:%S')


def fmt_dur(ms):
    if ms < 0:
        return '-' + fmt_dur(-ms)
    if ms < 1000:
        return f'{ms:.0f}ms'
    if ms < 60_000:
        return f'{ms / 1000:.1f}s'
    m = int(ms // 60_000)
    s = (ms % 60_000) / 1000
    return f'{m}m {s:.0f}s'


def first_match(events, name, lo, hi):
    for ev in sorted(events, key=lambda x: x['ts_ms']):
        if ev['name'] == name and lo <= ev['ts_ms'] <= hi:
            return ev
    return None


def all_matches(events, name, lo, hi):
    return sorted(
        [e for e in events if e['name'] == name and lo <= e['ts_ms'] <= hi],
        key=lambda x: x['ts_ms'],
    )


W = 72
PAD = W - 22
bar = '═' * W
dash = '─' * W
print('╔' + bar + '╗')
print('║  Claude Code Timing — ' + window_label.ljust(PAD) + '║')
print('╚' + bar + '╝')

total = sum(len(v) for v in by_session.values())
print(f'\n{len(by_session)} session(s), {total} prompt(s)\n')

for sid, prompts in by_session.items():
    project = (prompts[0].get('project') or '').split('/')[-1] or 'unknown'
    tevents = telemetry_by_session.get(sid, [])

    print('┌─ Session ' + sid[:8] + '  │  ' + project)
    print('│')

    for i, prompt in enumerate(prompts):
        a_ms = prompt['timestamp']
        next_ms = prompts[i + 1]['timestamp'] if i + 1 < len(prompts) else a_ms + CORR_WINDOW_MS
        hi = min(a_ms + CORR_WINDOW_MS, next_ms)

        raw = prompt.get('display') or ''
        label = raw[:65] + ('…' if len(raw) > 65 else '')
        print('│  [' + str(i + 1) + '] "' + label + '"')
        print('│      (a) Enter:      ' + fmt_ts(a_ms))

        q = first_match(tevents, 'tengu_api_query', a_ms, a_ms + 3_000)
        sfb = first_match(tevents, 'tengu_api_slow_first_byte', a_ms, hi)
        stalls = all_matches(tevents, 'tengu_spinner_stalled_ui', a_ms, hi)
        retries = all_matches(tevents, 'tengu_api_retry', a_ms, hi)

        if not (q or sfb or stalls or retries):
            print('│')
            continue

        if q:
            print('│      → Query sent:   ' + fmt_time(q['ts_ms']) + '  (+' + fmt_dur(q['ts_ms'] - a_ms) + ')')

        if sfb:
            elapsed = sfb['meta'].get('elapsed_ms', 0)
            ref_ms = q['ts_ms'] if q else a_ms
            b_ms = ref_ms + elapsed
            print('│      (b) 1st byte:   ' + fmt_time(b_ms) + '  (+' + fmt_dur(b_ms - a_ms) + ' from Enter) ⚠ slow')

        for stall in stalls:
            since = stall['meta'].get('time_since_last_token_ms', 0)
            print(
                '│      → Stall:        ' + fmt_time(stall['ts_ms'])
                + '  (+' + fmt_dur(stall['ts_ms'] - a_ms) + ' from Enter,'
                + ' ' + fmt_dur(since) + ' since last token)'
            )

        for r in retries:
            err = r['meta'].get('error', 'unknown')
            dur = r['meta'].get('attempt_duration_ms', 0)
            print('│      ⚠  Retry:       ' + fmt_time(r['ts_ms']) + '  (after ' + fmt_dur(dur) + ' — "' + err + '")')

        print('│      (c) Last byte:  n/a  (not stored locally)')
        print('│')

    print('└' + dash)
    print()

print('Notes:')
print('  Telemetry is only written for slow (>30s) or failed requests.')
print('  (b) available only when first byte took >30s.')
print('  → Stall fires when no token arrives for an extended period during streaming.')
print('  (c) is never stored in any local Claude Code file.')
