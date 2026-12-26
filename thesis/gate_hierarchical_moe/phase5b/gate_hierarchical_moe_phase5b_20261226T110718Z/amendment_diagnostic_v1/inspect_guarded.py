"""Additive standalone launcher for the unmodified Phase 5B inspector."""
import fcntl, os, signal, sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT/'phase5b_runner/src'))
import inspect5b, supervisor5b as sup
g=sup.g

def main():
    inspect5b.parse(sys.argv[1:]) # Reject reserved timestamps before the guard opens data.
    os.umask(0o077)
    for k in ('OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS','NUMEXPR_NUM_THREADS','ARROW_NUM_THREADS'): os.environ[k]='1'
    os.environ.update(PYTHONDONTWRITEBYTECODE='1',CUDA_VISIBLE_DEVICES='',PYTHONNOUSERSITE='1')
    for k in ('PYTHONPATH','PYTHONHOME','PYTHONOPTIMIZE'): os.environ.pop(k,None)
    g._prepare(ROOT)
    with g._open(ROOT/'guard.lock') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        stop=[]
        def stopped(sig,frame): stop.append(sig)
        signal.signal(signal.SIGTERM,stopped); signal.signal(signal.SIGINT,stopped)
        io=g._idle_io(); args=[str(sup.PYTHON),'-I','-B',str(HERE/'inspect_worker.py'),*sys.argv[1:]]
        return g.monitor(sup.StrictProbe(ROOT,ROOT.parent),g.Journal(ROOT,'inspection_addendum',bool(io)),lambda:sup.launch(args,lock.fileno(),io),lambda:bool(stop))

if __name__=='__main__': raise SystemExit(main())
