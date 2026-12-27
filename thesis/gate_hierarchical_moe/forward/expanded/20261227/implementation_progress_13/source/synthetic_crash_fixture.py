"""Synthetic-only child used to exercise abrupt cohort interruption."""
import json,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;sys.path.insert(0,str(HERE))
from cohort_engine import CohortEngine
from cohort_loop import panel
from scoped_cohort_journal import ScopedCohortJournal
PY=ROOT.parent/'macrohft_benchmark/.venv311/bin/python'
class Models:
 def infer(self,row):return {'state':[1,0,0,0,0,0],'state_reset':False,'predictions':{'fixture':{'call':1}}}
def quote(t):return {'bid':'100','ask':'102','bid_size':'1','ask_size':'1','mid':'101','exchange_ms':t,'receive_ms':t,'id':t}
def main():
 if Path(sys.executable).resolve()!=PY.resolve() or len(sys.argv)!=2:raise ValueError('invalid synthetic child invocation')
 folder=Path(sys.argv[1]).absolute();signature={'scope':'synthetic_crash_fixture'};j=ScopedCohortJournal(folder,signature,'synthetic');e=CohortEngine(Models(),[0]*3,[1]*3);e.arm('fixture',['fixture']);j.record_arm(e.snapshot(),{'cohort_id':'fixture','roster':['fixture'],'recipe_sha256':'0'*64,'verification_sha256':'1'*64,'initial_wealth':10000});j.start_session()
 try:
  for t in range(0,1800200,100):
   q=quote(t);action,events=e.tick(t,q,lambda:t);flush=bool(action or events or t%1000==0);j.record_cohort(t,q,action,events,e.snapshot() if flush else None,flush)
  j.flush_cohort(e.snapshot())
  if e.cohorts['fixture']['accounts']['fixture'].position!=1:raise ValueError('fixture position not established')
  panel(folder,{'scope':'SYNTHETIC ONLY','last_slot_ms':e.last,'faulted':False,'risk':{'draining':False,'alerts':[]}});print(json.dumps({'status':'synthetic_child_ready','last':e.last}),flush=True)
  while True:time.sleep(60)
 finally:j.close()
if __name__=='__main__':main()
