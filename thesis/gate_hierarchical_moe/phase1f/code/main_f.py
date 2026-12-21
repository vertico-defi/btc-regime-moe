"""One worker and one immutable scientific configuration per experiment directory."""
import datetime as dt
import fcntl, json, os, shutil, subprocess, sys, tempfile, time, traceback
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import numpy as np
import pandas as pd
import engine as en
from engine import get,put,sha
from provenance import E_NAME,E_SHA,F_SHA,CODE,compact,grid_verify,freeze,digest
from replay_f import verify_old,pilot,produce,evaluate

WORK=CODE.parent
OUT=WORK/'review'
ARCHIVE='phase1f_calibration_review_small.zip'
REQUIRED={'annual_metrics.csv','linked_metrics.csv','match_means.csv','trade_matching.csv',
 'forecast_scores.csv','paired.csv','paired_seed_year.csv','daily_returns.csv.gz',
 'pilot_check.json','original_reconciliation.csv','hybrid_reconciliation.csv',
 'grid_verification.json','provenance.json','REPORT.md','results_section.tex','transitions.csv',
 'entry_groups.csv','first_divergence.csv','attribution_notes.md','test.log'}

def now():
    return dt.datetime.now(dt.timezone.utc).isoformat()

def status(phase,**kw):
    event=dict(utc=now(),phase=phase,pid=os.getpid(),**kw)
    put(WORK/'status.json',event,2)
    with (WORK/'events.jsonl').open('a') as f:
        f.write(json.dumps(en.clean(event))+'\n')
    print(event['utc'],phase,json.dumps(en.clean(kw)),flush=True)

def publish(stage):
    try:
        from github_sync import sync
        receipt=sync(WORK,stage)
        put(WORK/('github_'+stage+'.json'),receipt,2)
    except Exception as e:
        print('GITHUB_PENDING',stage,type(e).__name__,flush=True)
        put(WORK/'github_status.json',dict(stage=stage,status='pending',reason=type(e).__name__))

def audit_zip(path):
    with ZipFile(path) as z:
        records=json.loads(z.read('MANIFEST.json'))
        assert z.testzip() is None and len(z.namelist())==len(set(z.namelist()))==len(records)+1
        assert {r['path'] for r in records}==set(z.namelist())-{'MANIFEST.json'}
        for row in records:
            name=row['path']
            assert '..' not in Path(name).parts and not Path(name).is_absolute()
            b=z.read(name)
            assert len(b)==row['bytes'] and digest(b)==row['sha256']
        assert {'review/'+p for p in REQUIRED}<=set(z.namelist())
        assert {'status.json','events.jsonl','CONFIG_FROZEN.json','code/paired.py','code/PROTOCOL.md',
                'code/AMENDMENTS.md','run_phase1f.sh'}<=set(z.namelist())
        assert digest(z.read('code/PROTOCOL.md'))==F_SHA
        assert json.loads(z.read('status.json'))['phase']=='scientific_results_complete'
        with tempfile.TemporaryDirectory() as temp:
            z.extractall(temp)
            p=Path(temp)
            subprocess.run(['bash','-n',str(p/'run_phase1f.sh')],check=True)
            # Use this process's trusted source rather than executing extracted code.
            assert sha(p/'code/paired.py')==sha(CODE/'paired.py')
            subprocess.run([sys.executable,'-B',str(p/'code/paired.py'),str(p/'review/daily_returns.csv.gz'),
                            str(p/'check')],cwd=p,check=True)
            for name in ('paired.csv','paired_seed_year.csv'):
                pd.testing.assert_frame_equal(pd.read_csv(p/'check'/name),pd.read_csv(p/'review'/name),
                                              check_exact=False,atol=1e-10,rtol=0)

def package(work,out):
    files=[p for p in (work/'code').rglob('*') if p.is_file() and p.suffix in
           ('.sh','.py','.md','.txt','.csv','.json') and not p.is_symlink()]
    files+=[p for p in out.iterdir() if p.is_file() and p.name.endswith(
           ('.csv','.csv.gz','.json','.md','.tex','.log')) and not p.is_symlink()]
    files.extend([work/'run_phase1f.sh',work/'CONFIG_FROZEN.json',work/'events.jsonl'])
    dest=work/ARCHIVE
    tmp=dest.with_suffix('.partial')
    records=[]
    with ZipFile(tmp,'w',compression=ZIP_DEFLATED,compresslevel=9) as z:
        def add(name,data):
            records.append(dict(path=name,bytes=len(data),sha256=digest(data)))
            z.writestr(name,data)
        for p in sorted(files):
            assert p.resolve().is_relative_to(work)
            add(str(p.relative_to(work)),p.read_bytes())
        add('status.json',json.dumps(dict(phase='scientific_results_complete',reused=54,new=54,
            annual_paths=108,daily_rows=39456,timestamp=now(),protocol=F_SHA),indent=2).encode())
        z.writestr('MANIFEST.json',json.dumps(records,indent=2))
    audit_zip(tmp)
    os.replace(tmp,dest)
    return dest

