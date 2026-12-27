import json,subprocess,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from account import Account
from journal import Journal
import performance_fixture as p
ROOT=Path(__file__).resolve().parents[1]

class PerformanceTest(unittest.TestCase):
 def test_undefined_sharpe_and_exact_midnight_return(self):
  base=ROOT/'tmp/synthetic';base.mkdir(parents=True,exist_ok=True)
  with tempfile.TemporaryDirectory(dir=base) as d:
   a=Account();j=Journal(Path(d),{'id':'performance'},'synthetic')
   for t,bid,ask,signal in ((0,'100','102',1),(100,'100','102',None),(86400000,'110','112',None)):
    q={'bid':bid,'ask':ask,'bid_size':'1','ask_size':'1','exchange_ms':t,'receive_ms':t,'id':t};mid=str((float(bid)+float(ask))/2);events=a.step(t,mid,signal);state={'timestamp_ms':t,'accounts':{'a':a.to_dict()},'decisions':0,'missed':0,'faulted':False};j.record(t,q,None,[{'account':'a',**v} for v in events],state,True)
   j.close();original=p.SLOTS;p.SLOTS=2
   try:r=p.report(Path(d))['accounts'][0]
   finally:p.SLOTS=original
   self.assertEqual(r['complete_days'],1);self.assertIsNone(r['sharpe']);self.assertTrue(r['fewer_than_30_returns']);self.assertAlmostEqual(r['gross_return'],10/101)
   out=subprocess.check_output([sys.executable,'-I','-B',str(ROOT/'src/performance_fixture.py'),d]);self.assertEqual(len(json.loads(out)['accounts']),1)

if __name__=='__main__':unittest.main()
