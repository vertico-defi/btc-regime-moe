"""Read-only viewer for explicitly synthetic test journals, never a production UI."""
import json,sqlite3,sys,time,zlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

def main():
 if len(sys.argv)!=2:raise ValueError('supply the synthetic fixture directory')
 folder=Path(sys.argv[1]).absolute();base=ROOT/'tmp/synthetic'
 if base not in folder.parents or folder.resolve()!=folder:raise ValueError('viewer restricted to synthetic fixtures')
 db=sqlite3.connect('file:'+str(folder/'paper.sqlite3')+'?mode=ro',uri=True,timeout=2)
 try:
  while True:
   row=db.execute("SELECT v FROM meta WHERE k='checkpoint'").fetchone()
   if row:
    state=json.loads(zlib.decompress(row[0]));print(json.dumps({'scope':'SYNTHETIC ONLY','timestamp_ms':state['timestamp_ms'],'accounts':len(state['accounts']),'decisions':state['decisions'],'missed':state['missed'],'faulted':state['faulted']}),flush=True)
   time.sleep(2)
 except KeyboardInterrupt:pass
 finally:db.close()

if __name__=='__main__':main()
