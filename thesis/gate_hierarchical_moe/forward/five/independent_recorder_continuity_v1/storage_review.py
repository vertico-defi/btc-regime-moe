"""Measure journal growth, operational log growth and whole-filesystem consumption independently."""
from pathlib import Path
import json,time,os
import sys
out=Path(__file__).resolve().parent
sys.path.insert(0,str(out))
from storage import sample,g,allocated
from datetime import datetime,timezone
def data(path):return json.loads(path.read_bytes())
def at(ms):return datetime.fromtimestamp(ms/1000,timezone.utc).isoformat(timespec='milliseconds')
def nearest_previous(f,target):
    # The timestamped operational samples are appended in wall time. Seek to a bracketing line.
    f.seek(0,2);size=f.tell();lo,hi=0,size
    while hi-lo>65536:
        mid=(lo+hi)//2;f.seek(mid);f.readline();pos=f.tell();line=f.readline()
        if not line or json.loads(line)['utc_ms']>target:hi=mid
        else:lo=mid
    f.seek(lo)
    if lo:f.readline()
    prior=None
    for line in f:
        if not line.endswith(b'\n'):break
        row=json.loads(line)
        if row['utc_ms']>target:break
        prior=row
    return prior
def main():
    report=data(sorted((out/'private').glob('production-*'))[-1])
    end=report['end']
    start=report['start']
    now=sample()
    (out/'private'/('storage-'+str(now['utc_ns'])+'.json')).write_text(json.dumps(now))
    h=now['free_bytes']-report['required']
    with (g/'operational_health.jsonl').open('rb') as f:
        hourly=[]
        for i in range(25):
            r=nearest_previous(f,end-(24-i)*3600000)
            if r:hourly.append([r['utc_ms'],r['sample']['free_bytes']])
    def estimate(bytes_,ms):
        rate=bytes_/(ms/86400000)
        return dict(bytes=bytes_,hours=ms/3600000,bytes_per_day=rate,days_above_requirement=h/rate if rate>0 else None)
    a,b=hourly[0],hourly[-1]
    durable=report['journal_main_growth']+report['health_log_growth_bytes']
    initial=data(out/'private/storage-start.json')
    # Both samples use allocated blocks, including the WAL/SHM at both ends.
    allocation_change=sum(now['allocated'].values())-sum(initial['allocated'].values())
    result=dict(asof=at(now['utc_ns']/1e6),capacity_free=now['free_bytes'],required=report['required'],headroom=h,
        enrolled_since_switch=estimate(durable,end-start),
        enrolled_short_allocated=estimate(allocation_change,(now['utc_ns']-initial['utc_ns'])/1e6),
        filesystem_recent=estimate(a[1]-b[1],b[0]-a[0]),first_fs_sample=at(a[0]),last_fs_sample=at(b[0]),
        hourly_samples=len(hourly),window_low_bytes=min(r[1] for r in hourly),window_high_bytes=max(r[1] for r in hourly),
        from_switch_main_file_change=report['journal_main_growth'],from_switch_health_appends=report['health_log_growth_bytes'],
        qualification_allocated_bytes=now['trial_bytes'],wal_allocated=now['allocated']['paper.sqlite3-wal'],
        shm_allocated=now['allocated']['paper.sqlite3-shm'])
    print(json.dumps(result,indent=2))
    (out/'storage.json').write_text(json.dumps(result,indent=2)+'\n')
if __name__=='__main__':main()
