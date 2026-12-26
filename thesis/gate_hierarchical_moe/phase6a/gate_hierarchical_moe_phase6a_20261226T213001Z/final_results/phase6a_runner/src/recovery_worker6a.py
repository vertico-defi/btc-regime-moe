"""Owned disposable pilot child used only for interruption recovery tests."""
import json,os,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(HERE));import guard_identity6a,pilot6a
if not guard_identity6a.guarded():raise RuntimeError('verified recovery delegation required')
if len(sys.argv)!=2:raise ValueError('recovery directory required')
def event(value):
 print(json.dumps(value),flush=True)
 if value.get('state')==os.environ.get('PHASE6A_INTERRUPT_AT'):
  # The parent controls this pipe and interrupts at the actual atomic boundary.
  sys.stdin.buffer.read(1)
result=pilot6a.run(guard_identity6a.guarded,output=Path(sys.argv[1]),on_event=event);print(json.dumps({'state':'complete','result':result}),flush=True)
