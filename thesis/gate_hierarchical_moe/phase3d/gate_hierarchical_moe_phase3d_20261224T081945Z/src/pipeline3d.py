"""Resumable Phase 3D. Dispatch only through the dedicated historical guard."""
import json,sys,resource,subprocess,re,shutil,time,os,zipfile
from datetime import datetime,timezone
from pathlib import Path
import numpy as np
from inputs3d import (EX,ROOT,KIT,SEEDS,PROTOCOL,BOUNDS,code_hashes,sources,cell,ident,check,sha,obj,require,write)
from store3d import frozen
import execution3d as ex
import stats3d as st
import report3d,review3d,publish3d

BORN=time.monotonic()
RATES=[]
SCI=ROOT/'SCIENCE_COMPLETE.json'
ARC=ROOT/'ARCHIVE_VERIFIED.json'
PUB=ROOT/'GITHUB_VERIFIED.json'
DONE=ROOT/'PHASE3D_COMPLETE.json'
def log(phase,**fields):
    if phase=='production':
        if not fields['cached']:RATES.append(fields['seconds'])
        count=len(list((ROOT/'cells').glob('fold*_seed*/accounts/*.npz.receipt.json')))
        fields.update(committed_accounts=count,expected=72)
        if RATES and 0<=count<=72:
            average=float(np.mean(RATES[-12:]))
            fields.update(annual_paths_per_hour=round(3600/average,2),rolling_eta_replays_only_s=round((72-count)*average))
    row=dict(utc=datetime.now(timezone.utc).isoformat(),phase=phase,seconds_in_session=round(time.monotonic()-BORN,2),
             peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,**fields)
    write(ROOT/'phase3d_status.json',row)
    print(json.dumps(row,allow_nan=False),flush=True)

def kit():
    require(__debug__ and sys.flags.optimize==0 and sys.dont_write_bytecode,'verified Python flags required')
    require(ROOT.resolve()==KIT.resolve().parent and KIT.name=='phase3d_runner' and not ROOT.is_symlink() and
            ROOT.resolve().parent==EX.resolve(),'wrong experiment workspace')
    expected=obj(KIT/'CODE_MANIFEST.json')
    require(set(expected)==set(code_hashes())|{'README.md','launch.sh','registry.json','Gate_MoE_Phase3D_Codex.md'},'source registry')
    for rel,h in expected.items():check(KIT/rel,h)
    check(KIT/'Gate_MoE_Phase3D_Codex.md',PROTOCOL)
    require(sys.version_info>=(3,10),'use the verified compatible Python 3.11 environment')

def tests():
    log('testing')
    p=subprocess.run([sys.executable,'-B','-m','unittest','discover','-v','-s',str(KIT/'src'),'-p','test_*.py'],
         capture_output=True,text=True,cwd=KIT,env={**os.environ,'PHASE3D_TEX_TEST':'1'})
    record=p.stdout+p.stderr
    (ROOT/'logs'/'test.log').write_text(record)
    n=re.search('Ran ([0-9]+) tests',record)
    require(not p.returncode and n and int(n[1])>=42 and not re.search('skipped=|expected failures=',record),
            'tests failed, inspect logs/test.log')
    evidence=dict(status='pass',scope='isolated synthetic tests',tests=int(n[1]),tex_test=True)
    frozen(ROOT/'test_receipt.json',evidence)
    log('tests_passed',tests=evidence['tests'])

def design(pins):
    import torch,scipy,pandas,matplotlib
    cells={}
    for f in (1,2,3):
        for s in SEEDS:
            c=cell(f,s);key=ident(f,s)
            prior=pins[key]
            require(c['hashes']['a']==prior['streams']['a'] and len(c['t'])==prior['origins'] and c['native']==prior['native'],
                    'stream disagreement with phase 3C')
            cells[key]=dict(stream=c['hashes']['a'],origins=len(c['t']),native=c['native'],checkpoint_inference='full')
            log('checkpoint_parity',cell=key,rows=len(c['t']))
            del c
    reg=obj(KIT/'registry.json')
    require(st.policies()==[a+'@'+r for a in reg['arms'] for r in reg['screens']] and
             reg['primary'] in st.registry() and reg['thesis'] in st.registry() and len(st.registry())==21,'study registry')
    return frozen(ROOT/'DESIGN_FROZEN.json',dict(registry=reg,contrasts=st.registry(),calendar=BOUNDS,
             fit_ends=[ex.october(f) for f in ex.FOLDS],prior_archive=ex.PIN,protocol=PROTOCOL,code=code_hashes(),
             kit=sha(KIT/'CODE_MANIFEST.json'),tests=sha(ROOT/'test_receipt.json'),cells=cells,
             scope='Retrospective development. Prior results inspected. Gross only. Reserved 2026 excluded.',
             versions=dict(python=sys.version.split()[0],numpy=str(np.__version__),torch=str(torch.__version__),
                           scipy=scipy.__version__,pandas=pandas.__version__,matplotlib=matplotlib.__version__)))

