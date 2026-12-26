"""Run the portable support verifier without network or project mounts."""
import json,shutil,subprocess,sys,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT/'phase5b_runner/src'))
import context5b,fit_stage5b,store5b

def main():
    ctx=context5b.Context();fits=fit_stage5b.FitStages(ROOT,ctx.guard);fits._verify_design()
    with tempfile.TemporaryDirectory(prefix='phase5b-support-',dir=ROOT/'tmp') as td:
        isolated=Path(td)/'review';isolated.mkdir()
        for src,name in ((HERE/'offline_support_verify.py','verify.py'),(HERE/'state_and_pair_addendum.json','addendum.json'),(HERE/'support_sufficient/arrays.npz','support.npz')):shutil.copyfile(src,isolated/name)
        home=Path.home();venv=home/'.venvs/btc-spot-experts';conda=home/'miniconda3/envs/signlang'
        cmd=['bwrap','--unshare-all','--die-with-parent','--ro-bind','/usr','/usr','--ro-bind','/bin','/bin','--ro-bind','/lib','/lib','--ro-bind','/lib64','/lib64','--ro-bind','/etc','/etc','--dir','/home','--dir',str(home),'--dir',str(home/'.venvs'),'--ro-bind',str(venv),str(venv),'--dir',str(home/'miniconda3'),'--dir',str(home/'miniconda3/envs'),'--ro-bind',str(conda),str(conda),'--ro-bind',str(isolated),'/review','--tmpfs','/tmp','--proc','/proc','--dev','/dev','--chdir','/review','--setenv','HOME','/tmp','--setenv','PATH','/usr/bin:/bin','--',str(venv/'bin/python'),'-I','-B','/review/verify.py','/review/addendum.json','/review/support.npz']
        p=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,timeout=300)
        if p.returncode:raise RuntimeError('independent support verification failed: '+p.stderr[-5000:])
        result=json.loads(p.stdout.splitlines()[-1])
        if result.get('status')!='pass_independent_support_reconstruction' or result.get('injected_support_fault')!='rejected':raise ValueError('incomplete independent support check')
    receipt={'status':'pass_additive_offline_support','design_sha256':fits.design_sha,'addendum_sha256':fit_stage5b.bytes_sha(HERE/'state_and_pair_addendum.json'),'support_sha256':fit_stage5b.bytes_sha(HERE/'support_sufficient/arrays.npz'),'verifier_sha256':fit_stage5b.bytes_sha(HERE/'offline_support_verify.py'),'network_isolation':'bwrap-unshare-all','project_mount':'absent','independent':result,'limits':'Partial evidence only; not full Phase 5B acceptance.'}
    store5b.put_once(HERE/'SUPPORT_OFFLINE_VERIFIED.json',(json.dumps(receipt,sort_keys=True,indent=2)+'\n').encode());print(json.dumps(receipt,sort_keys=True),flush=True)
if __name__=='__main__':main()
