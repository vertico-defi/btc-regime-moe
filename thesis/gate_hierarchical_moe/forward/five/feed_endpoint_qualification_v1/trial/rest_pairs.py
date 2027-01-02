"""At most ten public REST pairs after the measured snapshot becomes stale."""
import json,os,sqlite3,sys,time,urllib.request
from contextlib import closing
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from collect45 import PRIVATE,guard,now
def run():
    end=json.loads((PRIVATE/'window.json').read_bytes())['end']
    connect=urllib.request.build_opener(urllib.request.ProxyHandler({}))
    def get():
        t=now()
        try:
            with connect.open('https://api.gateio.ws/api/v4/spot/order_book?currency_pair=BTC_USDT&limit=5&with_id=true',timeout=3) as resp:
                data=json.loads(resp.read(65536))
            return [t,now(),data]
        except (ValueError,OSError) as exc:return [t,now(),{'error':str(exc)}]
    with (PRIVATE/'rest-pairs.jsonl').open('x') as out,closing(sqlite3.connect((PRIVATE/'B.db').as_uri()+'?mode=ro',uri=True)) as db:
        for i in range(10):
            while now()<end-6000:
                t,b=db.execute('select t,q from frame order by t desc limit 1').fetchone()
                if b and 0<=now()-t<1500 and now()-json.loads(b)['exchange_ms']>2200:break
                time.sleep(.5)
            if now()>=end-6000:return
            guard();first=get();time.sleep(.7);second=get()
            out.write(json.dumps([first,second])+'\n');out.flush()
            time.sleep(min(180,max(0,(end-now())/1000)))
if __name__=='__main__':os.umask(0o077);run()
