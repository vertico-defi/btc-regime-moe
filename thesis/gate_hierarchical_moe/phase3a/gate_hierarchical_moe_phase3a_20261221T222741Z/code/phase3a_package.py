"""Atomically create and independently verify the private Phase 3A review."""
import hashlib,json,os,shutil,stat,subprocess,sys,tempfile
from pathlib import Path,PurePosixPath
from zipfile import ZipFile,ZIP_DEFLATED
P=Path(__file__).resolve().parent.parent
OUT=P/'review'
NAME='phase3a_four_expert_review_small.zip'
REQUIRED={'REPORT.md','results_section.tex','standalone.tex','annual_metrics.csv','linked_metrics.csv','annual_means.csv','linked_means.csv','daily_returns.csv.gz','paired.csv','paired_seed_year.csv','single_day_influence.csv','entry_groups.csv','forecast_scores.csv','reliability.csv','match_summary.csv','trade_matching.csv','diversity.csv','routing.csv','influence.csv','context.csv','EVALUATION_COMMIT.json'}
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
def package():
    checks=json.loads((OUT/'EVALUATION_COMMIT.json').read_text())
    if checks.get('status')!='pass' or any(checks.get(k)!=v for k,v in [('annual_accounts',90),('linked_accounts',30),('daily_rows',32880)]):raise ValueError('evaluation incomplete')
    missing=sorted(x for x in REQUIRED if not (OUT/x).is_file())
    if missing:raise FileNotFoundError('missing review files '+str(missing))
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
        P=root;OUT=root/'review'
        result=package()
        # The receipt is explicitly a fixture, never a production completion marker.
        (root/'ARCHIVE_VERIFIED.json').unlink()
        result['fixture']=True
        return result
    finally:P,OUT=oldp,oldo
