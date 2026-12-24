import unittest
import numpy as np
from replay3d import TRADE
from diagnostics4a import trade_match
class Matching(unittest.TestCase):
 def test_common_opposite_and_replacement(self):
  left=np.array([(0,100,200,1,'hit',.01,0),(1,300,400,1,'hit',.01,0)],dtype=TRADE)
  right=np.array([(0,100,200,1,'hit',.01,0),(1,300,400,-1,'hit',.01,0)],dtype=TRADE)
  a={'trades':left,'position':np.array([0,0]),'pending':np.array([0,0])}
  b={'trades':right,'position':np.array([0,1]),'pending':np.array([0,0])}
  self.assertEqual(trade_match(a,b),{'common':1,'left_only':1,'right_only':1,'opposite':1,'left_replacements_while_right_occupied_or_pending':1})
