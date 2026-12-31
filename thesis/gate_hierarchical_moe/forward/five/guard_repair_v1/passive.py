from pathlib import Path
from contextlib import closing
import json,sqlite3,sys
from datetime import datetime,timezone
base=Path(sys.argv[1]).resolve();sys.path.insert(0,str(base/'dashboard'))
import vqr_five as obs
prod=base.parents[1]/'experiments/gate_moe_forward_five/production'
path,identity=obs._locate_journal(prod)
with closing(sqlite3.connect(path.as_uri()+'?mode=ro',uri=True,isolation_level=None,timeout=.2)) as db:
 db.execute('pragma query_only=ON');db.execute('begin')
 obs._verify_generation(db.execute("select v from meta where k='signature'").fetchone()[0],identity[0])
 last=db.execute('select max(t) from ticks').fetchone()[0]
 panel=json.loads(max((path.parent/'panels').glob('*/panel.json'),key=lambda p:p.stat().st_mtime_ns).read_bytes())
 print('writer and panel risk',panel['writer_pid'],panel['running'],panel['risk']['allow_new'],panel['risk']['alerts'])
 for a,b in db.execute('select first_slot, coalesce(final_checkpoint,?) from sessions where previous_checkpoint=? or (first_slot is not null and final_checkpoint is null)',(last,1798708623300)):
  rows=[]
  for t,blob in db.execute('select t,payload from decisions where t between ? and ? order by t',(a,b)):
   v=obs._action(t,blob,last)
   if set(v['predictions'])==set(obs.ROSTER) and 0<=v['finished_ms']-t<100:rows.append((t,v['finished_ms']-t,v['risk_allowed']))
  trios=[rows[i-2:i+1] for i in range(2,len(rows)) if rows[i][0]-rows[i-2][0]==120000]
  print(dict(first=a,last=b,timely=len(rows),first_trio=trios[:1],latest=rows[-3:]))
