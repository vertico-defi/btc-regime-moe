"""Retry authorized publication without repeating scientific execution."""
import json,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import guard_identity6a,publish6a
if not guard_identity6a.guarded():raise RuntimeError('verified resource guard required')
for stage in publish6a.STAGES:publish6a.publish(stage,guard_identity6a.guarded)
print(json.dumps({'status':'publication_verified'}),flush=True)
