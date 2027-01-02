import asyncio,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import capture
def health(kib=6*1024**2,**fields):
    return dict(dict(available_kib=kib,free=40*1024**3,store=0,limit=capture.CAP,memory=(0,0),io=(0,0),swap=(1,1)),**fields)

class Feed:
    def __init__(self):
        self.counter=0
    def __call__(self,url,**options):
        assert url=='wss://api.gateio.ws/ws/v4/'
        return self
    async def __aenter__(self):return self
    async def __aexit__(self,*args):return False
    async def send(self,message):
        assert json.loads(message)['payload']==['BTC_USDT','5','100ms']
    async def recv(self):
        await asyncio.sleep(.035)
        self.counter+=1
        return json.dumps(dict(channel='spot.order_book',event='update',
            result=dict(s='BTC_USDT',l='5',t=capture.now_ms()-10,lastUpdateId=self.counter,
                        bids=[['100','2']],asks=[['101','3']])))
