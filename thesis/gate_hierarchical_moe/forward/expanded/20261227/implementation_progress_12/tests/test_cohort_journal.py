import copy,fcntl,json,os,pty,select,struct,subprocess,sys,tempfile,termios,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from cohort_engine import CohortEngine
from cohort_journal import CohortJournal,account_id
from dashboard_fixture import open_database,sample
ROOT=Path(__file__).resolve().parents[1]

class Models:
 def infer(self,row):return {'state':[1,0,0,0,0,0],'state_reset':False,'predictions':{'a':{'call':1},'b':{'call':-1}}}
def quote(t):return {'bid':'100','ask':'102','bid_size':'1','ask_size':'2','mid':'101','exchange_ms':t,'receive_ms':t,'id':t}
def plan(cid):return {'cohort_id':cid,'roster':['a','b'],'recipe_sha256':'0'*64,'verification_sha256':'1'*64,'initial_wealth':10000}

class CohortJournalTest(unittest.TestCase):
 def test_atomic_addition_recovery_and_viewer(self):
  base=ROOT/'tmp/synthetic';base.mkdir(parents=True,exist_ok=True)
  with tempfile.TemporaryDirectory(dir=base) as d:
   folder=Path(d);e=CohortEngine(Models(),[0]*3,[1]*3);j=CohortJournal(folder,{'id':'synthetic-cohorts'},'synthetic');e.arm('first',['a','b']);j.record_arm(e.snapshot(),plan('first'))
   for t in range(0,1800200,100):
    q=quote(t);action,events=e.tick(t,q,lambda:t);flush=bool(action or events or t%1000==0);j.record_cohort(t,q,action,events,e.snapshot() if flush else None,flush)
   j.flush_cohort(e.snapshot());before=e.snapshot()['cohorts']['first'];e.arm('second',['a','b']);j.close()
   j=CohortJournal(folder,{'id':'synthetic-cohorts'},'synthetic');self.assertNotIn('second',j.restored_cohorts['pending']);e=CohortEngine(Models(),[0]*3,[1]*3,restored=j.restored_cohorts);e.arm('second',['a','b']);bad=copy.deepcopy(e.snapshot());bad['cohorts']['first']['accounts']['a']['cash']+=1
   with self.assertRaises(ValueError):j.record_arm(bad,plan('second'))
   j.record_arm(e.snapshot(),plan('second'));j.close();j=CohortJournal(folder,{'id':'synthetic-cohorts'},'synthetic');self.assertIn('second',j.restored_cohorts['pending']);self.assertEqual(j.restored_cohorts['cohorts']['first'],before)
   e=CohortEngine(Models(),[0]*3,[1]*3,restored=j.restored_cohorts)
   for t in range(1800200,3660100,100):
    q=quote(t);action,events=e.tick(t,q,lambda:t);flush=bool(action or events or t%1000==0);j.record_cohort(t,q,action,events,e.snapshot() if flush else None,flush)
   self.assertEqual(e.cohorts['second']['t0'],3660000);self.assertEqual(len(e.cohorts),2);self.assertNotEqual(account_id('first','a'),account_id('second','a'))
   db=open_database(folder)
   try:self.assertEqual(sample(db)['accounts'],4)
   finally:db.close()
   master,slave=pty.openpty();fcntl.ioctl(slave,termios.TIOCSWINSZ,struct.pack('HHHH',24,100,0,0));proc=subprocess.Popen([sys.executable,'-I','-B',str(ROOT/'src/cohort_dashboard.py'),d],stdin=slave,stdout=slave,stderr=slave,env={**os.environ,'TERM':'xterm'});os.close(slave)
   try:
    ready,_,_=select.select([master],[],[],5);self.assertTrue(ready);os.read(master,65536);os.write(master,b'q');self.assertEqual(proc.wait(timeout=5),0)
    t=3660100;q=quote(t);action,events=e.tick(t,q,lambda:t);j.record_cohort(t,q,action,events,e.snapshot(),True);self.assertEqual(j.last,t)
   finally:
    if proc.poll() is None:proc.terminate();proc.wait(timeout=5)
    os.close(master);j.close()
   out=subprocess.check_output([sys.executable,'-I','-B',str(ROOT/'src/cohort_dashboard.py'),d,'--json-once']);view=json.loads(out);self.assertEqual(view['scope'],'SYNTHETIC COHORT VIEWER');self.assertEqual(view['accounts'],4)
   out=subprocess.check_output([str(ROOT/'moe'),'view','--fixture',d,'--once','--focus','a']);view=json.loads(out);self.assertEqual(view['matched'],2);self.assertNotIn('roster',view['cohorts']['first'])
   out=subprocess.check_output([str(ROOT/'moe'),'trace','--fixture',d,'--account','a','--cohort','first','--last','1']);self.assertEqual(len(json.loads(out)['records']),1)
   out=subprocess.check_output([str(ROOT/'moe'),'compare','--fixture',d,'--left','a','--right','b','--cohort','first','--changed-only','--last','1']);self.assertTrue(json.loads(out)['records'][0]['calls_differ'])
   out=subprocess.check_output([str(ROOT/'moe'),'report','--fixture',d]);report=json.loads(out);self.assertEqual(len(report['accounts']),4);self.assertEqual(len(report['cohort_review_schedule']),2);self.assertEqual(report['cohort_review_schedule'][0]['quality_30_day_ms']-report['cohort_review_schedule'][0]['t0_ms'],30*86400000)
   (folder/'worker.log').write_text('synthetic log only\n');out=subprocess.check_output([str(ROOT/'moe'),'logs','--fixture',d]);self.assertEqual(out,b'synthetic log only\n')

if __name__=='__main__':unittest.main()
