"""Synthetic aggregate checkpoint tests; never opens the legacy journal."""
import copy,json,sqlite3,sys,unittest,uuid
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from legacy_boundary_check import assess,_inspect,ARMS,SEEDS
class Tests(unittest.TestCase):
 def setUp(self):self.sig={'schema':1,'mode':'PAPER','fees':0,'arms':list(ARMS),'seeds':list(SEEDS)};self.cp={'t':10000,'accounts':{f'{a}.{s}':{'position':0,'pending_side':0,'pending_reason':None,'halted':False,'last_ms':10000} for a in ARMS for s in SEEDS}}
 def test_flat_and_risks(self):
  self.assertTrue(assess(self.sig,self.cp,10000,10001)['flat_no_pending'])
  for field,value in [('position',1),('pending_side',-1),('pending_reason','exit'),('halted',True),('last_ms',9900)]:
   cp=copy.deepcopy(self.cp);next(iter(cp['accounts'].values()))[field]=value;self.assertFalse(assess(self.sig,cp,10000,10001)['flat_no_pending'])
  self.assertFalse(assess(self.sig,self.cp,10000,16000)['flat_no_pending'])
 def test_roster_and_clock_fail(self):
  cp=copy.deepcopy(self.cp);cp['accounts'].pop(next(iter(cp['accounts'])))
  with self.assertRaises(ValueError):assess(self.sig,cp,10000,10001)
  with self.assertRaises(ValueError):assess(self.sig,self.cp,9900,10001)
  for field,value in [('schema',True),('fees',False),('arms',list(ARMS)+['F']),('seeds',[42,43,44,42])]:
   sig=copy.deepcopy(self.sig);sig[field]=value
   with self.assertRaises(ValueError):assess(sig,self.cp,10000,10001)
 def test_readonly_snapshot_requires_stable_writer_identity(self):
  root=Path(__file__).resolve().parent.parent/'tmp/synthetic'/('legacy_boundary_'+uuid.uuid4().hex);root.mkdir(mode=0o700,parents=True);path=root/'paper.sqlite3';db=sqlite3.connect(path)
  try:
   db.executescript('CREATE TABLE meta(k TEXT PRIMARY KEY,v TEXT);CREATE TABLE grid(t INTEGER PRIMARY KEY);');db.executemany('INSERT INTO meta VALUES (?,?)',[('signature',json.dumps(self.sig)),('checkpoint',json.dumps(self.cp))]);db.execute('INSERT INTO grid VALUES (10000)');db.commit()
  finally:db.close()
  identity={'status':'active_writer_identity_and_lock_verified_only','pid':1,'start_ticks':2};result=_inspect(path,lambda:dict(identity),lambda:10001);self.assertTrue(result['flat_no_pending']);self.assertEqual(result['accounts'],18)
  states=iter([identity,dict(identity,start_ticks=3)])
  with self.assertRaisesRegex(ValueError,'identity changed'):_inspect(path,lambda:next(states),lambda:10001)
  with self.assertRaisesRegex(ValueError,'writer identity not confirmed'):_inspect(path,lambda:{'status':'inactive'},lambda:10001)
if __name__=='__main__':unittest.main()
