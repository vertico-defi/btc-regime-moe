"""Exercise production view code against a synthetic, isolated journal only."""
import contextlib,io,subprocess,sys,unittest,uuid
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import production_journal as jmod
import production_views as views
import production_cli as cli
from account import Account
class Tests(unittest.TestCase):
 def setUp(self):
  self.root=Path(__file__).resolve().parents[1]/'tmp/synthetic'/('production_view_'+uuid.uuid4().hex);self.root.mkdir(parents=True);self.folder=self.root/'production/run';self.roster=['VOL','NET','FIX','GATE','REG'];self.sig={'schema':'five_production_v1','roster':self.roster};self.p1=patch.object(jmod,'ROOT',self.root);self.p2=patch.object(views,'ROOT',self.root);self.p1.start();self.p2.start()
  self.j=jmod.Journal(self.folder,self.sig,'production');self.j.start_session();accounts={}
  for key in self.roster:
   a=Account(10000);a.step(100,'100',None);accounts[views.account_id(key)]=a.to_dict()
  state={'timestamp_ms':100,'accounts':accounts,'cohort_index':{'five':{'roster':self.roster,'t0':100}},'missed':0,'faulted':False};quote={'bid':'99','ask':'101','bid_size':'1','ask_size':'1','id':'1','exchange_ms':99,'receive_ms':99};self.j.record(100,quote,None,[],state,True)
 def tearDown(self):self.j.close();self.p2.stop();self.p1.stop()
 def test_five_accounts_and_detached_view(self):
  result=views.snapshot(self.folder);self.assertEqual([x['policy'] for x in result['accounts']],self.roster)
  with contextlib.redirect_stdout(io.StringIO()) as out:cli.show(self.folder)
  self.assertTrue(all(x in out.getvalue() for x in self.roster));self.assertEqual(self.j.last,100)
 def test_rejects_bad_generation_marker(self):
  (self.root/'production/generation.json').write_text('{}')
  with self.assertRaises(ValueError):views.snapshot(self.folder)
 def test_actual_cli_entry_on_synthetic_fixture(self):
  cmd=[sys.executable,'-I','-B',str(Path(__file__).resolve().parent/'production_cli.py'),'--synthetic-root',str(self.root),'--folder',str(self.folder),'view'];p=subprocess.run(cmd,capture_output=True,text=True,timeout=10)
  self.assertEqual(p.returncode,0,p.stderr);self.assertIn('SYNTHETIC FIXTURE ONLY',p.stdout);self.assertTrue(all(k in p.stdout for k in self.roster));self.assertEqual(self.j.last,100)
  bad=subprocess.run([sys.executable,'-I','-B',str(Path(__file__).resolve().parent/'production_cli.py'),'--synthetic-root','/tmp','--folder',str(self.folder),'view'],capture_output=True,text=True,timeout=10);self.assertNotEqual(bad.returncode,0)
if __name__=='__main__':unittest.main()
