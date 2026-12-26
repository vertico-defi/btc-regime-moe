"""Run the additive diagnostics under the unchanged production resource guard."""
import fcntl, os, signal, sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
SRC=ROOT/'phase5b_runner/src'
sys.path.insert(0,str(SRC))
import supervisor5b as sup
g=sup.g

def main():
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
        workers={(): 'worker.py', ('verify-inspection',): 'inspection_verify_worker.py', ('verify-diagnostics',): 'verify_addendum_worker.py', ('support-evidence',): 'support_evidence_worker.py', ('verify-support-offline',): 'support_offline_worker.py', ('report',): 'report_addendum_worker.py', ('archive',): 'archive_addendum_worker.py', ('score-reasons',): 'score_reasons_worker.py', ('match-evidence',): 'match_evidence_worker.py'}
        if tuple(sys.argv[1:]) not in workers: raise ValueError('unsupported guarded addendum')
        worker=workers[tuple(sys.argv[1:])]
        io=g._idle_io(); args=[str(sup.PYTHON),'-I','-B',str(HERE/worker)]
        return g.monitor(sup.StrictProbe(ROOT,ROOT.parent),g.Journal(ROOT,'diagnostic_addendum',bool(io)),lambda:sup.launch(args,lock.fileno(),io),lambda:bool(stop))

if __name__=='__main__': raise SystemExit(main())
