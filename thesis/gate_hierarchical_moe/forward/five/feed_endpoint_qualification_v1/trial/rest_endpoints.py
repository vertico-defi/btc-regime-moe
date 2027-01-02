"""One corroborating public snapshot per remaining minute, requested prospectively."""
import http.client,json,os,sys,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from collect45 import PRIVATE,guard,now
def wait(target):
    while now()<target:time.sleep(min(.25,(target-now())/1000))
def run():
    end=json.loads((PRIVATE/'window.json').read_text())['end']
    next_t=((now()+2500)//60000+1)*60000
    with (PRIVATE/'rest-endpoints.jsonl').open('x') as out:
        while next_t<end:
            wait(next_t-2200);guard();conn=http.client.HTTPSConnection('api.gateio.ws',timeout=2)
            v={'origin':next_t}
            try:
                conn.connect();wait(next_t-850)
                v['sent']=now()
                if v['sent']>=next_t:raise ValueError('missed dispatch')
                conn.request('GET','/api/v4/spot/order_book?currency_pair=BTC_USDT&limit=5&with_id=true')
                resp=conn.getresponse();raw=resp.read(65536);v['received']=(time.time_ns()+999999)//1000000
                if resp.status!=200:raise ValueError('HTTP '+str(resp.status))
                v['book']=json.loads(raw)
            except Exception as e:v['error']=str(e)
            finally:conn.close()
            out.write(json.dumps(v)+'\n');out.flush();next_t+=60000
if __name__=='__main__':os.umask(0o077);run()
