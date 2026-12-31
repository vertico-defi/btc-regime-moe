"""Audit logged start-limit invocations at the fixed cutoff without calling recovery.run."""
from collections import Counter
import json
from pathlib import Path
import sys


def incident_counts(integration, journal_rows, start, end):
    sys.path.insert(0,str(integration/'recovery'))
    from recover import assess_incident, GUARD_PREFIX, c
    denials = {}
    for row in journal_rows:
        if (row.get('_COMM')=='systemd' and row.get('USER_UNIT')==c.UNIT and
            row['MESSAGE']==c.UNIT+': Start request repeated too quickly.' and
            start<=int(row['__REALTIME_TIMESTAMP'])//1000<end):
            denials.setdefault((row['_BOOT_ID'],row['USER_INVOCATION_ID']),[]).append(row)
    verdicts,guards=Counter(),Counter()
    for (boot,inv), notices in denials.items():
        rows=[r for r in journal_rows if r['_BOOT_ID']==boot]
        stamp=max(int(r['__MONOTONIC_TIMESTAMP']) for r in notices)
        relevant=[r for r in rows if int(r['__MONOTONIC_TIMESTAMP'])<=stamp]
        verdicts[assess_incident(relevant,inv,stamp+3600000000).reason]+=1
        guards[sum(r.get('_SYSTEMD_USER_UNIT')==c.UNIT and r.get('_SYSTEMD_INVOCATION_ID')==inv
                   and r['MESSAGE'].startswith(GUARD_PREFIX) for r in relevant)]+=1
    return dict(denial_notices=sum(map(len,denials.values())),distinct_boot_invocations=len(denials),
                outcome_at_hypothetical_cooldown_expiry=dict(verdicts),guard_lines_per_invocation=dict(guards))


if __name__=='__main__':
    base,log,ledger=map(Path,sys.argv[1:])
    minutes=[json.loads(line)['t'] for line in ledger.read_text().splitlines()]
    result=incident_counts(base.resolve(),list(map(json.loads,log.read_text().splitlines())),min(minutes),max(minutes)+60000)
    print(json.dumps(result,indent=2))
