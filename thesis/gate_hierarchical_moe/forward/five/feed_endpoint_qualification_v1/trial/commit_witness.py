"""Measure when independent B-branch forecast evidence is visible to a second SQLite connection."""
from contextlib import closing
from pathlib import Path
import json,os,sqlite3,sys,time
sys.path.insert(0,str(Path(__file__).resolve().parent))
from collect45 import PRIVATE,guard

def main(corrected=False):
    os.umask(0o077);guard();p=json.loads((PRIVATE/'window.json').read_bytes())
    now=lambda:time.time_ns()//1000000
    due=(now()//60000+1)*60000
    with closing(sqlite3.connect((PRIVATE/('staged-corrected.db' if corrected else 'staged-shadow.db')).as_uri()+'?mode=ro',uri=True,timeout=.002)) as db,(PRIVATE/('commit-corrected.jsonl' if corrected else 'commit-witness.jsonl')).open('x') as out:
        while due<p['end']:
            while now()<due-150:time.sleep(min(2,max(.001,(due-now()-150)/1000)))
            guard()
            while now()<due:time.sleep(.001)
            stamp=None
            while now()<due+200:
                try:record=db.execute('select digest from observation where t=?',(due,)).fetchone()
                except sqlite3.OperationalError as e:
                    if 'locked' not in str(e):raise
                    record=None
                if record:stamp=time.time_ns();break
                time.sleep(.002)
            out.write(json.dumps(dict(t=due,visible_ns=stamp,digest=record[0] if stamp else None))+'\n');out.flush()
            due+=60000
if __name__=='__main__':main(sys.argv[1:]==['--corrected'])
