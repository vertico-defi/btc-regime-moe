"""Disposable child of the guarded worker for actual pilot recovery testing."""
import json,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(HERE))
import parent_audit5c as auth,pilot5c,scope5c
if __name__=='__main__':
 if len(sys.argv)!=3 or not auth.guarded():raise RuntimeError('invalid recovery worker')
 root=Path(sys.argv[1]).resolve(strict=True);scope5c.fixture(root)
 result=pilot5c.run(root,auth.guarded,output=Path(sys.argv[2]),on_progress=lambda x:print(json.dumps(x),flush=True));print(json.dumps({'state':'complete','result':result}),flush=True)
