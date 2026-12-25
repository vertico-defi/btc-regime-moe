import json,os,tempfile,unittest
from datetime import datetime,timezone
from pathlib import Path
from unittest.mock import patch
import feature_stage4a as fs
import guard_evidence4a as g

class FinalGuardEvidence(unittest.TestCase):
 def test_guard_identity_and_pressure(self):
  with tempfile.TemporaryDirectory() as name:
   root=Path(name);(root/'logs').mkdir();sample={'alerts':[],'monitor_count':1,'monitor_pid':3,'swap_pages':[2,4]};op={'state':'running','utc':datetime.now(timezone.utc).isoformat(),'supervisor_pid':10,'supervisor_start_ticks':100,'worker_pid':20,'worker_start_ticks':200,'pauses':2,'sample':sample};(root/'operational.json').write_text(json.dumps(op));(root/'logs/health.jsonl').write_text(json.dumps(op)+'\n')
   def ident(pid):return {'ticks':100} if pid==10 else {'ticks':200,'parent':10,'group':20,'session':20} if pid==20 else None
   class Probe:
    def __init__(self,*args):pass
    def read(self):return dict(sample)
   with patch.object(fs,'ROOT',root),patch.object(g.guard4a,'identity',side_effect=ident),patch.object(g.guard4a,'Probe',Probe),patch.object(g.os,'getpid',return_value=20),patch.object(g.os,'getppid',return_value=10),patch.dict(os.environ,{'PHASE4A_GUARD_PID':'10'}):
    result=g.capture(root,root.parent);record=json.loads((root/result['path']).read_text());self.assertEqual(record['status'],'pass');self.assertEqual(record['pause_count'],2)
    op['sample']['alerts']=['memory_pressure'];(root/'operational.json').write_text(json.dumps(op))
    with self.assertRaises(ValueError):g.capture(root,root.parent)
    op['sample']['alerts']=[];op['worker_start_ticks']=201;(root/'operational.json').write_text(json.dumps(op))
    with self.assertRaises(ValueError):g.capture(root,root.parent)
if __name__=='__main__':unittest.main()
