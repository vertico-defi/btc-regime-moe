"""Bound the temporary restore image when uncompressed materialization would exceed headroom."""
from pathlib import Path
import gzip,sys,tempfile,shutil,time,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
import group2 as g
sys.path[:0]=[str(g.FIVE/'src'),str(g.BASE/'recorder_recovery_20261230T202604Z')]
from host_health import Health,Watch
from five_pilot_plan import evaluate
def main(month):
    g.os.umask(0o077)
    r=g.inventory()[month];p=evaluate();g.require(all(p['checks'].values()),'operating prerequisites')
    minimum=max(32914573422,p['required_free_bytes'])+256*g.MIB
    w=Watch(Health(g.ROOT,minimum),g.HERE/'private'/f'bounded-health-{time.time_ns()}.jsonl')
    try:
        raw,raw_id=g.verify_stream(Path(r['source']),w.check)
        g.require(raw==r['source_sha256']==json.loads((g.CACHE/(month+'.tape.json')).read_bytes())['sha256'],'source binding')
        with tempfile.TemporaryFile(dir=g.HERE/'private') as image:
            def check():
                w.check()
                g.require(shutil.disk_usage(g.ROOT).free>=minimum+4*g.MIB and image.tell()<256*g.MIB,'compressed preview cap')
            with gzip.GzipFile(fileobj=image,mode='wb',compresslevel=1,mtime=0) as f:days=g.rebuild(r,f,check)
            image.flush();g.os.fsync(image.fileno());size=image.tell();image.seek(0)
            with gzip.GzipFile(fileobj=image,mode='rb') as f:actual,identity=g.verify_stream(Path(r['monthly_path']),w.check,f)
            g.require(actual==r['monthly_sha256'] and g.regular(Path(r['source']))==raw_id,'restored identity')
        dest=g.HERE/'private'/f'compressed-proof-{month}-{time.time_ns()}.json'
        dest.write_text(json.dumps(dict(month=month,passed=True,source_sha256=raw,preview_and_monthly_sha256=actual,days=days,identity=identity,compressed_bytes=size)))
        print(month,'byte-identical independent reconstruction',size)
    finally:w.close()
if __name__=='__main__':main(sys.argv[1])
