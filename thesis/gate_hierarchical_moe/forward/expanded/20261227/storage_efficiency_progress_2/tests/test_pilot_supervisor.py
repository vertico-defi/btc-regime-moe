import sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from journal import Journal
from pilot_supervisor import three_on_time
ROOT=Path(__file__).resolve().parents[1]

class SupervisorTest(unittest.TestCase):
 def test_three_consecutive_batches_are_found_even_after_later_late_batch(self):
  base=ROOT/'tmp/synthetic';base.mkdir(parents=True,exist_ok=True)
  with tempfile.TemporaryDirectory(dir=base) as d:
   j=Journal(Path(d),{'id':'supervisor-test'},'synthetic');predictions={str(k):{} for k in range(33)}
   for i,t in enumerate((100,60100,120100,180100)):
    j.record(t,None,{'on_time':i<3,'predictions':predictions},[],{'timestamp_ms':t},True)
   self.assertTrue(three_on_time(Path(d),0));self.assertFalse(three_on_time(Path(d),100));j.close()

if __name__=='__main__':unittest.main()
