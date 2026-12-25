"""Registry invariants; not an end-to-end scheduler rehearsal."""
import unittest
import stageplan5a
from keys5a import KEYS,Key

class RegistryTests(unittest.TestCase):
 def test_inventory_and_inheritance(self):
  self.assertEqual(len(KEYS),108);self.assertEqual(sum(k.inherited for k in KEYS),54)
  self.assertTrue(Key(1,42,43,'X1','A').inherited)
  self.assertFalse(Key(1,42,42,'X1H','A').inherited)
  self.assertEqual(sum(s.op=='gate' for s in stageplan5a.PLAN),54)
  self.assertEqual(sum(s.op=='annual' for s in stageplan5a.PLAN),54)
 def test_temporal_order(self):
  plan=stageplan5a.PLAN;at={s.name:i for i,s in enumerate(plan)}
  self.assertLess(at['freeze'],at['hmm/fold1']);self.assertLess(at['rank/fold1'],at['pilot']);self.assertLess(at['recovery'],at['config'])
  self.assertLess(max(i for i,s in enumerate(plan) if s.op=='annual'),at['verify_all_annual']);self.assertLess(at['verify_all_annual'],min(i for i,s in enumerate(plan) if s.op=='score'))
  for f in (1,2,3):
   self.assertLess(at[f'hmm/fold{f}'],at[f'rank/fold{f}'])
   self.assertLess(at[f'rank/fold{f}'],min(i for i,s in enumerate(plan) if s.op=='annual' and s.key.fold==f))
 def test_missing_handler_fails_closed(self):
  with self.assertRaises(ValueError):stageplan5a.execute(handlers={},check=lambda *x:None,guard=lambda:True,event=lambda *x:None)
