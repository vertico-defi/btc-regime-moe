#!/usr/bin/env python3
"""Export only verified public payloads into deterministic daily partitions."""
import argparse
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import shutil
import sqlite3
import tempfile
try:
    from .collector import ACCOUNT,AUTHORITY,GENESIS,MIN_FREE,PROGRAM
except ImportError:
    from collector import ACCOUNT,AUTHORITY,GENESIS,MIN_FREE,PROGRAM

def canonical(x):return (json.dumps(x,sort_keys=True,separators=(',',':'))+'\n').encode()
def atomic(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    if path.exists() and path.read_bytes()==data:return False
    fd,tmp=tempfile.mkstemp(prefix='.history-',dir=path.parent)
    try:
        with os.fdopen(fd,'wb') as f:f.write(data);f.flush();os.fsync(f.fileno())
        os.replace(tmp,path)
        d=os.open(path.parent,os.O_RDONLY);os.fsync(d);os.close(d)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)
    return True

def export(db_path,out):
    out=Path(out);db_path=Path(db_path)
    if shutil.disk_usage(out if out.exists() else out.parent).free<MIN_FREE:raise RuntimeError('disk reserve guard: less than 20 GiB available')
    db=sqlite3.connect(db_path.resolve().as_uri()+'?mode=ro',uri=True,timeout=1);db.execute('PRAGMA query_only=ON');db.execute('BEGIN')
    metadata=dict(db.execute('SELECT key,value FROM metadata'))
    if metadata!={'genesis':GENESIS,'program':PROGRAM,'account':ACCOUNT,'authority':AUTHORITY}:raise ValueError('archive identity mismatch')
    rows=db.execute('SELECT sequence,hash,signature,slot,block_time,payload,source_ms,inference_ms,captured_ms FROM observations ORDER BY sequence')
    partitions=[];writes=0;previous=0;last_source=None;first_source=None;last_block=None;gaps=[];temporal_gaps=0;count=0;day=None;entries=[]
    def flush(day,entries):
        if day is None:return 0
        content=canonical({'schema':1,'experiment':'gate-moe-forward','epoch':GENESIS,'observations':entries});name=day+'.json'
        changed=atomic(out/name,content)
        partitions.append({'date':day,'file':name,'sha256':hashlib.sha256(content).hexdigest(),'count':len(entries),'first_sequence':entries[0]['sequence'],'last_sequence':entries[-1]['sequence']})
        return changed
    for seq,digest,sig,slot,blocktime,payload,source,inference,captured in rows:
        if hashlib.sha256(payload).hexdigest()!=digest:raise ValueError('archived payload hash mismatch')
        if seq>previous+1:gaps.append([previous+1,seq-1])
        if last_source is not None and source<=last_source:raise ValueError('archive source timestamp regression')
        if last_source is not None and source-last_source>450000:temporal_gaps+=1
        previous=seq;first_source=source if first_source is None else first_source;last_source=source
        if blocktime is not None:last_block=max(last_block or blocktime,blocktime)
        next_day=dt.datetime.fromtimestamp(source/1000,dt.timezone.utc).date().isoformat()
        if next_day!=day:
            writes+=flush(day,entries);day=next_day;entries=[]
        entries.append({'sequence':str(seq),'hash':digest,'signature':sig,'finalized_slot':str(slot),'block_time':blocktime,'payload':payload.hex()});count+=1
    writes+=flush(day,entries);db.rollback();db.close()
    manifest={'schema':1,'experiment':'gate-moe-forward','genesis':GENESIS,'program':PROGRAM,'account':ACCOUNT,'observations':count,'first_source_ms':first_source,'last_source_ms':last_source,'last_finalized_block_time':last_block,'sequence_gaps':gaps,'temporal_gaps':temporal_gaps,'partitions':partitions}
    previous_manifest=None
    if (out/'manifest.json').exists():
        previous_manifest=json.loads((out/'manifest.json').read_text())
    prior_content={k:v for k,v in (previous_manifest or {}).items() if k!='archive_generated_at'}
    manifest['archive_generated_at']=(previous_manifest or {}).get('archive_generated_at') if prior_content==manifest else dt.datetime.now(dt.timezone.utc).isoformat()
    writes+=atomic(out/'manifest.json',canonical(manifest))
    return count,writes

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('db',type=Path);p.add_argument('output',type=Path);a=p.parse_args();count,writes=export(a.db,a.output);print(json.dumps({'observations':count,'changed_files':writes}))
if __name__=='__main__':main()
