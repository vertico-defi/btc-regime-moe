"""Fresh read-only materialized reconstruction proofs. Never opens a cache for writing."""
from pathlib import Path
import sys,tempfile,time,shutil,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
import group2 as g
sys.path[:0]=[str(g.FIVE/'src'),str(g.BASE/'recorder_recovery_20261230T202604Z')]
from host_health import Health,Watch
from five_pilot_plan import evaluate
def main():
    g.os.umask(0o077)
    p=evaluate();g.require(all(p['checks'].values()),'production prerequisites')
    minimum=max(32914573422,p['required_free_bytes'])+256*g.MIB
    watch=Watch(Health(g.ROOT,minimum),g.HERE/'private'/f'proof-health-{time.time_ns()}.jsonl')
    try:
        with (g.HERE/'private'/f'proofs-{time.time_ns()}.jsonl').open('x') as out:
            for r in sorted(g.inventory().values(),key=lambda x:x['monthly_bytes']):
                watch.check();raw=Path(r['source']);month=r['month']
                try:
                    g.require(shutil.disk_usage(g.ROOT).free>=minimum+r['monthly_allocated_bytes']+2*g.MIB,'insufficient protected space for full preview')
                    raw_hash,signature=g.verify_stream(raw,watch.check)
                    meta=json.loads((g.CACHE/(month+'.tape.json')).read_bytes())
                    g.require(raw_hash==r['source_sha256']==meta['sha256'] and meta['bytes']==r['monthly_bytes'],'source mismatch')
                    with tempfile.TemporaryFile(dir=g.HERE/'private') as preview:
                        days=g.rebuild(r,preview,watch.check);preview.seek(0)
                        target,identity=g.verify_stream(Path(r['monthly_path']),watch.check,preview)
                    g.require(target==r['monthly_sha256'] and g.regular(raw)==signature,'identity changed')
                    rec=dict(month=month,passed=True,days=days,identity=identity,source_sha256=raw_hash,preview_and_monthly_sha256=target)
                except (ValueError,OSError) as exc:rec=dict(month=month,passed=False,reason=str(exc))
                print(json.dumps(rec),file=out,flush=True);g.os.fsync(out.fileno())
                print(month,rec['passed'],rec.get('reason',''),flush=True)
    finally:watch.close()
if __name__=='__main__':main()
