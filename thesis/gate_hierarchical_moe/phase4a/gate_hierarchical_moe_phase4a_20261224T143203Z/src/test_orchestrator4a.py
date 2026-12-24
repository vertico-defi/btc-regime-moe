import unittest
from orchestrator4a import graph,CELLS
class Graph(unittest.TestCase):
 def test_stage_order_and_unique_cell_training(self):
  events=[]
  def make(name,result=None):
   def run(*args):events.append((name,*args));return result
   return run
  s={name:make(name) for name in ('publish','fit','forecast','config','replay','diagnostics','evaluation','postdiagnostics','report','science','archive')}
  s.update(freeze=make('freeze','design'),pilot=make('pilot','pilot'),recovery=make('recovery',{'status':'pass'}),finish=make('finish','done'))
  self.assertEqual(graph(s),'done');self.assertEqual(sum(e[0]=='fit' for e in events),9);self.assertEqual(sum(e[0]=='forecast' for e in events),9);self.assertEqual(sum(e[0]=='replay' for e in events),9)
  self.assertLess(next(i for i,e in enumerate(events) if e[0]=='recovery'),next(i for i,e in enumerate(events) if e[0]=='replay'))
  self.assertLess(max(i for i,e in enumerate(events) if e[0]=='replay'),min(i for i,e in enumerate(events) if e[0]=='diagnostics'))
  self.assertEqual([e[1] for e in events if e[0]=='publish'],['implementation','pilot','final_results'])