def checkseal():
    frozen_design=obj(ROOT/'DESIGN_FROZEN.json')
    require(frozen_design['protocol']==PROTOCOL and frozen_design['kit']==sha(KIT/'CODE_MANIFEST.json') and
           frozen_design['code']==code_hashes() and frozen_design['tests']==sha(ROOT/'test_receipt.json') and
           frozen_design['contrasts']==st.registry(),'changed design')
    conf=obj(ROOT/'CONFIG_FROZEN.json')
    require(conf['design']==sha(ROOT/'DESIGN_FROZEN.json') and conf['pilot']==sha(ROOT/'pilot_check.json'),'config')
    return sha(ROOT/'CONFIG_FROZEN.json')

def budget(remaining):
    # Forecast remaining compressed storage. Keep 6 GiB free even at peak.
    reserve=int((1.0+remaining*.022)*2**30)
    write(ROOT/'space_budget.json',dict(reserve_bytes=reserve))
    while shutil.disk_usage(ROOT).free<reserve+6*2**30:
        log('waiting_for_disk_space',needed=reserve+6*2**30)
        time.sleep(20)

def run():
    log('preflight_start')
    budget(72-len(list((ROOT/'cells').glob('*/accounts/*.npz.receipt.json'))))
    pins=ex.preflight()
    tests()
    grid=sources()
    from preflight import prefix
    for name in ('features.csv','phase0_corrected.csv'):
        receipt=prefix(name)
        log('bounded_prefix_verified',name=name,rows=receipt['rows'])
    seal=design(pins)
    log('design_verified',sha256=seal)
    publish3d.attempt('implementation',log)
    reader=grid.year_grid
    exact=grid.resolver()
    pilotpath=ROOT/'pilot_check.json'
    if not pilotpath.exists():frozen(pilotpath,ex.pilot(reader,exact,seal,log))
    p=obj(pilotpath)
    require(p['status']=='pass' and p['seal']==seal and p['verified']==sorted(st.policies()) and p['days']>=7 and
            p['corrupt_copy_rejected'] and p['recovery'] and p['source_prefixes']==6 and
            set(p['account_hashes'])==set(st.policies()),'incomplete pilot')
    for k,h in p['account_hashes'].items():check(ROOT/'pilot'/('days'+str(p['days']))/(k+'.npz'),h)
    require(p['model']==ex.digest(encode_model(obj(ROOT/'models'/'fold2_seed42.json'))),'pilot model')
    frozen(ROOT/'CONFIG_FROZEN.json',dict(design=seal,pilot=sha(pilotpath)))
    config=checkseal()
    volume=p['file_bytes']/(12*p['days'])*366
    log('pilot_verified',days=p['days'],seconds=p['seconds'],policies=12,
        pilot_estimate_replays_only_s=round(72*365.5*p['pilot_replays_s']/(p['days']*12)),
        estimated_account_bytes=round(volume*72))
    publish3d.attempt('verified_pilot',log)
    for f in ex.FOLDS:
        if f==3:require((ROOT/'YEAR_2024.json').is_file(),'first vintage not locked')
        models={s:ex.fit_model(f,s,reader,exact,seal,log) for s in SEEDS}
        year=f+2022
        yearseal=frozen(ROOT/f'RULES_{year}.json',dict(config=config,year=year,
                 models={str(s):sha(ROOT/'models'/(ident(f,s)+'.json')) for s in SEEDS}))
        log('year_rules_verified',year=year)
        for s in SEEDS:
            remaining=72-len(list((ROOT/'cells').glob('*/accounts/*.npz.receipt.json')))
            budget(max(0,remaining)*max(1.,1.5*volume/(.022*2**30)))
            ex.produce(f,s,models[s],reader,exact,yearseal,log)
        frozen(ROOT/f'YEAR_{year}.json',dict(rules=yearseal,files={ident(f,s):sha(ROOT/'cells'/ident(f,s)/'CELL.json') for s in SEEDS}))
        log('annual_paths_locked',year=year)
    budget(0)

