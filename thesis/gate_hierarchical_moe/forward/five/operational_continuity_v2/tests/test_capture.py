import asyncio,json,sqlite3,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'source'))
import capture as c
class Feed:
    def __init__(self):self.i=0
    def __call__(self,url,**options):
        assert url=='wss://api.gateio.ws/ws/v4/'
        return self
    async def __aenter__(self):return self
    async def __aexit__(self,*args):return False
    async def send(self,s):
        assert json.loads(s)['payload']==['BTC_USDT','5','100ms']
    async def recv(self):
        await asyncio.sleep(.035);self.i+=1
        return json.dumps(dict(channel='spot.order_book',event='update',
            result=dict(s='BTC_USDT',l='5',t=c.now_ms()-10,lastUpdateId=self.i,bids=[['100','2']],asks=[['101','3']])))
class Capture(unittest.TestCase):
    def test_committed_prefix_survives_restart(self):
        async def run(p):
            stop=asyncio.Event()
            asyncio.get_running_loop().call_later(.55,stop.set)
            from test_resource import sample
            await c.record(Feed(),p,stop,guard=lambda *_:True,meter=lambda *_:sample())
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'capture.sqlite3';asyncio.run(run(p))
            with sqlite3.connect(p) as db:a=db.execute('select * from frame order by t').fetchall()
            asyncio.run(run(p))
            with sqlite3.connect(p) as db:b=db.execute('select * from frame order by t').fetchall()
            self.assertEqual(a,b[:len(a)]);self.assertEqual(len({r[2] for r in b}),2)
            self.assertTrue(len(a)>=5 and len(b)>=10)
            for t,cap,_,_,raw,*_ in b:
                self.assertTrue(t*10**6<=cap<(t+100)*10**6)
                if raw:
                    q=json.loads(raw);self.assertTrue(q['exchange_ms']<=q['receive_ms']<=t)
    def test_no_capture_without_reserve(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'capture.sqlite3'
            with self.assertRaises(RuntimeError):asyncio.run(c.record(Feed(),p,guard=lambda *_:False))
            self.assertFalse(p.exists())
if __name__=='__main__':unittest.main()
