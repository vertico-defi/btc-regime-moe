"""Guard-owned entry point for the isolated complete synthetic rehearsal."""
import sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(HERE))
import parent_audit5c as auth,rehearsal5c
if __name__=='__main__':
 if not auth.guarded():raise RuntimeError('physical resource guard required')
 print(rehearsal5c.run(ROOT,auth.guarded),flush=True)
