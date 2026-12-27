import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from reference_roster import ReferenceRoster,REFERENCE_SOURCE

class Models:
 def infer(self,row):return {'predictions':{k:{'call':0,'direction':.5} for k in REFERENCE_SOURCE.values()},'state':None}

class ReferenceRosterTest(unittest.TestCase):
 def test_distinct_labels_and_nonaliased_prediction_records(self):
  result=ReferenceRoster(Models()).infer({})['predictions']
  self.assertEqual(len(REFERENCE_SOURCE),18)
  self.assertEqual(len(result),36)
  for key,source in REFERENCE_SOURCE.items():
   self.assertEqual(result[key],result[source]);self.assertIsNot(result[key],result[source])

if __name__=='__main__':unittest.main()
