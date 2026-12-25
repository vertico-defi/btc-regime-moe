import unittest
import numpy as np
from replay4a import calls
class Calls(unittest.TestCase):
 def test_thresholds_and_availability(self):
  t=np.arange(4,dtype=np.int64)*60000;b=np.array([.2,.2,.199,.9]);p=np.array([.55,.45,.9,.9]);available=np.array([True,True,True,False])
  np.testing.assert_array_equal(calls(t,b,p,available,.2,0,86400000),[1,-1,0,0])
 def test_strict_calendar_guard(self):
  end=86400000;t=np.array([end-660000,end-600000],dtype=np.int64)
  np.testing.assert_array_equal(calls(t,np.ones(2),np.ones(2),np.ones(2,dtype=bool),.2,0,end),[1,0])
