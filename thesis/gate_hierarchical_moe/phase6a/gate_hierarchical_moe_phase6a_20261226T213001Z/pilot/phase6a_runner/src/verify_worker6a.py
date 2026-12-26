"""Independently verify the committed final Phase 6A evidence."""
import json,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import final_verify6a,guard_identity6a
print(json.dumps(final_verify6a.run(guard_identity6a.guarded),sort_keys=True),flush=True)
