"""Run with python3 Gate_MoE_Phase1F_Run.zip on the original project machine."""
import argparse, datetime, fcntl, hashlib, json, os, shutil, subprocess, sys, tempfile, time
from pathlib import Path
from zipfile import ZipFile

PREFIX='gate_hierarchical_moe_phase1f_'
E_NAME='gate_hierarchical_moe_phase1e_20261219T191902Z'
def require(ok,why):
    if not ok: raise SystemExit(why)

def install(z,out):
    manifest=json.loads(z.read('INSTALL.json'))
    require(z.testzip() is None and len(z.namelist())==len(manifest)+1,'Damaged installer')
    for name,v in manifest.items():
        p=out/name
        require(not Path(name).is_absolute() and '..' not in Path(name).parts,'Bad path')
        b=z.read(name)
        require(hashlib.sha256(b).hexdigest()==v,name+' checksum failure')
        if name=='__main__.py':p=out/'code/install_phase1f.py'
        p.parent.mkdir(parents=True,exist_ok=True)
        if p.exists():
            require(not p.is_symlink() and p.read_bytes()==b,'Refusing to overwrite changed file '+str(p))
        else:
            p.write_bytes(b)
        if name.endswith('.sh'):p.chmod(0o755)
    subprocess.run(['bash','-n',str(out/'run_phase1f.sh')],check=True)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    modes=parser.add_mutually_exclusive_group()
    modes.add_argument('--test',action='store_true',help='Temporary synthetic tests only, no GitHub or production')
    modes.add_argument('--offline',metavar='PHASE1E_ZIP',help='Verify original aggregate cells in a temporary directory')
    modes.add_argument('--status',action='store_true')
    modes.add_argument('--retry-github',action='store_true')
    modes.add_argument('--foreground',action='store_true')
    args=parser.parse_args()
    require(sys.version_info>=(3,9),'Use Python 3.9 or later')
    require(not sys.flags.optimize,'Do not disable assertions')
    bundle=Path(sys.argv[0]).resolve()
    signature=hashlib.sha256(bundle.read_bytes()).hexdigest()
    exp=Path.home()/'TradingUni/experiments'
    py=exp/'macrohft_benchmark/.venv311/bin/python'
    if 'PHASE1F_PYTHON' in os.environ: py=Path(os.environ['PHASE1F_PYTHON']).absolute()
    if not py.is_file(): py=Path(sys.executable)
    env=dict(os.environ,PHASE1F_PYTHON=str(py),PYTHONDONTWRITEBYTECODE='1',
             OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',OMP_NUM_THREADS='1',
             NUMEXPR_NUM_THREADS='1',CUDA_VISIBLE_DEVICES='')
    with ZipFile(bundle) as z:
        if args.test or args.offline:
            with tempfile.TemporaryDirectory() as td:
                p=Path(td)
                install(z,p)
                if args.test:
                    subprocess.run(['bash','run_phase1f.sh','--test'],cwd=p,env=env,check=True)
                else:
                    subprocess.run([str(py),'-B','code/provenance.py',str(Path(args.offline).resolve()),'audit'],
                                   cwd=p,env=env,check=True)
                    print((p/'audit/paired.csv').read_text())
                return
        require(exp.is_dir() and (exp/E_NAME).is_dir(),'Original Phase 1E directory required: '+str(exp/E_NAME))
        with (exp/'.phase1f_install.lock').open('a') as lock:
            fcntl.flock(lock,fcntl.LOCK_EX)
            prior=[p for p in exp.glob(PREFIX+'*') if p.is_dir() and not p.is_symlink()
                   and (p/'INSTALL_ID').is_file() and (p/'INSTALL_ID').read_text().strip()==signature]
            require(len(prior)<2,'Multiple compatible runs, inspect before resuming')
            if not prior:
                require(not (args.status or args.retry_github),'No installed run from this bundle yet')
                stamp=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')
                work=exp/(PREFIX+stamp)
                work.mkdir()
                install(z,work)
                (work/'INSTALL_ID').write_text(signature+'\n')
            else:
                work=prior[0]
                if not args.status:install(z,work)
    print('Experiment directory',work,flush=True)
    print('Monitor with  tail -n 40 -F "'+str(work/'run.log')+'"',flush=True)
    command=['bash','run_phase1f.sh']
    if args.status or args.retry_github:
        command+=['--status' if args.status else '--retry-github']
        raise SystemExit(subprocess.call(command,cwd=work,env=env))
    if args.foreground:
        raise SystemExit(subprocess.call(command,cwd=work,env=env))
    with (work/'run.log').open('ab') as log:
        proc=subprocess.Popen(command,cwd=work,env=env,start_new_session=True,stdin=subprocess.DEVNULL,
                              stdout=log,stderr=subprocess.STDOUT)
    time.sleep(2)
    if proc.poll() is not None:
        print((work/'run.log').read_text()[-1600:])
        raise SystemExit(proc.returncode)
    print('Supervisor started with PID',proc.pid,'Check status.json for the active stage.')
    print('Production requires verified original paths and a passing historical pilot.')
    print('GitHub delivery is confirmed only by github_status.json with a verified remote commit.')

if __name__=='__main__':main()
