"""Atomically create and independently verify the private Phase 3A review."""
import hashlib,json,os,shutil,stat,subprocess,sys,tempfile
from pathlib import Path,PurePosixPath
from zipfile import ZipFile,ZIP_DEFLATED
P=Path(__file__).resolve().parent.parent
REAL_ROOT=P
OUT=P/'review'
NAME='phase3a_four_expert_review_small.zip'
REQUIRED={'REPORT.md','results_section.tex','standalone.tex','annual_metrics.csv','linked_metrics.csv','annual_means.csv','linked_means.csv','daily_returns.csv.gz','mean_daily_equity.csv','paired.csv','paired_seed_year.csv','single_day_influence.csv','entry_groups.csv','forecast_scores.csv','reliability.csv','match_summary.csv','trade_matching.csv','historical_controls.csv','U_reproduction.csv','diversity.csv','routing.csv','influence.csv','context.csv','EVALUATION_COMMIT.json','pilot_check.json','production_complete.json','pilot_divergence.json'}
def sha(p):
    h=hashlib.sha256()
    with Path(p).open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()
def audit(path):
    with ZipFile(path) as z:
        info=z.infolist();names=[x.filename for x in info]
        if len(names)!=len(set(names)) or z.testzip() is not None:raise ValueError('duplicate ZIP member or CRC failure')
        for x in info:
            name=PurePosixPath(x.filename)
            if name.is_absolute() or '..' in name.parts or '\\' in x.filename or stat.S_ISLNK(x.external_attr>>16):raise ValueError('unsafe ZIP member')
        rows=json.loads(z.read('MANIFEST.json'))
        if len(rows)+1!=len(names) or set(names)-{'MANIFEST.json'}!={x['path'] for x in rows}:raise ValueError('manifest membership mismatch')
        if not {'review/'+x for x in REQUIRED}.issubset(names):raise ValueError('missing review members')
        for x in rows:
            b=z.read(x['path'])
            if len(b)!=x['bytes'] or hashlib.sha256(b).hexdigest()!=x['sha256']:raise ValueError('manifest mismatch '+x['path'])
    return len(rows)
