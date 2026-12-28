"""Synthetic accounting and daily-return tests for final report inputs."""
import copy,hashlib,json,math,statistics,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import final_report_metrics as m
from test_final_snapshot_reconcile import fixture,encoded
DAY=86400000

def data():
 old,snap,_=fixture();snap['kind']='final_after_retirement';snap['signature']={'start':10000};snap['checkpoint']['t']=3*DAY+100;snap['events']=[];snap['midnight_marks']=[[DAY,['99','101']],[2*DAY,['100','102']],[3*DAY,['102','104']]]
 for row in snap['rows']:
  row.update(first_decision_utc='1970-01-01T00:00:00+00:00',daily_n=2,annualized_sharpe=None)
  snap['checkpoint']['accounts'][row['account']].update(position=0,pending_side=0,pending_reason=None,gap_ms=None,halted=False,max_drawdown=0.0)
 key='F.42';entry={'key':key,'t':100,'event':'entry','price':100,'qty':1};exit={'key':key,'t':3*DAY+100,'event':'exit','price':104,'equity':10004};snap['events']=[[100,key,json.dumps(entry)],[3*DAY+100,key,json.dumps(exit)]]
 state=snap['checkpoint']['accounts'][key];state.update(cash=10004.0,trades=1,turnover=2)
 row=next(x for x in snap['rows'] if x['account']==key);returns=[10001/10000-1,10003/10001-1];row.update(cash=10004.0,equity=10004.0,gross_return=10004/10000-1,trades=1,turnover=2,annualized_sharpe=math.sqrt(365)*statistics.mean(returns)/statistics.stdev(returns))
 return snap

def run(snapshot):
 raw=encoded(snapshot);manifest={'status':'private_final_snapshot_partial_verification_only','files':{'final_snapshot.json':hashlib.sha256(raw).hexdigest()}};return m.analyze(raw,encoded(manifest))
class Tests(unittest.TestCase):
 def test_daily_marked_returns_and_event_cash(self):
  result=run(data());self.assertEqual(result['status'],'partial_final_metrics_only');self.assertEqual(len(result['groups']),6);self.assertEqual(len(result['daily_returns']),54);returns=[x['return'] for x in result['daily_returns'] if x['account']=='F.42' and x['status']=='valid'];self.assertEqual(len(returns),2);self.assertAlmostEqual(returns[0],10001/10000-1);self.assertAlmostEqual(returns[1],10003/10001-1)
 def test_missing_midnight_never_bridged(self):
  snap=data();snap['midnight_marks'][1][1]=None
  for row in snap['rows']:row['daily_n']=0;row['annualized_sharpe']=None
  result=run(snap);selected=[x for x in result['daily_returns'] if x['account']=='F.42'];self.assertEqual([x['status'] for x in selected],['no_previous_valid_midnight','missing_midnight_mark','no_previous_valid_midnight'])
 def test_bad_cash_or_unbound_manifest_rejected(self):
  snap=data();snap['checkpoint']['accounts']['F.42']['cash']=9999
  with self.assertRaisesRegex(ValueError,'account event or cash'):run(snap)
  raw=encoded(data())
  with self.assertRaisesRegex(ValueError,'unbound final snapshot'):m.analyze(raw,encoded({'status':'private_final_snapshot_partial_verification_only','files':{'final_snapshot.json':'0'*64}}))
if __name__=='__main__':unittest.main()
