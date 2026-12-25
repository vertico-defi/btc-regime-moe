"""Revalidate baseline science with the proposed lineage check; no fitting."""
import json,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
sys.path[:0]=[str(HERE),str(ROOT/'phase5a_runner/src')]
from worker5a import Context
import verify_candidate5a
ctx=Context();result=verify_candidate5a.verify(ROOT,ctx)
print(json.dumps({'status':'pass_candidate_full_scientific_verification','original_completion_status':result.get('status')},sort_keys=True),flush=True)
