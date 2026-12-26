#!/usr/bin/env python3
"""Collect locally retained publisher receipts into an independent verified archive.

Read-only toward the publisher and Solana; SQLite is an append-only observation
store. Run under a single-instance lock. This does not publish to GitHub.
"""
import argparse
import base64
import datetime as dt
import hashlib
import json
from pathlib import Path
import shutil
import sqlite3
import struct
import sys
import time
import urllib.request

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from codec import encode
from reconcile import reconcile
RPC='https://api.devnet.solana.com'
GENESIS='EtWTRABZaYq6iMfeYKouRu166VU2xqa1wcaWoxPkrZBG'
PROGRAM='AMtYRDH44RBPXRFLnkx54x88cDXPDivPWt2GuDbZqWbk'
ACCOUNT='DyMSYGD5N6q4ybLrVrEPyhyTi3qCwbCXCs3DfRkxTjnL'
AUTHORITY='3qbFEJvpoP2U6TgRsbZYH3Fdsv1JxbpWwNeePRk9aNZ5'
MIN_FREE=20*1024**3
ALPHABET='123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz'
_LAST_TRANSACTION_REQUEST=0.0

def unbase58(s):
    n=0
    for c in s: n=n*58+ALPHABET.index(c)
    return bytes(len(s)-len(s.lstrip('1'))) + (n.to_bytes((n.bit_length()+7)//8,'big') if n else b'')

def rpc(method,params):
    global _LAST_TRANSACTION_REQUEST
    if method=='getTransaction':
        delay=3.0-(time.monotonic()-_LAST_TRANSACTION_REQUEST)
        if delay>0: time.sleep(delay)
        _LAST_TRANSACTION_REQUEST=time.monotonic()
    body=json.dumps({'jsonrpc':'2.0','id':1,'method':method,'params':params}).encode()
    req=urllib.request.Request(RPC,data=body,headers={'content-type':'application/json'})
    with urllib.request.urlopen(req,timeout=15) as response: result=json.load(response)
    if 'error' in result: raise ValueError(f'RPC {method}: {result["error"].get("message", "error")}')
    return result['result']

def complete_lines(path,offset,limit):
    with Path(path).open('rb') as f:
        f.seek(offset)
        for _ in range(limit):
            line=f.readline(1024*1024)
            if not line: return
            if not line.endswith(b'\n'): return
            yield f.tell(),json.loads(line)

def setup(db):
    db.executescript('''CREATE TABLE IF NOT EXISTS metadata (key TEXT PRIMARY KEY, value TEXT NOT NULL);
      CREATE TABLE IF NOT EXISTS cursors (name TEXT PRIMARY KEY, offset INTEGER NOT NULL);
      CREATE TABLE IF NOT EXISTS receipts (sequence INTEGER PRIMARY KEY, hash TEXT NOT NULL, signature TEXT, slot INTEGER, begin_signature TEXT, observed TEXT);
      CREATE TABLE IF NOT EXISTS observations (sequence INTEGER PRIMARY KEY, hash TEXT NOT NULL, signature TEXT NOT NULL, slot INTEGER NOT NULL, block_time INTEGER, payload BLOB NOT NULL, source_ms INTEGER NOT NULL, inference_ms INTEGER, captured_ms INTEGER NOT NULL);
      CREATE TRIGGER IF NOT EXISTS observations_no_update BEFORE UPDATE ON observations BEGIN SELECT RAISE(ABORT,'append-only'); END;
      CREATE TRIGGER IF NOT EXISTS observations_no_delete BEFORE DELETE ON observations BEGIN SELECT RAISE(ABORT,'append-only'); END;''')
    for key,value in [('genesis',GENESIS),('program',PROGRAM),('account',ACCOUNT),('authority',AUTHORITY)]:
        previous=db.execute('SELECT value FROM metadata WHERE key=?',(key,)).fetchone()
        if previous and previous[0]!=value: raise ValueError('archive epoch identity mismatch; preserve and configure a new archive')
        db.execute('INSERT OR IGNORE INTO metadata VALUES (?,?)',(key,value))
    db.commit()

def tx_instruction(tx,seq,op,digest=None):
    if not tx or not tx.get('meta') or tx['meta'].get('err') is not None: raise ValueError('transaction unavailable or failed')
    m=tx['transaction']['message']; keys=m['accountKeys']
    if not keys or keys[0]!=AUTHORITY: raise ValueError('unexpected fee payer')
    found=[]
    for ix in m['instructions']:
        if keys[ix['programIdIndex']]!=PROGRAM or not any(keys[i]==ACCOUNT for i in ix['accounts']): continue
        data=unbase58(ix['data'])
        if len(data)>=9 and data[0]==op and int.from_bytes(data[1:9],'little')==seq: found.append(data)
    expected=9 if op==3 else 41
    if len(found)!=1 or len(found[0])!=expected or (digest is not None and found[0][9:]!=bytes.fromhex(digest)): raise ValueError('transaction instruction mismatch')
    return tx

def cursor(db,name):
    r=db.execute('SELECT offset FROM cursors WHERE name=?',(name,)).fetchone();return r[0] if r else 0

def set_cursor(db,name,offset): db.execute('INSERT INTO cursors VALUES (?,?) ON CONFLICT(name) DO UPDATE SET offset=excluded.offset',(name,offset))

def collect(db,history,receipts,query=rpc,limit=8):
    if query('getGenesisHash',[])!=GENESIS: raise ValueError('unexpected network genesis')
    value=query('getAccountInfo',[ACCOUNT,{'encoding':'base64','commitment':'finalized'}])['value']
    if not value or value['owner']!=PROGRAM: raise ValueError('research account unavailable or wrong owner')
    raw=base64.b64decode(value['data'][0],validate=True)
    if len(raw)!=2640 or raw[:8]!=b'VRSNAP01' or raw[8:40]!=unbase58(AUTHORITY): raise ValueError('invalid research account')
    latest=int.from_bytes(raw[40:48],'little')
    if latest and (int.from_bytes(raw[124:128],'little')!=1256 or hashlib.sha256(raw[128:1384]).digest()!=raw[48:80]): raise ValueError('invalid committed payload')
    last=db.execute('SELECT MAX(sequence) FROM observations').fetchone()[0] or 0
    if latest<last: raise ValueError('sequence regression: possible reset; preserve archive and start a reviewed epoch')
    receipt_end=cursor(db,'receipts'); receipt_rows=[]
    if Path(receipts).stat().st_size<receipt_end: raise ValueError('receipt file truncated')
    for end,row in complete_lines(receipts,receipt_end,2048): receipt_rows.append(row);receipt_end=end
    with db:
        for r in receipt_rows:
            if r.get('account')!=ACCOUNT: raise ValueError('receipt account mismatch')
            seq=int(r['sequence']); digest=r['hash']; commit=r.get('commit') or {};begin=r.get('begin') or {}
            sig=commit.get('signature');slot=commit.get('slot');begin_sig=begin.get('signature')
            old=db.execute('SELECT hash,signature,slot,begin_signature FROM receipts WHERE sequence=?',(seq,)).fetchone()
            if old and (old[0]!=digest or (old[1] and sig and old[1]!=sig) or (old[2] and slot and old[2]!=int(slot)) or (old[3] and begin_sig and old[3]!=begin_sig)): raise ValueError('conflicting receipt sequence')
            if not old: db.execute('INSERT INTO receipts VALUES (?,?,?,?,?,?)',(seq,digest,sig,int(slot) if slot else None,begin_sig,r.get('time')))
            elif sig and not old[1]: db.execute('UPDATE receipts SET signature=?,slot=?,begin_signature=?,observed=? WHERE sequence=?',(sig,int(slot) if slot else None,begin_sig,r.get('time'),seq))
        set_cursor(db,'receipts',receipt_end)
    hist_end=cursor(db,'history'); count=0
    if Path(history).stat().st_size<hist_end: raise ValueError('history file truncated')
    for end,item in complete_lines(history,hist_end,limit):
        seq=int(item['sequence']);digest=item['hash'];payload=encode(item['snapshot'])
        if hashlib.sha256(payload).hexdigest()!=digest: raise ValueError('snapshot hash mismatch')
        rec=db.execute('SELECT hash,signature,slot,begin_signature,observed FROM receipts WHERE sequence=?',(seq,)).fetchone()
        if not rec or not rec[1] or not rec[2] or not rec[3]: raise ValueError(f'sequence {seq} lacks a complete verifiable receipt')
        if rec[0]!=digest or item.get('commit_signature')!=rec[1] or int(item['finalized_slot'])!=rec[2]: raise ValueError('history/receipt mismatch')
        if not item.get('source'): raise ValueError('source record unavailable for reconciliation')
        reconcile(payload,item['source'])
        old=db.execute('SELECT hash,signature,payload FROM observations WHERE sequence=?',(seq,)).fetchone()
        if old:
            if old!=(digest,rec[1],payload): raise ValueError('conflicting archived sequence')
        else:
            if seq>latest: raise ValueError('receipt sequence ahead of finalized account')
            if seq==latest and raw[48:80].hex()!=digest: raise ValueError('latest account hash mismatch')
            opts={'encoding':'json','commitment':'finalized','maxSupportedTransactionVersion':0}
            begin=tx_instruction(query('getTransaction',[rec[3],opts]),seq,1,digest)
            commit=tx_instruction(query('getTransaction',[rec[1],opts]),seq,3)
            if commit['slot']!=rec[2] or begin['slot']>commit['slot']: raise ValueError('transaction slot mismatch')
            s=item['snapshot']
            with db: db.execute('INSERT INTO observations VALUES (?,?,?,?,?,?,?,?,?)',(seq,digest,rec[1],rec[2],commit.get('blockTime'),payload,s['source_timestamp_ms'],s.get('last_inference_ms'),s['snapshot_timestamp_ms']))
            count+=1
        with db:set_cursor(db,'history',end)
    return count

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--db',type=Path,default=ROOT/'archive'/'private'/'archive.sqlite3');p.add_argument('--history',type=Path,default=ROOT/'state'/'history.jsonl');p.add_argument('--receipts',type=Path,default=ROOT/'state'/'receipts.jsonl');p.add_argument('--limit',type=int,default=8);a=p.parse_args()
    if not 1<=a.limit<=32: raise ValueError('limit must be 1..32')
    if shutil.disk_usage(ROOT).free<MIN_FREE: raise RuntimeError('disk reserve guard: less than 20 GiB available')
    a.db.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    db=sqlite3.connect(a.db,timeout=1);db.execute('PRAGMA synchronous=FULL');setup(db)
    n=collect(db,a.history,a.receipts,limit=a.limit);last=db.execute('SELECT MAX(sequence) FROM observations').fetchone()[0];db.close();print(json.dumps({'collected':n,'latest_sequence':last}))
if __name__=='__main__':main()
