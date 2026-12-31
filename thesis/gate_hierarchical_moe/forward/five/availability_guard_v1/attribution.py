"""Join fixed UTC minute classifications to journaled systemd denials and recovery messages."""
from collections import Counter
import json
from pathlib import Path
import sys

MINUTE = 60000


def breakdown(minutes, events):
    unit = 'gate-five-local.service'
    recovery = 'gate-five-recovery.service'
    denials = {}
    starts = []
    unmatched = []
    for row in events:
        t = int(row['__REALTIME_TIMESTAMP']) // 1000
        message = row['MESSAGE']
        if row.get('_COMM') == 'systemd' and row.get('USER_UNIT') == unit:
            if message == unit + ': Start request repeated too quickly.':
                denials.setdefault(row['USER_INVOCATION_ID'], []).append(t)
            if message.startswith('Started '):
                starts.append(t)
        if row.get('_SYSTEMD_USER_UNIT') == recovery and message.endswith(' incident evidence unmatched'):
            unmatched.append((t,message.split('[')[1].split(']')[0]))
    intervals = []
    for inv, times in denials.items():
        begin = min(times)
        until = min((s for s in starts if s > begin), default=minutes[-1]['t']+MINUTE)
        intervals.append((begin, until, max(times)+3600000, inv))
    out = Counter()
    gaps = Counter()
    for row in minutes:
        if row['category'] == 'broken_observation_window':
            flags = row['omitted_in_window'], row['invalid_in_window']
            gaps[{(True,True):'both',(True,False):'omitted_only',(False,True):'invalid_only'}[flags]] += 1
        if row['category'] != 'between_sessions':
            continue
        t = row['t']
        windows = [v for v in intervals if v[0] <= t < v[1]]
        if not windows:
            out['outside_recorded_start_limit'] += 1
            continue
        begin, until, cooldown_end, inv = max(windows)
        if any(begin<=s<=t and ident==inv for s,ident in unmatched):
            out['unmatched_recovery_evidence'] += 1
        elif t < cooldown_end:
            out['in_one_hour_cooldown'] += 1
        else:
            out['after_cooldown_before_start'] += 1
    return dict(between_sessions=dict(out), broken_window=dict(gaps),
                interpretation='Unmatched classification takes precedence once observed. These counts describe the state at a UTC minute boundary.')


if __name__ == '__main__':
    with Path(sys.argv[1]).open() as f, Path(sys.argv[2]).open() as g:
        print(json.dumps(breakdown([json.loads(l) for l in f], map(json.loads,g)),indent=2))
