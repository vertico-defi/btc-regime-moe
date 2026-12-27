import json,subprocess,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from journal import Journal
from inspect_fixture import inspect
ROOT=Path(__file__).resolve().parents[1]

class InspectTest(unittest.TestCase):
 def test_exact_timestamp_policy_and_next_slot(self):
  base=ROOT/'tmp/synthetic';base.mkdir(parents=True,exist_ok=True)
  with tempfile.TemporaryDirectory(dir=base) as d:
   j=Journal(Path(d),{'id':'inspection'},'synthetic');q={'bid':'100','ask':'102','bid_size':'1','ask_size':'2','exchange_ms':100,'receive_ms':100,'id':1};a={'features':{'X0':[1]},'state':[1,0,0,0,0,0],'state_reset':True,'predictions':{'alpha':{'call':1}},'prepared_entry_intents':{'alpha':1},'on_time':True,'risk_allowed':True};j.record(100,q,a,[{'account':'alpha','event':'signal'}],{'timestamp_ms':100},True)
   q={**q,'exchange_ms':200,'receive_ms':200,'id':2};j.record(200,q,None,[{'account':'alpha','event':'entry'}],{'timestamp_ms':200},True)
   result=inspect(Path(d),'alpha',100);self.assertEqual(result['prediction']['call'],1);self.assertEqual([x['event'] for x in result['events']],['signal','entry']);self.assertEqual(result['next_slot_quote'][2],'2')
   out=subprocess.check_output([sys.executable,'-I','-B',str(ROOT/'src/inspect_fixture.py'),d,'alpha','--timestamp-ms','100']);self.assertEqual(json.loads(out)['prediction']['call'],1)
   with self.assertRaises(ValueError):inspect(Path(d),'missing',100)
   j.close()

if __name__=='__main__':unittest.main()
