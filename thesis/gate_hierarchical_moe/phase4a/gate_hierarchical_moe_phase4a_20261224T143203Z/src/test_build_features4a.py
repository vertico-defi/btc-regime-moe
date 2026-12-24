import unittest
from unittest.mock import patch
import numpy as np
from build_features4a import build_month

def row(t,i):
 return {'utc_ms':t,'row':{'valid':True,'duplicate':False,'book':[str(100+i*.01), '2',str(100.02+i*.01),'1']}}
class Build(unittest.TestCase):
 def test_month_boundary_context_and_no_future(self):
  base=1672531200000; prior=[row(base+(i-30)*60000,i) for i in range(30)]
  now=[row(base+i*60000,30+i) for i in range(4)]
  with patch('build_features4a.read_projection',side_effect=lambda m:(prior,'p') if m=='before' else (now,'n')):
   data,meta=build_month('current',np.array([base+i*60000 for i in range(4)],dtype=np.int64),'before')
   self.assertEqual(meta['common_rows'],4);self.assertEqual(data['U'].shape,(4,8));self.assertEqual(data['L'].shape,(4,8))
   old=data['U'][0].copy();now[-1]['row']['book'][0]='100.40'; now[-1]['row']['book'][2]='100.42'
   new,_=build_month('current',np.array([base+i*60000 for i in range(4)],dtype=np.int64),'before')
   np.testing.assert_array_equal(new['U'][0],old)
 def test_missing_quote_excludes_next_minute(self):
  base=1672531200000;prior=[row(base+(i-30)*60000,i) for i in range(30)];now=[row(base+i*60000,30+i) for i in range(4)];now[1]['row']['valid']=False
  with patch('build_features4a.read_projection',side_effect=lambda m:(prior,'p') if m=='before' else (now,'n')):
   data,_=build_month('current',np.array([base+i*60000 for i in range(4)],dtype=np.int64),'before')
   np.testing.assert_array_equal(data['common'],[True,False,False,False])
