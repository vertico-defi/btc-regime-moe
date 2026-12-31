"""Measure shadow allocation, production storage, operating runway and resource history."""
from collections import Counter
import json,sys
from pathlib import Path
from datetime import datetime,timezone

def read(path):return json.loads(path.read_bytes())
def at(ms):return datetime.fromtimestamp(ms/1000,timezone.utc).isoformat(timespec='milliseconds')
def totals(folder,allocated):
    return sum(allocated(p) for p in (folder,*folder.rglob('*')) if p.exists())
def growth(byte_count,seconds,remaining):
    rate=byte_count*86400/seconds
    return dict(observed_change_bytes=byte_count,elapsed_hours=seconds/3600,bytes_per_day=rate,
                days_until_operating_minimum=remaining/rate if rate>0 else None)
def main(work):
    sys.path.insert(0,str(work))
    from storage import g,sample,allocated
    from storage_review import nearest_previous
    private=work/'private'
    shadow=private/'shadow-public'
    resources=[json.loads(line) for line in next(private.glob('shadow-public-health-*.jsonl')).read_bytes().splitlines() if line]
    start=resources[0]
    end=resources[-1]
    now=sample()
    pre=read(max((p for p in private.glob('production-*.json') if read(p)['end']<read(shadow/'run.json')['start']),key=lambda p:p.name))
    auth=read(sorted(private.glob('production-*.json'))[-1])
    required=auth['required']
    budget=256*1024**2
    headroom=now['free_bytes']-required
    t=now['utc_ns']//1000000
    with (g/'operational_health.jsonl').open('rb') as f:
        recent=nearest_previous(f,t)
        day=nearest_previous(f,recent['utc_ms']-86400000)
    measured=growth(day['sample']['free_bytes']-recent['sample']['free_bytes'],(recent['utc_ms']-day['utc_ms'])/1000,headroom)
    persistent=growth(auth['journal_main_growth']+auth['health_log_growth_bytes'],(auth['end']-auth['start'])/1000,headroom)
    frame=auth['host']['frames'][-1]
    result=dict(sampled=at(t),capacity_free=now['free_bytes'],production_operating_requirement=required,
        production_headroom=headroom,disposable_threshold=required+budget,headroom_above_disposable_threshold=headroom-budget,
        workspace_budget=budget,workspace_allocated=now['trial_bytes'],workspace_remaining=budget-now['trial_bytes'],
        shadow_directory_allocated=totals(shadow,allocated),shadow_files_allocated={p.name:allocated(p) for p in shadow.iterdir() if p.is_file()},
        live_watch_first=at(start['utc_ms']),live_watch_last=at(end['utc_ms']),live_watch_samples=len(resources),
        free_at_first_watch=start['free'],free_at_last_watch=end['free'],minimum_free=min(r['free'] for r in resources),
        memory_available_min_kib=min(r['mem_kib'] for r in resources),
        memory_psi_max=[max(r['memory_psi'][i] for r in resources) for i in range(2)],
        io_psi_max=[max(r['io_psi'][i] for r in resources) for i in range(2)],
        swap_delta=[end['swap'][i]-start['swap'][i] for i in range(2)],
        missed_counter_delta=end['production_missed']-start['production_missed'],
        alerts=dict(Counter(x for r in resources for x in r['alerts'])),whole_fs=measured,
        whole_fs_first=at(day['utc_ms']),whole_fs_last=at(recent['utc_ms']),production_persistent=persistent,
        production_sample=at(auth['end']),production_last_slot=at(frame['slot']),production_last_exchange=at(frame['exchange']) if frame['exchange'] else None,production_quote_age_ms=frame['age_ms'],
        production_same_writer=all(auth[k]==pre[k] for k in ('worker','parent','invocation','writer_start_ticks')),
        production_same_receiver=auth['receiver']['invocation']==pre['receiver']['invocation'],
        production_enrollment_preserved=pre['host']['frames'][-1]['t0']==frame['t0'] and frame['accounts']==5,
        production_last_decision_utc=at(auth['last_decision']) if auth['last_decision'] else None,
        active_pids=dict(parent=auth['parent'],worker=auth['worker'],receiver=auth['receiver']['pid']))
    (private/'public-review/host-finish.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:result[k] for k in ('sampled','workspace_allocated','shadow_directory_allocated','capacity_free','whole_fs','production_same_writer')}))
if __name__=='__main__':main(Path(sys.argv[1]).resolve())
