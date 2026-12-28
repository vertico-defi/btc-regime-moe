"""Synthetic successor heartbeat identity and freshness cases."""
import json,os,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import successor_heartbeat as h
class Tests(unittest.TestCase):
 def test_heartbeat_identity_and_freshness(self):
  with tempfile.TemporaryDirectory() as td:
   p=Path(td)/'panel.json';p.write_text(json.dumps({'scope':'PAPER ACTIVE','running':True,'writer_pid':42,'last_slot_ms':999500}));os.utime(p,(999,999));good=lambda pid:{'pid':pid,'ticks':7,'state':'S'}
   self.assertTrue(h.check(p,42,7,good,now=1000));self.assertFalse(h.check(p,42,8,good,now=1000));self.assertFalse(h.check(p,42,7,good,now=1004));self.assertFalse(h.check(p,42,7,lambda p:{'pid':p,'ticks':7,'state':'Z'},now=1000))
   p.write_text(json.dumps({'scope':'PAPER ACTIVE','running':True,'writer_pid':43,'last_slot_ms':999500}));os.utime(p,(999,999));self.assertFalse(h.check(p,42,7,good,now=1000))
   link=Path(td)/'link';link.symlink_to(p);self.assertFalse(h.check(link,42,7,good,now=1000))
if __name__=='__main__':unittest.main()
