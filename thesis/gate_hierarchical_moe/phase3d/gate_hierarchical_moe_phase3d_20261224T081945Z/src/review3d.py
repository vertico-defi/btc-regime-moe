"""Portable aggregate recheck. Run after clean extraction as python3 -B src/review3d.py."""
import json,sys,os,tempfile,subprocess,zipfile
from pathlib import Path
from inputs3d import ROOT,KIT,SEEDS,sha,obj,require,write,encode,ident,digest
from archives3d import check_zip
import execution3d as ex
import stats3d as st
import diagnostics3d as diag
import report3d as report

NAME='phase3d_entry_value_review_small.zip'
REPORTS=['standalone.tex','results_section.tex','standalone.pdf','REPORT.md','REPRODUCE.md']
def verify_aggregates(root,build=False):
    for f in ex.FOLDS:
        for s in SEEDS:
            key=ident(f,s)
            ex.verify_model(obj(root/'models'/(key+'.json')),f,s)
            diag.verify(root/'cells'/key/'diagnostics')
    counts=st.summarize(root,verify=True)
    st.check_native(root/'review'/'tables')
    report.verify_text(root)
    if build:report.compile_tex(root/'review')
    return counts

def selected(root):
    paths=[root/k for k in ('DESIGN_FROZEN.json','CONFIG_FROZEN.json','test_receipt.json','pilot_check.json')]
    for key in ex.CELLS:
        base=root/'cells'/key
        paths.extend([root/'models'/(key+'.json'),base/'economics.npz'])
        paths.extend(base/'diagnostics'/(k+'.csv') for k in ('policy_exposure','exit_classes','outcome_classes','pair_calls',
                     'entry_matching','entry_contributions','episode_summary','episode_direction','value_bins','value_groups','support'))
    paths.extend(root/'review'/k for k in REPORTS)
    paths.extend(root/'review'/'figures'/(k+'.pdf') for k in report.PLOTS)
    paths.extend(root/'review'/'tables'/(k+'.csv') for k in ('annual','linked','seed_summary','sensitivity','contrasts'))
    require(all(p.resolve().is_relative_to(root.resolve()) and not p.is_symlink() for p in paths),'unsafe archive input')
    return {p.relative_to(root).as_posix():p for p in paths}

def science_files(root):
    paths=selected(root)
    for k in ex.CELLS:
        paths['cells/'+k+'/CELL.json']=root/'cells'/k/'CELL.json'
    return {k:sha(p) for k,p in paths.items()}

def offline(path):
    root=path.resolve()
    files={p.relative_to(root).as_posix():p for p in root.rglob('*') if p.is_file()}
    manifest=obj(root/'MANIFEST.json')
    require(set(files)=={r['path'] for r in manifest}|{'MANIFEST.json'} and len(files)==len(manifest)+1,'offline keys')
    for r in manifest:
        p=files[r['path']]
        require(not p.is_symlink() and p.stat().st_size==r['bytes'] and sha(p)==r['sha256'],'offline payload')
    design=obj(root/'DESIGN_FROZEN.json')
    require(design['code']=={k:sha(p) for k,p in files.items() if k.startswith('src/')},'offline implementation')
    require(design['protocol']==sha(root/'Gate_MoE_Phase3D_Codex.md') and design['registry']==obj(root/'registry.json'),'offline design')
    config=obj(root/'CONFIG_FROZEN.json')
    require(config['design']==sha(root/'DESIGN_FROZEN.json') and config['pilot']==sha(root/'pilot_check.json'),'config')
    counts=verify_aggregates(root)
    require(counts==obj(root/'summary.json')['counts'],'offline counts')
    # Recompile outside the extracted tree so repeated checks remain read-only.
    import shutil
    with tempfile.TemporaryDirectory() as d:
        dest=Path(d)/'review'
        shutil.copytree(root/'review',dest)
        report.compile_tex(dest)
    print('OFFLINE_3D_VERIFIED',json.dumps(counts))

def verify_archive(path):
    with zipfile.ZipFile(path) as z, tempfile.TemporaryDirectory(dir=ROOT/'tmp') as td:
        n=check_zip(z)
        root=Path(td)
        z.extractall(root)
        for k,h in obj(ROOT/'DESIGN_FROZEN.json')['code'].items():
            require(sha(root/k)==h,'unknown source '+k)
        require({p.relative_to(root).as_posix() for p in (root/'src').rglob('*') if p.is_file()}==set(obj(ROOT/'DESIGN_FROZEN.json')['code']),'code extras')
        p=subprocess.run([sys.executable,'-B',str(root/'src'/'review3d.py')],cwd=root,env={**os.environ,'PYTHONPATH':''},
                         capture_output=True,text=True)
        require(p.returncode==0 and 'OFFLINE_3D_VERIFIED' in p.stdout, 'offline failure '+p.stderr[-1400:])
    return dict(status='pass',archive=str(path),bytes=path.stat().st_size,members=n,crc=True,extraction=True,
                offline=True,latex=True,under_10_MiB=path.stat().st_size<10*1024**2,sha256=sha(path),
                limits='No raw price, original per-origin order or checkpoint forecast reconstruction from aggregates.')

def pack():
    science=obj(ROOT/'SCIENCE_COMPLETE.json')
    require(science['files']==science_files(ROOT),'science outputs changed')
    members={k:p.read_bytes() for k,p in selected(ROOT).items()}
    for p in (KIT/'src').glob('*.py'):members['src/'+p.name]=p.read_bytes()
    for k in ['Gate_MoE_Phase3D_Codex.md','registry.json']: members[k]=(KIT/k).read_bytes()
    members['summary.json']=encode({k:v for k,v in science.items() if k!='files'})
    for k,b in members.items():
        if k.endswith(('.md','.json','.csv','.py','.tex')):
            require(str(Path.home()).encode()+b'/' not in b and b'\x00' not in b,'private location or binary '+k)
    members['MANIFEST.json']=encode([dict(path=k,bytes=len(b),sha256=digest(b)) for k,b in sorted(members.items())])
    path=ROOT/NAME
    if not path.exists():
        pending=ROOT/(NAME+'.building')
        with zipfile.ZipFile(pending,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=8) as z:
            for k,b in sorted(members.items()):z.writestr(k,b)
        with pending.open('rb') as fp:os.fsync(fp.fileno())
        os.replace(pending,path)
    with zipfile.ZipFile(path) as z:
        require(set(z.namelist())==set(members) and all(z.read(k)==b for k,b in members.items()),'stale archive')
    return verify_archive(path)

if __name__=='__main__': offline(Path(__file__).resolve().parents[1])
