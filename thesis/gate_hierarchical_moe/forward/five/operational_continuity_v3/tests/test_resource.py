import asyncio,json,sqlite3,sys,tempfile,unittest
from contextlib import closing
from pathlib import Path
d=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(d/'source'),str(d/'tests')]
import capture as c
from test_capture import Feed

def sample(kib=6*1024**2,**extra):
    return dict(dict(available_kib=kib,free=40*1024**3,store=0,limit=c.CAP,memory=(0,0),io=(0,0),swap=(1,2)),**extra)

class Memory(unittest.TestCase):
    def setUp(self):
        self.guard=c.CaptureAdmission();self.guard.observe(sample(),1.,True)
    def test_isolated_and_requalification(self):
        self.assertTrue(self.guard.observe(sample(4175092),1.25,True))
        self.assertTrue(self.guard.observe(sample(),1.5,True))
        for t in range(2,8):self.assertTrue(self.guard.observe(sample(),float(t),True))
        self.assertFalse(self.guard.observe(sample(),7.5,True))
    def test_hard_reasons(self):
        for state,sink in ((sample(3840*1024-1),True),(sample(4175092,swap=(2,2)),True),(sample(4175092,swap=(1,3)),True),
                (sample(4175092,memory=(1,.1)),True),(sample(4175092,io=(1,1)),True),(sample(4175092),False),
                (sample(free=0),True),(sample(store=c.CAP),True),(sample(memory=(0,1)),True),(sample(io=(20,0)),True)):
            g=c.CaptureAdmission();g.observe(sample(),1.,True)
            with self.assertRaises(RuntimeError):g.observe(state,1.25,sink)
    def test_duration_and_repeat(self):
        for i in range(10):self.assertTrue(self.guard.observe(sample(4175092),1.25+i*.5,True))
        with self.assertRaisesRegex(RuntimeError,'duration'):self.guard.observe(sample(4175092),6.25,True)
        g=c.CaptureAdmission();g.observe(sample(),1,True);g.observe(sample(4175092),1.25,True);g.observe(sample(),1.5,True)
        with self.assertRaisesRegex(RuntimeError,'repeat'):g.observe(sample(4175092),2.,True)
    def test_real_durable_veto_and_release(self):
        async def run(path):
            loop=asyncio.get_running_loop();start=loop.time();stop=asyncio.Event()
            def meter(*_):
                return sample(4175092 if .6<loop.time()-start<1.6 else 6*1024**2)
            loop.call_later(8.7,stop.set)
            await c.record(Feed(),path,stop,guard=lambda *_:True,meter=meter)
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'capture.sqlite3';asyncio.run(run(p))
            with closing(sqlite3.connect(p)) as db:
                rows=list(db.execute('select t,quote from frame where quote is not null order by t'))
            marks=[t for t,blob in rows if json.loads(blob).get('capture_entry_veto')]
            self.assertGreater(marks[-1]-marks[0],6000)
            self.assertLess(marks[-1],rows[-1][0])
            self.assertTrue(all(b[0]-a[0]==100 for a,b in zip(rows,rows[1:])))
if __name__=='__main__':unittest.main()
