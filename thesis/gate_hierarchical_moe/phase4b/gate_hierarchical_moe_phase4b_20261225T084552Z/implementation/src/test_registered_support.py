"""Registered class ordering from authenticated Phase 4A support receipt."""
import unittest
import input_bridge
class RegisteredSupport(unittest.TestCase):
 def test_counts_upper_then_lower(self):
  self.assertEqual(input_bridge.COUNTS[1],((4115,4352),(270,297),(2268,2625)))
  self.assertEqual(input_bridge.COUNTS[3],((4174,4555),(255,249),(3464,3773)))
  self.assertEqual([[sum(x) for x in input_bridge.COUNTS[f]] for f in (1,2,3)],[[8467,567,4893],[2213,1286,2321],[8729,504,7237]])
