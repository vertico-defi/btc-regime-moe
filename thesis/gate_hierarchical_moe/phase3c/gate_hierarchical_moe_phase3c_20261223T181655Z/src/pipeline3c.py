"""Guarded historical pipeline. Use launch.sh, never launch this worker directly."""
from pathlib import Path
from datetime import datetime, timezone
import argparse, json, os, re, resource, shutil, subprocess, sys, time
import numpy as np
from archives3c import native_audit, SEEDS, BOUNDS, PROTOCOL, require, sha
from inputs3c import ROOT, KIT, ZIPS, OLD, RUN, PINS, obj, sources, cell, ident, write, code_hashes, check
import stats3c, review3c, replays3c, publish3c
from fixture3c import test_bridge

FIRST=time.monotonic()
RATE=[]
def log(phase,**fields):
    if phase=='production':
        if not fields['cached'] and fields['source']=='new':RATE.append(fields['seconds'])
        i=3*(fields['fold']-1)+fields['seed']-42
        current=i*44+fields['completed_in_cell']
        todo=sum(not replays3c.native(p) for p in stats3c.policies()[fields['completed_in_cell']:])+(8-i)*38
        fields.update(annual_keys_checked=current,remaining_new_keys=todo)
        if RATE:
            fields.update(new_replays_per_hour=3600*len(RATE)/sum(RATE),
                          eta_new_replays_only_s=round(todo*sum(RATE)/len(RATE)))
    row=dict(utc=datetime.now(timezone.utc).isoformat(),phase=phase,seconds_in_session=round(time.monotonic()-FIRST,2),
             peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,**fields)
    write(ROOT/'phase3c_status.json',row);print(json.dumps(row,allow_nan=False),flush=True)

def tests():
    log('testing')
    proc=subprocess.run([sys.executable,'-B','-m','unittest','discover','-v','-s',str(KIT/'src'),'-p','test_*.py'],
                        capture_output=True,text=True,cwd=KIT)
    record=proc.stdout+proc.stderr
    (ROOT/'logs'/'test.log').write_text(record)
    n=re.search('Ran ([0-9]+) tests',record)
    require(not proc.returncode and n and int(n[1])>=20 and not re.search('skipped=|expected failures=',record),'required tests failed, see logs/test.log')
    evidence=dict(tests=int(n[1]),synthetic_bridge=test_bridge(ZIPS['b']),scope='synthetic only')
    write(ROOT/'test_receipt.json',evidence)
    log('tests_passed',tests=evidence['tests'],synthetic_policies=evidence['synthetic_bridge']['policies'])
def authenticate_kit():
    allow=obj(KIT/'CODE_MANIFEST.json')
    require(set(allow)==set(code_hashes())|{'README.md','launch.sh','Gate_MoE_Phase3C_Codex.md','ARCHIVE_PRECHECK.json'},'unexpected study source set')
    for k,h in allow.items():check(KIT/k,h)
    require(allow['Gate_MoE_Phase3C_Codex.md']==PROTOCOL,'protocol mismatch')
def checkseal():
    frozen=obj(ROOT/'DESIGN_FROZEN.json')
    require(frozen['protocol']==PROTOCOL and frozen['kit']==sha(KIT/'CODE_MANIFEST.json') and
            frozen['code']==code_hashes() and frozen['contrasts']==stats3c.registry(),'design mismatch, review an explicit amendment')
    config=obj(ROOT/'CONFIG_FROZEN.json')
    require(config['design']==sha(ROOT/'DESIGN_FROZEN.json') and config['pilot']==sha(ROOT/'pilot_check.json'),'pilot provenance')
    return sha(ROOT/'CONFIG_FROZEN.json')
