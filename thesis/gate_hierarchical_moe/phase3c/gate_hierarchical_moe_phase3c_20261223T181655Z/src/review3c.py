"""Produce a local-only compact review, check it from a new directory."""
import csv, json, os, shutil, tempfile, subprocess, sys, zipfile
from pathlib import Path
import numpy as np
from archives3c import check_zip, require, SEEDS, sha, digest
from inputs3c import ident, write, KIT, ROOT, obj
import stats3c, episodes3c, diagnostics3c

ZIP_NAME='phase3c_diagnostics_review_small.zip'
CELLS=[ident(f,s) for f in (1,2,3) for s in SEEDS]
def validate(root,local=False):
    out=root/'review'/'tables'
    counts=stats3c.summarize(root,out,verify=True)
    stats3c.check_native(out)
    with (out/'annual.csv').open() as fp:
        annual={(ident(int(r['year'])-2022,int(r['seed'])),r['policy']):r for r in csv.DictReader(fp)}
    require(len(annual)==396,'annual check')
    hits=np.zeros(3,dtype=np.int64)
    for name in CELLS:
        base=root/'cells'/name;diag=base/'diagnostics'
        episodes3c.verify_tables(diag)
        diagnostics3c.verify_tables(diag)
        with (diag/'policy_exposure.csv').open() as fp:
            for r in csv.DictReader(fp):
                a=annual[name,r['policy']]
                require(abs(float(a['gross_return'])+1-float(r['terminal']))<=2e-10 and float(a['turnover'])==2*int(r['fills']),'ledger summary mismatch')
                if r['policy']=='N@native':hits+=[int(r[k]) for k in ('hit','timeout','gap')]
        if local:
            check_cell(root,name)
    require(hits.tolist()==[18008,61446,419],'inherited N exit partition')
    paired=obj(root/'native_replication.json')['paired']
    with (out/'contrasts.csv').open() as fp:records={(r['contrast'],int(r['block_days'])):r for r in csv.DictReader(fp)}
    for r in paired:
        key='-'.join(k+'@native' for k in r['contrast'].split('-'))
        row=records[key,r['block_days']]
        for x,y in [('estimate','estimate'),('lower','lo'),('upper','hi'),('valid_draws','valid')]:
            require(abs(float(r[x])-float(row[y]))<=2e-10,'original paired replication')
    return counts

def check_cell(root,name):
    from replays3c import old_path
    base=root/'cells'/name
    m=obj(base/'CELL.json')
    require(m['cell']==name and m['seal']==sha(root/'CONFIG_FROZEN.json'),'cell identity')
    require(m['files']==cell_files(base),'cell digest or file set')
    require({p.stem for p in (base/'receipts').glob('*.json')}==set(stats3c.policies()),'receipt keys')
    for policy in stats3c.policies():
        receipt=obj(base/'receipts'/(policy+'.json'))
        require(receipt['policy']==policy and receipt['seal']==m['seal'] and receipt['verified']['status']=='pass'
                and ident(receipt['fold'],receipt['seed'])==name,'policy receipt')
        dest=old_path(receipt['fold'],receipt['seed'],policy.split('@')[0]) if receipt['source']=='verified_reuse' else base/'accounts'/policy
        r=obj(dest/'COMPLETE.json')
        require(sha(dest/'COMMIT.json')==receipt['receipt'] and sha(dest/'COMPLETE.json')==obj(dest/'COMMIT.json')['account_sha256']
                and sha(dest/'decision_trace.npz')==r['trace_sha256'],'account changed')
    return True

def cell_files(base):
    paths=[base/'economics.npz',*base.glob('diagnostics/*.csv'),*base.glob('receipts/*.json'),*base.glob('private_episodes/*.csv.gz')]
    return {p.relative_to(base).as_posix():sha(p) for p in sorted(paths)}