def encode_model(m):
    from inputs3d import encode
    return encode(m)

def verify_cells():
    config=checkseal()
    require({p.parent.name for p in (ROOT/'cells').glob('*/CELL.json')}==set(ex.CELLS),'missing/extra cell keys')
    for f in ex.FOLDS:
        y=f+2022;rules=ROOT/f'RULES_{y}.json';yr=obj(ROOT/f'YEAR_{y}.json')
        require(obj(rules)==dict(config=config,year=y,models={str(s):sha(ROOT/'models'/(ident(f,s)+'.json')) for s in SEEDS}),'rule hashes')
        require(yr['rules']==sha(rules) and set(yr['files'])=={ident(f,s) for s in SEEDS},'year binding')
        for s in SEEDS:
            k=ident(f,s)
            base=ROOT/'cells'/k
            check(base/'CELL.json',yr['files'][k])
            ex.check_cell(base,k,sha(rules))
            ex.verify_model(obj(ROOT/'models'/(k+'.json')),f,s)

def finish_science():
    verify_cells()
    log('statistical_analysis')
    counts=st.summarize(ROOT)
    st.check_native(ROOT/'review'/'tables')
    log('reporting',**counts)
    report3d.build(ROOT)
    (ROOT/'review'/'REPRODUCE.md').write_bytes((KIT/'README.md').read_bytes())
    require(counts==review3d.verify_aggregates(ROOT),'independent statistical check')
    frozen(SCI,dict(status='pass',counts=counts,files=review3d.science_files(ROOT),new=36,controls=36,
                    models=6,matches=6,forecast_cells=9))
    log('SCIENCE_COMPLETE',**counts)

def check_science():
    checkseal()
    require(obj(SCI)['status']=='pass' and obj(SCI)['files']==review3d.science_files(ROOT),'scientific results changed')

def main(mode):
    require(mode in ('run','report','archive','verify','publish'),'unsupported mode')
    require(int(os.environ.get('PHASE3D_GUARD_PID','-1'))==os.getppid(),'launch through guard only')
    kit()
    if not SCI.exists():
        require(mode in ('run','report'),'incomplete science. use resume')
        if mode=='run':run()
        finish_science()
    check_science()
    if mode=='report':return log('verified_report')
    if mode=='verify':
        verify_cells()
        review3d.verify_aggregates(ROOT)
        check(ROOT/review3d.NAME,obj(ARC)['sha256'])
        result=review3d.verify_archive(ROOT/review3d.NAME)
        require(result==obj(ARC),'archive verification mismatch')
        return log('archive_reverified',sha256=result['sha256'])
    if not ARC.exists():
        require(mode in ('run','archive'),'archive outstanding')
        log('archiving')
        frozen(ARC,review3d.pack())
    require(obj(ARC)['status']=='pass' and all(obj(ARC)[q] for q in ('latex','offline','crc','extraction')),'archive receipt')
    check(ROOT/review3d.NAME,obj(ARC)['sha256'])
    log('ARCHIVE_VERIFIED',bytes=obj(ARC)['bytes'],sha256=obj(ARC)['sha256'])
    if mode=='archive':return
    if DONE.exists():
        require(obj(DONE)==dict(status='PHASE3D_COMPLETE',science=sha(SCI),github=sha(PUB),archive=sha(ARC)),'invalid completion pointer')
        return log('previously_verified',receipt=DONE.name)
    if not publish3d.attempt('final_results',log):return log('SCIENCE_COMPLETE_PUBLICATION_PENDING')
    try:
        if not PUB.exists():frozen(PUB,publish3d.final_audit())
        require(set(obj(PUB)['verified'])==set(publish3d.STAGES) and obj(PUB)['status']=='verified','remote milestones')
    except Exception as exc:
        return log('SCIENCE_COMPLETE_PUBLICATION_PENDING',reason=str(exc)[:280])
    op=obj(ROOT/'operational.json')
    require(op['state']=='running' and not op['sample']['alerts'] and op['worker_pid']==os.getpid(),'guard evidence')
    frozen(DONE,dict(status='PHASE3D_COMPLETE',science=sha(SCI),github=sha(PUB),archive=sha(ARC)))
    log('PHASE3D_COMPLETE',receipt=obj(DONE),publication=obj(PUB)['verified']['final_results'])

if __name__=='__main__':
    os.umask(0o077)
    try:main(sys.argv[1])
    except Exception as e:
        log('blocked',error=type(e).__name__,reason=str(e)[:800])
        raise
