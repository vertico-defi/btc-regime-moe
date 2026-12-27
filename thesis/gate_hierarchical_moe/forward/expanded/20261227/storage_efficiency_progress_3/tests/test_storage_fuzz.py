import random,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from storage_codec import pack_market,unpack_market
class StorageFuzzTest(unittest.TestCase):
 def test_seeded_lossless_market_blocks(self):
  rng=random.Random(9217);choices=[None,'','0','-0.0','1.00000000000000000001','1e-300','999999999999999999999999999999','µ','0.00000000001']
  for _ in range(250):
   t=rng.randrange(10**12,10**13);rows=[]
   for _ in range(rng.randrange(1,35)):
    t+=rng.randrange(0,20)*100;exchange=None if rng.randrange(5)==0 else t-rng.randrange(0,5000);receive=None if rng.randrange(5)==0 else t+rng.randrange(-5000,5000);fields=[rng.choice(choices) for _ in range(5)];rows.append((t,exchange,receive,*fields))
   self.assertEqual(unpack_market(pack_market(rows)),rows)