def tests(out):
    out.mkdir(exist_ok=True,parents=True)
    with (out/'test.log').open('w') as f:
        r=subprocess.run([sys.executable,'-B','-m','unittest','discover','-v'],cwd=CODE,
                         stdout=f,stderr=subprocess.STDOUT)
    if r.returncode:
        print((out/'test.log').read_text()[-2500:])
        raise RuntimeError('Test failure, see review/test.log')
    print((out/'test.log').read_text()[-75:].strip())

def main():
    if not __debug__: raise RuntimeError('Python optimisation is disabled for scientific checks')
    assert WORK.parent.name=='experiments' and WORK.name.startswith('gate_hierarchical_moe_phase1f_')
    assert sha(CODE/'PROTOCOL.md')==F_SHA
    E=WORK.parent/E_NAME
    A=WORK.parent/'gate_hierarchical_moe'
    name='phase1e_trading_review_small.zip'
    choices=[E/name,Path.home()/'Downloads'/name,WORK.parent/name]
    archive=next((p for p in choices if p.is_file() and sha(p)==E_SHA),None)
    status('testing')
    tests(OUT)
    publish('implementation')
    if archive is None:raise FileNotFoundError('Missing original 1E compact ZIP at '+str(choices))
    status('compact_reconciliation')
    cfg,*tables=compact(archive,OUT/'existing_only',E)
    disk=shutil.disk_usage(WORK)
    # Estimate new space from observed retained trace and ledger sizes.
    files=[p for f in en.BOUNDS for s in (42,43,44) for c in en.OLD for a in en.ARMS
           for p in (en.original(E,f,s,c,a)/'COMPLETE.json',en.original(E,f,s,c,a)/'decision_trace.npz')]
    missing=[p.relative_to(E).as_posix() for p in files if not p.is_file()]
    if missing:
        put(WORK/'missing_1e_records.json',missing,2)
        raise FileNotFoundError(f'{len(missing)} local 1E records absent. First missing {missing[0]}. See missing_1e_records.json')
    required=sum(p.stat().st_size for p in files)
    done=sum(p.stat().st_size for p in (WORK/'runs').glob('*/*/*') if p.is_file())
    need=max(0,int(required*1.25)-done)+100*1024**2
    status('storage',available=disk.free,estimated_additional=need)
    if disk.free<need: raise OSError('Insufficient free space for independent traces, estimate in status history')
    status('checking_43_grid_months')
    grid=grid_verify(A,E,OUT)
    status('checking_9_frozen_inputs')
    fingerprint,cuts,sources=freeze(WORK,E,A,archive,OUT,cfg)
    # Original resolver was checked against the pinned Phase 1 manifest before import.
    sys.path.insert(1,str(A))
    import decimal_midpoint
    assert Path(decimal_midpoint.__file__).resolve()==(A/'decimal_midpoint.py').resolve()
    resolver=decimal_midpoint.DecimalMidpoint()
    def exact(x,y):
        if not (en.BOUNDS[1][0]<=x<y<en.END):raise ValueError('Decimal query outside permitted interval')
        return resolver.direction(x,y)
    verify_old(WORK,E,grid,exact,cuts,tables,status)
    pilot(WORK,E,grid,exact,cuts,fingerprint,status)
    status('pilot_passed',originals_verified=54,common_pilot_paths=12)
    publish('progress')
    produce(WORK,E,grid,exact,cuts,fingerprint,status)
    status('reconciling_source_fingerprints')
    for key,h in sources.items():
        p=archive if key==archive.name else A.parents[1]/key
        assert sha(p)==h,('source changed during run',key)
    assert sha(WORK/'CONFIG_FROZEN.json')==fingerprint
    assert all(sha(CODE/p)==h for p,h in get(WORK/'CONFIG_FROZEN.json')['code'].items())
    status('paired_evaluation')
    evaluate(WORK,E,A,cuts,fingerprint,status)
    status('reports_written',reused=54,new=54,annual_paths=108,daily_rows=39456)
    final=package(WORK,OUT)
    receipt=dict(file=str(final),bytes=final.stat().st_size,sha256=sha(final),reused=54,new=54,
                 annual_paths=108,daily_rows=39456,protocol=F_SHA,fingerprint=fingerprint)
    put(WORK/'ARCHIVE_VERIFIED.json',receipt,2)
    print('ARCHIVE_VERIFIED',receipt,flush=True)
    publish('results')
    status('complete',**receipt,github=get(WORK/'github_status.json')['status'])
    print((OUT/'REPORT.md').read_text(),flush=True)

def start():
    with (WORK/'phase1f.lock').open('a') as lock:
        try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:
            print('An existing Phase 1F worker owns this workspace.',flush=True)
            return
        try:
            if (WORK/'ARCHIVE_VERIFIED.json').is_file():
                rec=get(WORK/'ARCHIVE_VERIFIED.json')
                assert rec['sha256']==sha(WORK/ARCHIVE) and rec['protocol']==F_SHA
                assert rec['fingerprint']==sha(WORK/'CONFIG_FROZEN.json')
                assert all(sha(CODE/p)==h for p,h in get(WORK/'CONFIG_FROZEN.json')['code'].items())
                audit_zip(WORK/ARCHIVE)
                publish('results')
                status('complete',**rec,github=get(WORK/'github_status.json')['status'])
                return
            main()
        except BaseException as e:
            status('blocked',error_type=type(e).__name__,detail=str(e)[:800],see='run.log')
            raise

if __name__=='__main__': start()