def package(*, fixture_only=False):
    if fixture_only and (P.resolve()==REAL_ROOT.resolve() or REAL_ROOT.resolve() in P.resolve().parents):raise ValueError('fixture mode cannot run on the real experiment')
    checks=json.loads((OUT/'EVALUATION_COMMIT.json').read_text())
    if checks.get('status')!='pass' or any(checks.get(k)!=v for k,v in [('annual_accounts',90),('linked_accounts',30),('daily_rows',32880)]):raise ValueError('evaluation incomplete')
    for name,digest in checks.get('sha256',{}).items():
        if sha(OUT/name)!=digest:raise ValueError('evaluation output digest mismatch: '+name)
    if not checks.get('sha256'):raise ValueError('evaluation receipt has no output digests')
    missing=sorted(x for x in REQUIRED if not (OUT/x).is_file())
    if missing:raise FileNotFoundError('missing review files '+str(missing))
    frozen=json.loads((P/'CONFIG_FROZEN.json').read_text())
    frozen_artifacts=frozen.get('artifact_sha256',{})
    if not fixture_only:
        if frozen.get('status')!='frozen_complete' or checks.get('config_sha256')!=sha(P/'CONFIG_FROZEN.json') or not frozen_artifacts:
            raise ValueError('evaluation is not bound to the final configuration')
    fit_inventory=[]
    for fold in (1,2,3):
        scaler=P/f'models/fold{fold}_scaler.json'
        if not fixture_only and frozen_artifacts.get(str(scaler.relative_to(P)))!=sha(scaler):raise ValueError('frozen scaler mismatch: '+str(scaler))
        for seed in (42,43,44):
            for name in ('E1','E2','E3','E4','S','A','N'):
                base=(P/('models' if name in ('E1','E2','E3','E4','S') else 'allocators')/f'fold{fold}_seed{seed}'/name)
                marker=base/'COMMIT.json';selected=base/'selected.npz';meta=json.loads(marker.read_text())
                if sha(selected)!=meta['selected_sha256'] or 'history' not in meta:raise ValueError('fit inventory mismatch '+str(base))
                if not fixture_only:
                    for f in (marker,selected):
                        rel=str(f.relative_to(P))
                        if frozen_artifacts.get(rel)!=sha(f):raise ValueError('frozen fit dependency mismatch: '+rel)
                fit_inventory.append({'fold':fold,'seed':seed,'model':name,'commit':str(marker.relative_to(P)),'commit_sha256':sha(marker),'selected':str(selected.relative_to(P)),'selected_sha256':sha(selected),'epochs':len(meta['history'])})
            k=P/f'allocators/fold{fold}_seed{seed}/K.json'
            if not k.is_file():raise FileNotFoundError(k)
            if not fixture_only and frozen_artifacts.get(str(k.relative_to(P)))!=sha(k):raise ValueError('frozen K mismatch: '+str(k))
            for arm in ('A','E1','E2','E3','E4','F','K','N','S','U'):
                c=P/f'calibration/fold{fold}_seed{seed}_{arm}.json'
                if not c.is_file():raise FileNotFoundError(c)
                if not fixture_only and frozen_artifacts.get(str(c.relative_to(P)))!=sha(c):raise ValueError('frozen calibration mismatch: '+str(c))
    if len(fit_inventory)!=63:raise ValueError('incomplete fit inventory')
    (OUT/'fit_inventory.json').write_text(json.dumps({'status':'pass','selected_fits':fit_inventory,'constant_solutions':9,'calibrations':90},indent=2)+'\n')
    recovery=P/'pilot/fit_recovery/receipt.json'
    if not recovery.is_file() or json.loads(recovery.read_text()).get('status')!='pass':raise ValueError('missing fit recovery receipt')
    latex=shutil.which('pdflatex');latex_status='unavailable: pdflatex not found'
    if latex:
        for _ in range(2):
            p=subprocess.run([latex,'-no-shell-escape','-interaction=nonstopmode','-halt-on-error','standalone.tex'],cwd=OUT,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=120)
            if p.returncode:raise RuntimeError('LaTeX compilation failed: '+p.stdout[-3000:])
        log=(OUT/'standalone.log').read_text(errors='replace')
        if 'LaTeX Warning: There were undefined references' in log or 'Overfull \\hbox' in log:raise ValueError('LaTeX unresolved references or overfull boxes')
        latex_status='pass'
    (OUT/'OFFLINE_REVIEW.md').write_text('# Offline review\n\nFrom the extracted archive run `python code/verify_review.py .`. The verifier needs NumPy and pandas; it reads no market data and performs no model fitting. Private full ledgers, inputs, arrays, checkpoints and traces remain local. This archive contains pre-packaging status snapshots.\n\nLaTeX status: '+latex_status+'.\n')
    files=[]
    for name in ('PROTOCOL.md','AMENDMENTS.md','RUNBOOK.md','DESIGN_FROZEN.json','CONFIG_FROZEN.json','STATUS.md','status.json','events.jsonl','run_phase3a.sh'):
        p=P/name
        if not p.is_file():raise FileNotFoundError(p)
        files.append(p)
    for name in ('CONTINUATION.md','ENVIRONMENT.json','test.log'):
        p=P/name
        if p.is_file():files.append(p)
    files.extend(p for p in (P/'code').glob('*.py') if p.is_file() and not p.is_symlink())
    files.append(recovery)
    for folder in ('models','allocators','calibration'):
        root=P/folder
        if root.exists():
            files.extend(p for p in root.rglob('*') if p.is_file() and not p.is_symlink() and (p.suffix=='.json' or p.name=='selected.npz') and 'checkpoints' not in p.parts)
    for p in OUT.iterdir():
        if p.is_file() and not p.is_symlink() and p.name!='first_divergence.csv' and (p.suffix in ('.csv','.json','.md','.tex','.pdf','.log') or p.name.endswith('.csv.gz')):files.append(p)
    files=sorted(set(files));records=[];tmp=P/(NAME+'.partial')
    with ZipFile(tmp,'w',compression=ZIP_DEFLATED,compresslevel=9) as z:
        for p in files:
            name=p.relative_to(P).as_posix();data=p.read_bytes();records.append({'path':name,'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()});z.writestr(name,data)
        z.writestr('MANIFEST.json',json.dumps(records,indent=2)+'\n')
    count=audit(tmp)
    with tempfile.TemporaryDirectory(prefix='phase3a-review-') as td:
        with ZipFile(tmp) as z:z.extractall(td)
        p=subprocess.run([sys.executable,'-B',str(Path(td)/'code/verify_review.py'),td],cwd=td,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=900)
        if p.returncode:raise RuntimeError('offline review verification failed: '+p.stdout[-4000:])
    dest=P/NAME;os.replace(tmp,dest)
    receipt={'file':str(dest),'bytes':dest.stat().st_size,'sha256':sha(dest),'manifest_members':count,'crc':'pass','clean_extraction':'pass','offline_recomputation':'pass','latex':latex_status,'annual_accounts':90,'linked_accounts':30,'daily_rows':32880,'under_10_MiB':dest.stat().st_size<10*1024*1024}
    target=P/'ARCHIVE_VERIFIED.json';temp=target.with_suffix('.tmp');temp.write_text(json.dumps(receipt,indent=2)+'\n');os.replace(temp,target);return receipt

def fixture(outdir):
    """Build and audit the actual archive in a separate fixture workspace."""
    global P,OUT
    root=Path(outdir).resolve(); real=P.resolve()
    if root==real or real in root.parents or root in real.parents:
        raise ValueError('fixture root must be separate from experiment tree')
    oldp,oldo=P,OUT
    try:
        # Only inert fixture metadata is created; checks and actual daily arithmetic
        # are the same as production and no real experiment files are changed.
        for name in ('PROTOCOL.md','AMENDMENTS.md','RUNBOOK.md','STATUS.md','run_phase3a.sh'):
            p=root/name
            if not p.exists():p.write_text('Synthetic integration fixture; not a scientific result.\n')
        for name in ('DESIGN_FROZEN.json','CONFIG_FROZEN.json','status.json'):
            p=root/name
            if not p.exists():p.write_text('{"fixture":true}\n')
        if not (root/'events.jsonl').exists():(root/'events.jsonl').write_text('')
        (root/'code').mkdir(exist_ok=True)
        for name in ('verify_daily.py','verify_review.py'):
            shutil.copyfile(oldp/'code'/name,root/'code'/name)
        # Inert, self-consistent synthetic artifacts exercise inventory checks.
        for fold in (1,2,3):
            for seed in (42,43,44):
                for name in ('E1','E2','E3','E4','S','A','N'):
                    base=root/('models' if name in ('E1','E2','E3','E4','S') else 'allocators')/f'fold{fold}_seed{seed}'/name
                    base.mkdir(parents=True,exist_ok=True);selected=base/'selected.npz';marker=base/'COMMIT.json'
                    if not selected.exists() and not marker.exists():
                        selected.write_bytes(b'fixture only')
                        marker.write_text(json.dumps({'fixture_only':True,'selected_sha256':sha(selected),'history':[]}))
                    elif not selected.exists() or not marker.exists():raise ValueError('incomplete synthetic fit '+str(base))
                k=root/f'allocators/fold{fold}_seed{seed}/K.json'
                if not k.exists():k.write_text('{"fixture_only":true}')
                for arm in ('A','E1','E2','E3','E4','F','K','N','S','U'):
                    c=root/f'calibration/fold{fold}_seed{seed}_{arm}.json';c.parent.mkdir(exist_ok=True)
                    if not c.exists():c.write_text('{"fixture_only":true}')
        recovery=root/'pilot/fit_recovery/receipt.json';recovery.parent.mkdir(parents=True,exist_ok=True)
        if not recovery.exists():recovery.write_text('{"fixture_only":true,"status":"pass"}')
        for name in ('pilot_check.json','production_complete.json','pilot_divergence.json'):
            if not (root/'review'/name).exists():(root/'review'/name).write_text('{"fixture_only":true,"status":"pass"}')
        P=root;OUT=root/'review' 
        result=package(fixture_only=True)
        # The receipt is explicitly a fixture, never a production completion marker.
        (root/'ARCHIVE_VERIFIED.json').unlink()
        result['fixture']=True
        return result
    finally:P,OUT=oldp,oldo
