"""Preliminary read-only synthetic/pilot terminal viewer; not production."""
import argparse,curses,json,sys,time
from decimal import Decimal
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from dashboard_fixture import open_database,sample
from inspect_fixture import inspect
from performance_fixture import report
ROOT=Path(__file__).resolve().parents[1]

def legacy_operational_status():
 path=ROOT.parent/'gate_moe_forward/paper_state/panel.json'
 try:
  v=json.loads(path.read_text());age=time.time()-path.stat().st_mtime
  return {'status':v.get('status'),'missed':v.get('missed'),'reconnects':v.get('reconnects'),'streak':v.get('streak'),'decision_ms':v.get('decision_ms'),'panel_age_seconds':round(age,2)}
 except (OSError,ValueError,TypeError):return {'status':'unavailable'}

def line(screen,y,text,width):
 try:screen.addnstr(y,0,str(text),max(0,width-1))
 except curses.error:pass

def run(screen,folder,filter_text):
 db=open_database(folder);cursor=0;offset=0;mode='accounts';detail=None;last_refresh=0;data=None;legacy=None;book='stale or unavailable'
 try:
  try:curses.curs_set(0)
  except curses.error:pass
  screen.timeout(200)
  while True:
   now=time.monotonic()
   if data is None or now-last_refresh>=2:
    data=sample(db,filter_text);legacy=legacy_operational_status() if data.get('scope') in ('PRELIMINARY PILOT VIEWER','PRODUCTION PAPER VIEWER') else None;last_refresh=now;book='stale or unavailable'
    q=db.execute('SELECT exchange_ms,receive_ms,bid,bid_size,ask,ask_size FROM ticks WHERE t=?',(data.get('timestamp_ms'),)).fetchone();wall=time.time_ns()//1000000
    if q and all(x is not None for x in q) and 0<=wall-q[0]<=2000 and 0<=wall-q[1]<=2000:
     bid=Decimal(q[2]);ask=Decimal(q[4]);mid=(bid+ask)/2;book=f"bid {bid} x {q[3]} BTC | ask {ask} x {q[5]} BTC | midpoint {mid} | spread {ask-bid}"
   height,width=screen.getmaxyx();screen.erase();line(screen,0,data.get('scope','PRELIMINARY VIEWER'),width)
   line(screen,1,f"UTC ms {data.get('timestamp_ms')} | quote age ms {data.get('quote_age_ms')} | fresh {data.get('quote_fresh')} | decisions {data.get('decisions')} | missed {data.get('missed')} | faulted {data.get('faulted')}",width)
   line(screen,2,f"Accounts {data.get('accounts')} | matched {data.get('matched')} | filter: {filter_text or '(all)'} | q quit  / filter  j/k move  enter inspect  p performance  a accounts",width)
   if legacy is not None:line(screen,3,'Original service operational metadata: '+json.dumps(legacy,sort_keys=True),width)
   line(screen,4,'Own feed: '+book,width)
   rows=data.get('rows',[])
   if mode=='accounts':
    line(screen,5,'  POLICY                                  POSITION          EQUITY   TRADES PENDING',width)
    shown=max(1,height-7);cursor=max(0,min(cursor,max(0,len(rows)-1)))
    if cursor<offset:offset=cursor
    if cursor>=offset+shown:offset=cursor-shown+1
    for y,r in enumerate(rows[offset:offset+shown],6):
     eq='unavailable' if r['equity'] is None else f"{r['equity']:.4f}";line(screen,y,f"{'>' if offset+y-6==cursor else ' '} {r['key']:<39.39} {r['position']:>8} {eq:>15} {r['trades']:>8} {r['pending']}",width)
   else:
    line(screen,5,'DETAIL — press a to return',width)
    for y,text in enumerate(json.dumps(detail,indent=2,sort_keys=True,allow_nan=False).splitlines()[:max(0,height-7)],6):line(screen,y,text,width)
   screen.refresh();key=screen.getch()
   if key in (ord('q'),ord('Q')):break
   if key in (ord('j'),curses.KEY_DOWN):cursor+=1
   elif key in (ord('k'),curses.KEY_UP):cursor-=1
   elif key==ord('a'):mode='accounts';detail=None
   elif key==ord('/'):
    line(screen,height-1,'Filter: ',width);curses.echo()
    try:filter_text=screen.getstr(height-1,8,max(1,width-9)).decode('utf-8','replace')
    finally:curses.noecho()
    cursor=offset=0;data=None;mode='accounts'
   elif key in (10,13,curses.KEY_ENTER) and rows:
    try:detail=inspect(folder,rows[cursor]['key'])
    except Exception as exc:detail={'status':'inspection unavailable','reason':str(exc)}
    mode='detail'
   elif key==ord('p'):
    try:detail=report(folder)
    except Exception as exc:detail={'status':'performance unavailable','reason':str(exc)}
    mode='detail'
 finally:db.close()

def main():
 p=argparse.ArgumentParser();p.add_argument('folder');p.add_argument('--filter',default='');p.add_argument('--json-once',action='store_true');a=p.parse_args()
 if a.json_once:
  db=open_database(a.folder)
  try:print(json.dumps(sample(db,a.filter),sort_keys=True,allow_nan=False))
  finally:db.close()
 else:curses.wrapper(run,a.folder,a.filter)
if __name__=='__main__':main()
