"""Synthetic checks for the original-cohort final reconciliation component."""
import copy,hashlib,json,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import final_snapshot_reconcile as r

def encoded(x):return json.dumps(x,sort_keys=True,separators=(',',':')).encode()
def fixture():
 accounts={k:{'start':10000,'cash':10000.0,'trades':0,'turnover':0} for k in r.KEYS}
 rows=[{'account':k,'first_decision_utc':'2026-01-01T00:00:00+00:00','cash':10000.0,'equity':10000.0,'gross_return':0.0,'max_drawdown':0.0,'trades':0,'turnover':0} for k in sorted(r.KEYS)]
 old={'kind':'interim_not_final','signature':{'schema':1},'source_code_sha256':{'account.py':'0'*64},'checkpoint':{'t':1000,'missed':0,'accounts':accounts},'events':[],'rows':rows}
 final=copy.deepcopy(old);final['kind']='final_after_retirement';final['checkpoint']['t']=2000;raw=encoded(final['checkpoint']).decode();final['checkpoint_raw']=raw
 receipt={'status':'final_checkpoint_identity_only_not_retirement_proof','cutoff_ms':2000,'checkpoint_sha256':hashlib.sha256(raw.encode()).hexdigest(),'source_sha256':old['source_code_sha256'],'interim_binding':{'snapshot_sha256':hashlib.sha256(encoded(old)).hexdigest(),'cutoff_ms':1000}}
 return old,final,receipt
class Tests(unittest.TestCase):
 def test_valid(self):
  old,final,receipt=fixture();v=r.reconcile(encoded(old),encoded(final),encoded(receipt));self.assertEqual(v['status'],'partial_snapshot_reconciliation_only');self.assertEqual(v['accounts'],18);self.assertEqual(v['new_event_count'],0)
 def test_tampered_checkpoint_and_interim_rejected(self):
  old,final,receipt=fixture();final['checkpoint']['missed']=1
  with self.assertRaisesRegex(ValueError,'checkpoint binding'):r.reconcile(encoded(old),encoded(final),encoded(receipt))
  old,final,receipt=fixture();old['checkpoint']['missed']=1
  with self.assertRaisesRegex(ValueError,'interim binding'):r.reconcile(encoded(old),encoded(final),encoded(receipt))
 def test_event_prefix_and_regression_rejected(self):
  old,final,receipt=fixture();final['events']=[[1000,'F.42','{}']]
  with self.assertRaisesRegex(ValueError,'event chronology'):r.reconcile(encoded(old),encoded(final),encoded(receipt))
  old,final,receipt=fixture();final['rows'][0]['trades']=1
  with self.assertRaisesRegex(ValueError,'cumulative count'):r.reconcile(encoded(old),encoded(final),encoded(receipt))
 def test_incomplete_retirement_evidence_never_claims_acceptance(self):
  old,final,receipt=fixture();receipt['status']='other'
  with self.assertRaisesRegex(ValueError,'evidence stage'):r.reconcile(encoded(old),encoded(final),encoded(receipt))
if __name__=='__main__':unittest.main()