def science_files(root):
    paths=[root/'DESIGN_FROZEN.json',root/'CONFIG_FROZEN.json',root/'native_replication.json',root/'pilot_check.json',root/'test_receipt.json']
    paths.extend(root/'cells'/n/'CELL.json' for n in CELLS)
    paths.extend((root/'review').glob('tables/*.csv'))
    paths.extend((root/'review').glob('figures/*.pdf'))
    paths.extend(root/'review'/n for n in ('standalone.pdf','REPORT.md','results_section.tex','standalone.tex','REPRODUCE.md'))
    return {p.relative_to(root).as_posix():sha(p) for p in paths}

def offline(root):
    import report3c
    counts=validate(root)
    report3c.verify_text(root,root/'review')
    report3c.compile_tex(root/'review')
    print('OFFLINE_RECOMPUTATION_OK',json.dumps(counts))

def verify_archive(path):
    with zipfile.ZipFile(path) as z, tempfile.TemporaryDirectory(dir=ROOT) as td:
        count=check_zip(z)
        z.extractall(td)
        p=Path(td)
        # Compare extracted study code with the reviewed implementation before execution.
        require({q.name:sha(q) for q in (p/'src').glob('*.py')}=={q.name:sha(q) for q in (KIT/'src').glob('*.py')},'review code differs')
        result=subprocess.run([sys.executable,'-B',str(p/'src'/'review3c.py')],cwd=td,env={**os.environ,'PYTHONPATH':'','MPLCONFIGDIR':str(p/'plot_cache')},check=True,capture_output=True,text=True)
        require('OFFLINE_RECOMPUTATION_OK' in result.stdout,'offline verification')
    return dict(status='pass',archive=str(path),sha256=sha(path),bytes=path.stat().st_size,members=count,crc=True,extraction=True,
                under_10_MiB=path.stat().st_size<10*1024**2,offline=True,latex=True,limits='No reconstruction of raw prices, individual trades or checkpoint forecasts from the compact review.')
def pack():
    science=obj(ROOT/'SCIENCE_COMPLETE.json')
    require(science['files']==science_files(ROOT),'science outputs changed')
    selected={k:ROOT/k for k in science['files'] if not k.endswith('CELL.json')}
    selected.update({'src/'+p.name:p for p in (KIT/'src').glob('*.py')})
    selected['Gate_MoE_Phase3C_Codex.md']=KIT/'Gate_MoE_Phase3C_Codex.md'
    for name in CELLS:
        base=ROOT/'cells'/name
        for p in [base/'economics.npz',*base.glob('diagnostics/*.csv')]:
            selected[p.relative_to(ROOT).as_posix()]=p
    # Public pilot summary in the portable file. Exclude the individual divergence origin.
    selected.pop('pilot_check.json')
    members={k:p.read_bytes() for k,p in selected.items()}
    pilot=obj(ROOT/'pilot_check.json');pilot.pop('first_difference',None)
    members['pilot_summary.json']=json.dumps(pilot,sort_keys=True).encode()
    members['summary.json']=json.dumps({k:v for k,v in science.items() if k!='files'},sort_keys=True).encode()
    for k,data in members.items():
        if k.endswith(('.md','.tex','.json','.csv','.py')):
            require(str(Path.home()).encode()+b'/' not in data and b'\0' not in data,'private path or binary in '+k)
    members['MANIFEST.json']=json.dumps([{'path':k,'bytes':len(v),'sha256':digest(v)} for k,v in sorted(members.items())],indent=2).encode()
    output=ROOT/ZIP_NAME;tmp=ROOT/(ZIP_NAME+'.building')
    with zipfile.ZipFile(tmp,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for k,v in sorted(members.items()):z.writestr(k,v)
    receipt=verify_archive(tmp)
    os.replace(tmp,output);receipt['archive']=str(output)
    write(ROOT/'ARCHIVE_VERIFIED.json',receipt)
    return receipt
if __name__=='__main__': offline(Path(__file__).resolve().parents[1])
