"""Synthetic standby identity/freshness checks; no service control."""
import contextlib,copy,io,json,sys,time,unittest,uuid
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import handover_preflight as preflight
from handover_preflight import standby_ok
class Tests(unittest.TestCase):
 def setUp(self):self.state={'status':'data_only_standby_running','worker_pid':10,'worker_start_ticks':50};self.panel={'scope':'DATA-ONLY STANDBY','writer_pid':10,'running':True,'ready':True,'accounts':0,'last_slot_ms':10000};self.ident={'pid':10,'ticks':50,'state':'S'}
 def test_valid(self):self.assertTrue(standby_ok(self.state,self.panel,self.ident,10001))
 def test_stale_mismatched_and_exposed_fail(self):
  for field,value in [('ready',False),('accounts',1),('accounts',False),('writer_pid',11),('last_slot_ms',6000),('scope','wrong')]:
   p=copy.deepcopy(self.panel);p[field]=value;self.assertFalse(standby_ok(self.state,p,self.ident,10001))
  for field,value in [('ticks',51),('state','Z'),('pid',11)]:
   i=copy.deepcopy(self.ident);i[field]=value;self.assertFalse(standby_ok(self.state,self.panel,i,10001))
 def test_main_requires_independent_journal_attestation(self):
  base=Path(__file__).resolve().parent.parent/'tmp/synthetic'/('preflight_attestation_'+uuid.uuid4().hex);root=base/'experiments/gate_moe_forward_five';folder=root/'production/run';folder.mkdir(mode=0o700,parents=True);(root/'pilot').mkdir();(root/'pilot/supervisor.json').write_text('{}');state=dict(self.state,folder=str(folder));panel=dict(self.panel,last_slot_ms=time.time_ns()//1000000);(root/'production/standby_supervisor.json').write_text(json.dumps(state));(folder/'panel.json').write_text(json.dumps(panel));evidence=base/'thesis_evidence/gate_forward_original18/20261227T174822.500000Z';evidence.mkdir(parents=True);(evidence/'INTERIM_V2_VERIFICATION.json').write_text(json.dumps({'status':'pass_interim_v2_with_disclosed_drawdown_limit'}))
  def unit(name):return {'ActiveState':'active','MainPID':'11' if name=='gate-moe-paper.service' else '12'}
  with patch.object(preflight,'ROOT',root),patch.object(preflight,'service',side_effect=unit),patch.object(preflight.service_identity,'observe_original',return_value={'pid':11}),patch.object(preflight.legacy_boundary_check,'inspect',return_value={'flat_no_pending':True}),patch.object(preflight.standby_readiness,'inspect',return_value={'checks':{'pilot_independent_recovery':True}}),patch.object(preflight.guard4b,'identity',return_value=self.ident),patch.object(preflight.standby_journal_attestation,'inspect',return_value={'status':'standby_empty_journal_and_lock_verified_only'}) as attest:
   stdout=io.StringIO()
   with contextlib.redirect_stdout(stdout):preflight.main()
   self.assertTrue(json.loads(stdout.getvalue())['standby_ready']);attest.side_effect=ValueError('not empty');stdout=io.StringIO()
   with contextlib.redirect_stdout(stdout):preflight.main()
   result=json.loads(stdout.getvalue());self.assertFalse(result['standby_ready']);self.assertEqual(result['status'],'handover_blocked')
if __name__=='__main__':unittest.main()
