import sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import stageplan5b as s
class Schedule(unittest.TestCase):
 def test_registered_counts_and_order(self):
  plan=s.PLAN;names=[x.op for x in plan]
  self.assertEqual(names.count('annual'),108);self.assertEqual(names.count('expert'),18)
  self.assertLess(names.index('rehearsal'),names.index('freeze'));self.assertLess(names.index('freeze'),names.index('expert'))
  self.assertLess(max(i for i,x in enumerate(names) if x=='annual'),names.index('verify_all_annual'))
  self.assertLess(names.index('verify_all_annual'),names.index('score'))
  self.assertLess(names.index('pilot'),names.index('annual'))
 def test_guard_and_receipt_fail_closed(self):
  op={'x'};plan=(s.Step('x'),);events=[];handlers={'x':lambda step,prior:None}
  with self.assertRaisesRegex(ValueError,'missing verified'):s._execute(plan,op,handlers,lambda a,b:None,lambda:True,lambda a,b:events.append(b))
  self.assertEqual(events,['starting'])
  with self.assertRaisesRegex(RuntimeError,'guard lost'):s._execute(plan,op,handlers,lambda a,b:'a'*64,lambda:False,lambda a,b:None)
 def test_fixture_requires_private_marker(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td).resolve();fixture=root/'tmp'/'f';fixture.mkdir(parents=True)
   with self.assertRaisesRegex(ValueError,'isolated'):s.execute_fixture(root,fixture,handlers={},check=lambda *x:None,guard=lambda:True,event=lambda *x:None)
if __name__=='__main__':unittest.main()
