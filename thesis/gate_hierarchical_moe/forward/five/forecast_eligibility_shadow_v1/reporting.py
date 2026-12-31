"""Write the post-recovery census, grouped minute disposition and storage runway."""
from pathlib import Path
from collections import Counter
import csv,datetime as dt,json,sqlite3,sys,zlib
from contextlib import closing
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import HERE,BASE,PRIOR,ROOT,require,sha
from census import assess,inventory,utc
def time_of_day(stamp):return stamp.partition('T')[2].partition('+')[0]
def main():
    status,prod=assess();storage=inventory(prod);private=HERE/'private'
    cutoff=prod['end'];out=private/f'final-census-{cutoff}.json'
    out.write_text(json.dumps(dict(production=status,storage=storage),indent=2)+'\n')
    minuteledger=private/f'production-minutes-{cutoff}.csv'
    with minuteledger.open() as f:recent=list(csv.DictReader(f))[-3:]
    recent_timing=', '.join(row['finish_delay_ms'] or 'unavailable' for row in recent)
    labels=dict(cold_start='Initial feature warm-up',restart_warmup='Automatic restart, feature warm-up',between_writers='Between writers',
            timely_permitted='Timely, entries permitted',swapping_guard_draining='Timely, entries vetoed',invalid_or_missing_quote_in_lookback='Invalid quote inside strict lookback')
    lines=['# Storage recovery and production availability · 31 December 2026','',
           f"**All 36 authorized caches were removed, and the offline forecast comparison qualified for separate approval.** Production committed {status['timely']} timely simultaneous five-policy decisions out of {status['scheduled']} scheduled minutes ({100*status['availability']:.2f}%) from the instrumentation exchange at {time_of_day(status['deployment'])} through the committed cutoff at {time_of_day(status['asof'])} UTC. One timely batch completed under an entry veto. The census includes each UTC minute after the exchange through the closed read cutoff.",'',
           '## Production minute disposition','',
           '| First UTC minute | Last UTC minute | Count | Observed disposition |','|---|---|---:|---|']
    for r in status['ranges']:
        lines.append(f"| {time_of_day(r['first'])[:5]} | {time_of_day(r['last'])[:5]} | {r['minutes']} | {labels.get(r['reason'],r['reason'])} |")
    lines+=['','The ranges partition the entire schedule. The local CSV contains the policy count, actual finish delay and risk permission separately for each origin. A warm-up or a between-writer minute is counted once even when several earlier incidents could have prevented eligibility.','',
            '## Interruptions and recovery','',
            'At startup, 14 recorded slots lacked a valid book. At 11:18:21.700–11:18:24.600 UTC, 30 consecutive observations lacked a valid book. A public reader ValueError triggered a reconnect at 11:18:22.335 and it resubscribed at 11:18:24.357. The resource samples bracketing the reconnect showed no alerts. The exact offending message was unavailable. The 30 missed origins from 11:19 through 11:48 follow directly from the frozen 18,001-slot lookback.','',
            '| Guard trigger UTC | Swap-in / out | Available RAM | Memory PSI some/full | I/O PSI some/full | Final clean slot UTC | Successor first slot UTC |','|---|---:|---:|---|---|---|']
    for i,r in enumerate(status['drains']):
        s=prod['sessions'][i];n=prod['sessions'][i+1] if i+1<len(prod['sessions']) else None
        lines.append(f"| {time_of_day(r['utc'])} | {r['delta'][0]//1024} / {r['delta'][1]//1024} KiB | {r['available_kib']/1024**2:.2f} GiB | {r['memory_psi'][0]:.2f}/{r['memory_psi'][1]:.2f} | {r['io_psi'][0]:.2f}/{r['io_psi'][1]:.2f} | {time_of_day(utc(s[1])) if s[1] else 'open'} | {time_of_day(utc(n[0])) if n else 'pending'} |")
    lines+=['',f"The receiver records authenticate {len(status['drains'])} strict swap-triggered drains. Systemd scheduled {sum('Scheduled restart job' in s for s in prod['service_messages'])} automatic service restarts. The recovery timer completed {status['recovery_timer_completions']} polls over the census. The systemd service restart path performed these recoveries. Each closed writer left a clean checkpoint. The inter-session gaps can span a scheduled origin even though there were zero omitted grid slots inside the recorded writer sessions. Fresh subscriptions after restart each began with missing books. Per-process attribution for the swap I/O is unavailable. The three triggering samples preceded the start of the destructive cleanup pass. One disposable preview stopped at a production heartbeat alert and later completed under healthy checks.",'',
            f"The last five-policy decision at the cutoff was {time_of_day(status['last_timely'])} UTC. The latest authenticated sample measured a quote age of {status['quote_age_ms']} ms. The same five production accounts retain their enrollment. The finish delays at the final three origins were {recent_timing} ms, in chronological order. Production controls were read only.",'',
            '## Reclaimed space and runway','',
            f"The deletion receipts identify {storage['allocated_removed']:,} allocated bytes removed ({storage['allocated_removed']/2**30:.3f} GiB), with a filesystem increase of {storage['measured_net']:,} bytes ({storage['measured_net']/2**30:.3f} GiB) during the operation. Independent per-file previews matched all 36 originals. All {storage['retained_days']:,} named daily arrays and the retained dependency identities were checked again after removal. A post-removal restore of 71,969,040 bytes matched the original hash with the original cache path absent.",'',
            f"At {time_of_day(storage['asof'])} UTC the filesystem had {storage['available']:,} bytes available and {storage['headroom']:,} bytes ({storage['headroom']/2**30:.2f} GiB) above the {storage['required']:,}-byte operating requirement. Adjusting the trailing 24-hour filesystem change for the known released allocation gives {storage['gross_fs_rate_adjusted_for_known_reclaim']/1e6:.1f} MB/day and **{storage['adjusted_fs_runway_days']:.1f} days of estimated runway**. The pre-cleanup 24-hour draw independently implies {storage['precleanup_fs_runway_days']:.1f} days at current headroom. The production main journal and health log alone imply {storage['production_only_runway_days']:.1f} days. Shared-host demand varies. These are projections to the operating threshold.",'',
            '## Next decision','',
            f"The connected E branch reproduced all 89 eligible five-policy forecasts and REG posteriors on the accepted public interval. The synthetic interior-gap fixture added 30 forecast-eligible minutes. The real interval added zero. The prospective 24-hour result remains unknown. Approve only the isolated comparison and its proposed separate storage allocation if desired. Sealed proposal SHA-256 `{sha(HERE/'proposal.json')}`. [Qualification results](QUALIFICATION.md) · [Experiment scope](PROPOSAL.md) · [Exact execution commands](EXECUTION.md) · [Restoration procedure](../group2_storage_recovery_v1/RESTORATION.md)"]
    (HERE/'REPORT.md').write_text('\n'.join(lines)+'\n')
    aggregate={k:v for k,v in status.items() if k!='production_identities'}
    (HERE/'availability-and-storage.json').write_text(json.dumps(dict(production=aggregate,storage=storage),indent=2)+'\n')
    print(json.dumps(dict(sample=prod['end'],timely=status['timely'],scheduled=status['scheduled'],headroom=storage['headroom'],days=storage['adjusted_fs_runway_days'],pids=status['production_identities'])))
if __name__=='__main__':main()