def design():
    import torch, scipy, pandas
    evidence={}
    for f in (1,2,3):
        for s in SEEDS:
            c=cell(f,s)
            evidence[ident(f,s)]=dict(streams=c['hashes'],origins=len(c['t']),native=c['native'],checkpoint_inference='full')
            log('checkpoint_parity',fold=f,seed=s,origins=len(c['t']))
            del c
    report=dict(study='phase3c',scope='retrospective, existing forecasts only',protocol=PROTOCOL,kit=sha(KIT/'CODE_MANIFEST.json'),
                code=code_hashes(),contrasts=stats3c.registry(),policies=stats3c.policies(),cells=evidence,
                calendar=BOUNDS,inputs={k:v[1] for k,v in PINS.items()},rng=stats3c.RNG_SEED,
                block_days=stats3c.BLOCK_DAYS,draws=stats3c.DRAWS,tests=sha(ROOT/'test_receipt.json'),
                versions=dict(python=sys.version.split()[0],numpy=str(np.__version__),torch=str(torch.__version__),scipy=scipy.__version__,pandas=pandas.__version__))
    path=ROOT/'DESIGN_FROZEN.json'
    if path.exists(): require(obj(path)==json.loads(json.dumps(report)),'design differs, retain existing work and check changes')
    else:write(path,report)
    return sha(path)
def pilot_and_production():
    log('preflight_start')
    grid=sources()
    tests()
    from preflight import prefix
    for filename in ('features.csv','phase0_corrected.csv'):
        receipt=prefix(filename);log('bounded_prefix_checked',name=filename,rows=receipt['rows'])
    audit=native_audit(ZIPS)
    write(ROOT/'native_replication.json',audit)
    seal=design()
    log('design_verified',sha256=seal)
    publish3c.attempt('implementation',log)
    exact=grid.resolver()
    pilotpath=ROOT/'pilot_check.json'
    if not pilotpath.exists():
        r=replays3c.pilot(cell(1,42),grid.year_grid,exact,seal,log)
        write(pilotpath,r)
    p=obj(pilotpath)
    require(p['status']=='pass' and p['seal']==seal and set(p['verified'])==set(stats3c.policies())
            and p['recovery'] and p['corrupt_copy_rejected'] and p['source_prefixes']==6,'incomplete pilot')
    config=ROOT/'CONFIG_FROZEN.json'
    if not config.exists():write(config,dict(design=seal,pilot=sha(pilotpath)))
    seal=checkseal()
    volume=sum(q.stat().st_size for q in (ROOT/'pilot'/('day'+str(p['days']))).glob('*/*') if q.is_file())
    remaining=342-len(list((ROOT/'cells').glob('*/accounts/*/COMMIT.json')))
    need=(max(0,remaining)*volume/(44*p['days'])*366*1.35+6*2**30)
    log('pilot_verified',days=p['days'],seconds=p['seconds'],policies=44,estimated_required_bytes=int(need),
        pilot_extrapolation_new_replay_s=round(342*365.33*p['seconds']/(p['days']*44)))
    while shutil.disk_usage(ROOT).free<need:
        log('waiting_for_disk_space',needed=int(need));time.sleep(60)
    publish3c.attempt('verified_pilot',log)
    for f in (1,2,3):
        gridv=grid.year_grid(*BOUNDS[f-1:f+1])
        for s in SEEDS:
            key=ident(f,s);base=ROOT/'cells'/key
            if (base/'CELL.json').exists():
                try:review3c.check_cell(ROOT,key)
                except (ValueError,OSError,KeyError):
                    log('rechecking_invalid_cell',cell=key)
                    (base/'CELL.json').rename(base/('invalid_'+str(time.time_ns())+'.json'))
                else:
                    log('cell_revalidated',cell=key);continue
            log('cell_start',cell=key)
            c=cell(f,s)
            accounts=replays3c.production_cell(f,s,c,gridv,exact,seal,log)
            log('diagnostics',cell=key)
            checks=replays3c.investigate(f,s,c,accounts)
            review3c.episodes3c.verify_tables(base/'diagnostics')
            review3c.diagnostics3c.verify_tables(base/'diagnostics')
            del c,accounts
            write(base/'CELL.json',dict(cell=key,seal=seal,replication=checks,files=review3c.cell_files(base)))
            log('cell_complete',cell=key)
        del gridv

