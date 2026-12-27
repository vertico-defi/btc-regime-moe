"""Synthetic-only compact journal child for abrupt-kill verification."""
import json,os,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;sys.path.insert(0,str(HERE))
from cohort_engine import CohortEngine
from compact_recovery_fixture import CompactFixture,encode
from synthetic_crash_fixture import Models,quote
PY=ROOT.parent/'macrohft_benchmark/.venv311/bin/python'
def main():
 if Path(sys.executable).resolve()!=PY.resolve() or len(sys.argv)!=2:raise ValueError('invalid synthetic child invocation')
 folder=Path(sys.argv[1]).absolute();e=CohortEngine(Models(),[0]*3,[1]*3);e.arm('fixture',['fixture']);j=CompactFixture(folder,['fixture'],initial=e.snapshot())
 try:
  for t in range(0,1803500,100):
   q=quote(t);action,events=e.tick(t,q,lambda:t);j.record(t,q,action,events,e.snapshot())
  if j.pending_since_commit or e.cohorts['fixture']['accounts']['fixture'].position!=1:raise ValueError('synthetic checkpoint setup')
  expected=folder/'expected.json';fd=os.open(expected,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
  with os.fdopen(fd,'wb') as f:f.write(encode(e.snapshot()));f.flush();os.fsync(f.fileno())
  t=e.last+100;q=quote(t);action,events=e.tick(t,q,lambda:t);j.record(t,q,action,events,e.snapshot());print(json.dumps({'status':'synthetic_compact_ready','uncommitted_ms':t}),flush=True)
  while True:time.sleep(60)
 finally:j.close()
if __name__=='__main__':main()
