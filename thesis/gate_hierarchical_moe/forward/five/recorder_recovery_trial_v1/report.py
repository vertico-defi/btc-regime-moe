"""Generate the report from measured aggregates, including interrupted arms."""
from datetime import datetime,timezone
def utc(ms):return datetime.fromtimestamp(ms/1000,timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')
def render(res,tests,health):
    out=['# Independent recorder recovery trial','',f"**{res['assessment']}.**",'']
    for n in ('D','A'):
        a=res.get(n,{})
        out.append(f"**{n}** · {a.get('status','unavailable')}.")
        if 'utc_start_ms' in a:
            out.append(f"Started {utc(a['utc_start_ms'])}. Stopped {utc(a['utc_stop_ms'])}. "
                       f"Committed {a['committed_slots']:,} slots, with {a['valid_slots']:,} valid. "
                       f"Scored {a['eligible']} eligible batches, {a['timely']} timely over {a['scheduled_minutes_full']} scheduled minutes "
                       f"and {a['timely_post_warmup']} over {a['scheduled_minutes_post_warmup']} after warm-up. "
                       f"There were {a['late_batches']} late batches, {a['risk_vetoed']} risk vetoes, {a['signals']} accepted signals, "
                       f"{a['cancel_entries']} pending cancellations, {a['entries']} fills, {a['gap_exits']} gap exits and {a['open_positions_at_cutoff']} open positions.")
        out.append('')
    if res.get('paired'):
        p=res['paired']
        out.extend([f"The primary difference was **{res['D']['timely']-res['A']['timely']:+d} timely batches**. "
                    f"The paired table over all scheduled origins contained {p['full']['both_timely']} timely in both arms, "
                    f"{p['full']['only_D_timely']} only in D, {p['full']['only_A_timely']} only in A and {p['full']['neither_timely']} in neither.",''])
        for w in p['recovery_windows']:
            out.append(f"After the control reset at slot {w['reset_seq']}, the arms shared {w['common_minutes']} decisions, including a longest run of {w['max_consecutive']}. Maximum REG direction difference was {w['max_reg_abs']}. REG calls disagreed {w['reg_call_disagreements']} times.")
        out.append('')
    if tests.get('deadline'):
        out+=['## Deadline twins','','| Finish time | Nonzero calls | Prepared intents | Signals | Next-slot fills |','|---|---:|---:|---:|---:|']
        for k in ('on_time','cutoff','backlog','execution_crossing'):
            v=tests['deadline'][k]
            out.append(f"| {k} (+{v['finish_ms']} ms) | {v['raw_nonzero']} | {v['prepared_nonzero']} | {v['signals']} | {v['fills']} |")
        out+=['','All twins started from the same flat, warmed checkpoint with genuine frozen-model calls. Restart preceded the next execution slot. The crossing test advanced the clock between accounts in the same dispatch.','']
    if health:
        out.append(f"Final passive production panel at {utc(health['utc_ms'])}. Committed slot {utc(health['production_slot'])}, age {health['utc_ms']-health['production_slot']} ms, cumulative decisions {health['production_decisions']}, missed slots {health['production_missed']}, alerts {health['alerts']}.")
    out+=['','The fixture substituted a local synthetic message pipe, five fresh accounts, simplified panel content and simulated healthy risk inputs while the independent host monitor permitted execution. Both arms used the frozen models, original 18,001-slot warm-up, HMM transitions, account rules and WAL/FULL journal. One sequential pair on a deterministic input cannot estimate live feed loss, returns, production uptime or guard reliability.','',
          'Timing distributions, observation differences, per-pause measurements, recovery windows and verification checks are in [the aggregate measurements](results.json). Individual traces and journals remain private.']
    return '\n'.join(out)+'\n'
