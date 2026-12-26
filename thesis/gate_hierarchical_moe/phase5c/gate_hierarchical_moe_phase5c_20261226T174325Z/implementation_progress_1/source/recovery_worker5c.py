"""Disposable child of the guarded worker for actual pilot recovery testing."""
import json,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(HERE))
import parent_audit5c as auth,pilot5c
if __name__=='__main__':
 if len(sys.argv)!=2 or not auth.guarded():raise RuntimeError('invalid recovery worker')
 result=pilot5c.run(ROOT,auth.guarded,output=Path(sys.argv[1]),on_progress=lambda x:print(json.dumps(x),flush=True));print(json.dumps({'state':'complete','result':result}),flush=True)
