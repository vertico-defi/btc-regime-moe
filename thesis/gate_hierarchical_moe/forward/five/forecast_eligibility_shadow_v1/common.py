"""Bindings and private-output confines for a prospective forecast-only comparison."""
from pathlib import Path
import hashlib,json,os,sys
HERE=Path(__file__).resolve().parent
BASE=HERE.parent
ROOT=BASE.parents[1]
PRIOR=BASE/'recorder_continuity_20261231T112057Z'
PREV=BASE/'recorder_recovery_20261230T202604Z'
PUB='thesis/gate_hierarchical_moe/forward/five/'
REFERENCE='8a056581a11adce6b6ee30ad5780d33f5e281cef'
MIB=1024**2
ROSTER=('VOL','NET','FIX','GATE','REG')
def require(test,reason):
    if not test:raise ValueError(reason)
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def paths():
    for d in (PRIOR,PREV,ROOT/'experiments/gate_moe_forward_five/src',ROOT/'experiments/gate_moe_forward_expanded/src',BASE/'eligibility_review'):
        if str(d) not in sys.path:sys.path.append(str(d))
def models():
    paths()
    import arm
    return arm.bind(ROOT).load()
def ordinary(x):
    if isinstance(x,dict):return {k:ordinary(v) for k,v in x.items()}
    if isinstance(x,(tuple,list)):return [ordinary(v) for v in x]
    return x.tolist() if hasattr(x,'tolist') else x
def encoded(x):return json.dumps(ordinary(x),sort_keys=True,allow_nan=False,separators=(',',':')).encode()
def write_new(path,x):
    with path.open('xb') as f:f.write(encoded(x)+b'\n');f.flush();os.fsync(f.fileno())
def allocated(d):
    return sum(p.stat().st_blocks*512 for p in (d,*d.rglob('*')) if p.exists())
def bind_parent(expected):
    """Stop our disposable process if its known parent dies, including during startup."""
    import ctypes,signal
    require(type(expected) is int and expected>1,'missing disposable parent identity')
    libc=ctypes.CDLL(None,use_errno=True)
    require(libc.prctl(1,signal.SIGTERM,0,0,0)==0 and os.getppid()==expected,'disposable parent already lost')