def report():
    import report3c
    checkseal()
    require({p.parent.name for p in ROOT.glob('cells/*/CELL.json')}==set(review3c.CELLS),'missing or extra cells')
    log('statistical_analysis')
    out=ROOT/'review';tables=out/'tables';tables.mkdir(exist_ok=True,parents=True)
    stats3c.summarize(ROOT,tables)
    counts=review3c.validate(ROOT,True)
    kinds=[obj(p)['source'] for p in ROOT.glob('cells/*/receipts/*.json')]
    require(len(kinds)==396 and kinds.count('new')==342 and kinds.count('verified_reuse')+kinds.count('reconstruction')==54,'incomplete source registry')
    log('statistical_checks_passed',**counts)
    report3c.build(ROOT,out)
    report3c.verify_text(ROOT,out)
    (out/'REPRODUCE.md').write_text((KIT/'README.md').read_text())
    write(ROOT/'SCIENCE_COMPLETE.json',dict(status='pass',counts=counts,source_counts={k:kinds.count(k) for k in set(kinds)},
                                            files=review3c.science_files(ROOT)))
    log('SCIENCE_COMPLETE',counts=counts)
def trace(argv):
    a=argparse.ArgumentParser()
    a.add_argument('fold',type=int,choices=(1,2,3));a.add_argument('seed',type=int,choices=SEEDS)
    a.add_argument('policy',choices=stats3c.policies())
    a.add_argument('utc',help='ISO instant in UTC or first-fill or first-skip')
    a.add_argument('--previous',type=int,default=3)
    v=a.parse_args(argv);f=v.fold;s=v.seed;policy=v.policy
    require(0<=v.previous<=60,'lookback out of range')
    sources();seal=checkseal();c=cell(f,s);t=c['t']
    arm,tau=replays3c.terms(c,policy)
    base=ROOT/'cells'/ident(f,s)
    receipt=obj(base/'receipts'/(policy+'.json'))
    require(receipt['seal']==seal and receipt['policy']==policy,'policy not verified')
    dest=replays3c.old_path(f,s,arm) if receipt['source']=='verified_reuse' else base/'accounts'/policy
    check(dest/'COMMIT.json',receipt['receipt'])
    check(dest/'COMPLETE.json',obj(dest/'COMMIT.json')['account_sha256'])
    r=obj(dest/'COMPLETE.json');check(dest/'decision_trace.npz',r['trace_sha256'])
    with np.load(dest/'decision_trace.npz',allow_pickle=False) as z: tr={k:z[k] for k in z.files}
    require(np.array_equal(t,tr['timestamp']),'mismatched timeline')
    trades={x['entry_slot']*100-100:x for x in r['trades']}
    if v.utc=='first-fill':
        require(bool(trades),'no fills on this path');ts=min(trades)
    elif v.utc=='first-skip':ts=t[np.flatnonzero(tr['flat_opportunity']&~tr['order'])[0]]
    else:
        d=datetime.fromisoformat(v.utc.replace('Z','+00:00'))
        require(d.tzinfo is not None and d.utcoffset().total_seconds()==0 and d.microsecond==0,'UTC instant required')
        ts=int(d.timestamp()*1000)
    i=int(np.searchsorted(t,ts));require(i<len(t) and t[i]==ts,'origin absent from eligible clock')
    for j in range(max(0,i-v.previous),i+1):
        b=float(c['B'][j]);p=float(c['ps'][arm][j])
        bank=None if arm=='S' else c['banks']['P_'+arm[:2] if arm[:2] in ('Aj','Nj') else 'P'][j].tolist()
        w=None if bank is None else c['weights'][arm][j].tolist() if arm in c['weights'] else [.25]*4
        side=int(p>=.55)-int(p<=.45)
        reason=('calendar' if not tr['scheduled'][j] else 'unavailable' if not tr['flat_opportunity'][j] else
                'breakout' if b<tau else 'direction' if not side else 'submit_long' if side>0 else 'submit_short')
        utc=datetime.fromtimestamp(t[j]/1000,timezone.utc).isoformat()
        known=dict(time=utc,raw={k:float(x[j]) for k,x in c['raw'].items()},context=c['h'][j].tolist(),standardized=c['x'][j].tolist(),
                   delta_from_previous_eligible=(c['x'][j]-c['x'][j-1]).tolist() if j else None,experts=bank,weights=w,b=b,p=p,
                   joint=[b*p,b*(1-p),1-b],threshold=tau,calendar=bool(tr['scheduled'][j]),direction=side,position=int(tr['position'][j]),
                   equity=float(tr['equity'][j]),instruction=reason,entry_order=bool(tr['order'][j]))
        # Original pending-exit flag depends on recovery, so keep it in the downstream audit only.
        future=dict(eventual_entry_record=trades.get(t[j]),cancelled=bool(tr['order'][j] and t[j] not in trades),
                    recorded_pending_code=int(tr['pending'][j]))
        print(json.dumps(dict(known_at_origin=known,subsequent_audit=future),allow_nan=False))
