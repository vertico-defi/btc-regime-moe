"""Receive-only public-feed journal. No predictions are emitted by this component."""
import argparse,asyncio,json,sqlite3,time
from pathlib import Path
import aiohttp

GATE='wss://api.gateio.ws/ws/v4/'
OKX='wss://ws.okx.com:8443/ws/v5/public'

async def stream(venue,url,db):
 while True:
  try:
   async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=None,sock_connect=10)) as session:
    async with session.ws_connect(url,heartbeat=15,receive_timeout=40) as ws:
     now=time.time_ns();db.execute('insert into events values (?,?,?,?)',(now,venue,'connected','{}'));db.commit()
     if venue=='gate':
      for ch,payload in [('spot.order_book',['BTC_USDT','20','100ms']),('spot.trades',['BTC_USDT'])]:await ws.send_json({'time':int(time.time()),'channel':ch,'event':'subscribe','payload':payload})
     else:await ws.send_json({'op':'subscribe','args':[{'channel':'books','instId':'BTC-USDT'},{'channel':'trades','instId':'BTC-USDT'}]})
     async for msg in ws:
      received=time.time_ns()
      if msg.type==aiohttp.WSMsgType.TEXT:
       db.execute('insert into events values (?,?,?,?)',(received,venue,'message',msg.data));db.commit()
      elif msg.type in (aiohttp.WSMsgType.ERROR,aiohttp.WSMsgType.CLOSED):break
  except Exception as e:
   db.execute('insert into events values (?,?,?,?)',(time.time_ns(),venue,'gap',json.dumps({'error':str(e)})));db.commit();print(f'{venue} gap {type(e).__name__}: {e}',flush=True)
  else:
   db.execute('insert into events values (?,?,?,?)',(time.time_ns(),venue,'gap',json.dumps({'error':'connection closed'})));db.commit();print(f'{venue} connection closed',flush=True)
  await asyncio.sleep(5)

async def main():
 p=argparse.ArgumentParser();p.add_argument('--db',default='runs/forward/feed.sqlite3');a=p.parse_args();path=Path(a.db);path.parent.mkdir(parents=True,exist_ok=True);db=sqlite3.connect(path);db.execute('pragma journal_mode=WAL');db.execute('pragma synchronous=FULL');db.execute('create table if not exists events(received_ns integer not null,venue text not null,kind text not null,payload text not null)');db.commit();print('RECEIVE-ONLY: forecasting and live gap validation are not implemented',flush=True);await asyncio.gather(stream('gate',GATE,db),stream('okx',OKX,db))
if __name__=='__main__':asyncio.run(main())
