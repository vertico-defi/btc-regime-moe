"""Compare scalar oracle with saved synthetic five-policy inference."""
import json,sqlite3,sys,unittest,zlib
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;sys.path.insert(0,str(HERE))
from five_models import load,ROSTER
from independent_oracle import predict
class Tests(unittest.TestCase):
 def test_saved_first_batch(self):
  receipt=json.loads((ROOT/'five_realtime_receipt.json').read_text());folder=Path(receipt['folder'])
  if folder.parent!=ROOT/'tmp/synthetic' or receipt['status']!='pass_synthetic_realtime_only':raise ValueError('invalid synthetic fixture')
  db=sqlite3.connect((folder/'paper.sqlite3').as_uri()+'?mode=ro',uri=True)
  try:raw=db.execute('SELECT payload FROM decisions ORDER BY t LIMIT 1').fetchone()[0]
  finally:db.close()
  action=json.loads(zlib.decompress(raw));model=load();value=predict(model,action['features'])
  for k in ROSTER:
   self.assertAlmostEqual(value['directions'][k],action['predictions'][k]['direction'],places=12)
   self.assertLessEqual(abs(value['breakout']-action['predictions'][k]['breakout']),1e-6)
  for a,b in zip(value['posterior'],action['state']):self.assertAlmostEqual(a,b,places=12)
  for a,b in zip(value['experts'],action['predictions']['FIX']['experts']):self.assertAlmostEqual(a,b,places=12)
  for a,b in zip(value['weights'],action['predictions']['GATE']['weights']):self.assertAlmostEqual(a,b,places=12)
if __name__=='__main__':unittest.main()
