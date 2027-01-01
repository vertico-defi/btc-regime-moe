import asyncio,json,sqlite3,sys,tempfile,unittest
from contextlib import closing
from pathlib import Path
d=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(d/'source'),str(d/'tests')]
import capture as c
from test_capture import Feed
from test_resource import sample
class PublicationHold(unittest.TestCase):
    def begin(self):
        g=c.PublicationGate();self.assertEqual(g.update(sample(),1.,True),'allow')
        self.assertEqual(g.update(sample(3801360),1.25,True),'pause')
        return g
    def test_suspend_resume_and_quiet_window(self):
        g=self.begin()
        self.assertEqual(g.update(sample(3801360),1.5,False),'pause')
        self.assertEqual(g.update(sample(),1.75,False),'rejoin')
        for t in (2.,3.,4.,5.,6.,7.):self.assertEqual(g.update(sample(),t,True),'veto')
        self.assertEqual(g.update(sample(),7.75,True),'allow')
    def test_sustained_or_critical_refuses(self):
        for state,when in ((sample(2*1024**2-1),1.5),(sample(3801360),12.),
                           (sample(3801360,memory=(.5,.5)),1.5),(sample(3801360,io=(1,1)),1.5),
                           (sample(3801360,swap=(1,3)),1.5),(sample(3801360,free=0),1.5)):
            g=self.begin()
            with self.assertRaises(RuntimeError):g.update(state,when,True)
    def test_real_frames_only_while_writes_authorized(self):
        async def run(p):
            loop=asyncio.get_running_loop();start=loop.time();stop=asyncio.Event()
            def meter(*_):
                return sample(3801360 if .6<loop.time()-start<1.6 else 6*1024**2)
            loop.call_later(8.7,stop.set)
            await c.record(Feed(),p,stop,guard=lambda *_:True,meter=meter)
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'capture.sqlite3';asyncio.run(run(p))
            with closing(sqlite3.connect(p)) as db:frames=list(db.execute('select t,epoch,quote,stream from frame order by t'))
            self.assertEqual(len({f[3] for f in frames}),1)
            resumed=[(t,i,json.loads(raw)) for t,i,raw,_ in frames if raw and json.loads(raw).get('capture_pause')]
            self.assertEqual(len(resumed),1)
            t,i,q=resumed[0];note=q['capture_pause']
            self.assertGreaterEqual(q['receive_ms'],note['rejoin_ms'])
            self.assertGreater(note['rejoin_ms'],note['first_slot'])
            self.assertTrue(q['capture_entry_veto'])
            self.assertFalse(any(note['first_slot']<=slot<note['rejoin_ms'] for slot,_,_,_ in frames))
            self.assertGreater(i,frames[0][1])
            self.assertFalse(json.loads(frames[-1][2]).get('capture_entry_veto'))
if __name__=='__main__':unittest.main()