def main():
    require(str(os.getppid())==os.environ.get('PHASE3C_GUARD_PID'),'use the guarded entry point')
    authenticate_kit()
    mode=sys.argv[1]
    scientific=ROOT/'SCIENCE_COMPLETE.json';archived=ROOT/'ARCHIVE_VERIFIED.json'
    if mode=='trace':return trace(sys.argv[2:])
    if mode=='run' and not scientific.exists():
        pilot_and_production()
        report()
    elif mode=='report':
        require(not scientific.exists(),'completed science is immutable')
        return report()
    require(scientific.exists() and obj(scientific)['status']=='pass','science incomplete')
    require(obj(scientific)['files']==review3c.science_files(ROOT),'stored results changed')
    checkseal()
    if mode=='verify':
        review3c.validate(ROOT,True)
        check(ROOT/review3c.ZIP_NAME,obj(archived)['sha256'])
        return log('archive_reverified',receipt=review3c.verify_archive(ROOT/review3c.ZIP_NAME))
    if mode in ('run','archive') and not archived.exists():
        log('archiving');log('ARCHIVE_VERIFIED',receipt=review3c.pack())
    require(archived.is_file() and obj(archived)['status']=='pass','no verified archive')
    check(ROOT/review3c.ZIP_NAME,obj(archived)['sha256'])
    if mode=='archive':return
    if not publish3c.attempt('final_results',log):
        return log('SCIENCE_COMPLETE_PUBLICATION_PENDING')
    status=obj(ROOT/'github_status.json')
    require(set(status['verified'])==set(publish3c.STAGES) and status['status']=='verified','GitHub receipt')
    write(ROOT/'GITHUB_VERIFIED.json',status)
    log('verified_deliverables',archive=obj(archived),publication=status['verified']['final_results'])
    op=obj(ROOT/'operational.json')
    require(op['state']=='running' and not op['sample']['alerts'],'final operational metadata pending')
    result=dict(science=sha(scientific),archive=sha(archived),github=sha(ROOT/'GITHUB_VERIFIED.json'),status='PHASE3C_COMPLETE')
    write(ROOT/'PHASE3C_COMPLETE.json',result)
    log('PHASE3C_COMPLETE',**result)
if __name__=='__main__':
    os.umask(0o077)
    try: main()
    except Exception as exc:
        if len(sys.argv)>1 and sys.argv[1]!='trace' and str(os.getppid())==os.environ.get('PHASE3C_GUARD_PID'):
            log('blocked',error=type(exc).__name__,reason=str(exc)[:600])
        raise
