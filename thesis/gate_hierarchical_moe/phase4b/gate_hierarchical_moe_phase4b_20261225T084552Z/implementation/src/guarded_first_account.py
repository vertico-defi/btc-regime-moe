import fcntl,os,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import guard4b as g
root=Path(__file__).resolve().parents[2];kit=root/'phase4b_runner'
os.environ.update(OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',NUMEXPR_NUM_THREADS='1',PYTHONDONTWRITEBYTECODE='1',CUDA_VISIBLE_DEVICES='',PYTHONNOUSERSITE='1')
for k in ('PYTHONPATH','PYTHONHOME','PYTHONOPTIMIZE'):os.environ.pop(k,None)
g._prepare(root)
with g._open(root/'guard.lock') as lock:
 fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);io=g._idle_io();args=[sys.executable,'-I','-B',str(kit/'src/real_account_check.py'),'--first']
 sys.exit(g.monitor(g.Probe(root,root.parent),g.Journal(root,'preflight',bool(io)),lambda:g._launch(args,kit,lock.fileno(),io),lambda:False))
