#!/usr/bin/env python3
"""Compare a finalized account with its privately archived SQLite source records."""
import argparse
import base64
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import urllib.request
from codec import decode

RPC = 'https://api.devnet.solana.com'
D = lambda n: Decimal(str(n))

def close(actual, expected, label):
    if expected is None:
        if actual is not None: raise ValueError(f'{label}: expected unavailable')
    elif actual is None or abs(D(actual) - expected) > Decimal('0.000001'):
        raise ValueError(f'{label}: fixed-point mismatch')

def reconcile(payload, source):
    d=decode(payload); cp=source['checkpoint']; grid=source['grid']; sig=source['signature']
    if d['source_timestamp_ms'] != cp['t'] or cp['t'] != grid['t'] or d['last_inference_ms'] != source['inference_ms']:
        raise ValueError('source timestamps mismatch')
    mid=(D(grid['bid'])+D(grid['ask']))/2 if grid['bid'] is not None and grid['ask'] is not None else None
    if len(d['portfolios']) != 18 or len(cp['accounts']) != 18: raise ValueError('incorrect account count')
    for row in d['portfolios']:
        a=cp['accounts'][row['model_id']]; start=D(a['start']); cash=D(a['cash']); pos=a['position']; halted=a['halted']
        pnl=Decimal(0) if not pos else D(a['qty'])*(mid-D(a['entry'])) if mid is not None else None
        equity=cash+pnl if pnl is not None and not halted else None
        status='unavailable' if halted or equity is None or source['inference_ms'] is None else ('stale' if d['snapshot_timestamp_ms']-cp['t']>180000 or d['snapshot_timestamp_ms']-source['inference_ms']>180000 else 'available')
        if start != D(sig['start']) or row['position']!=pos or row['trades']!=a['trades'] or row['turnover']!=a['turnover'] or row['status']!=status or row['last_inference_ms']!=source['inference_ms']:
            raise ValueError(f"{row['model_id']}: account metadata mismatch")
        for field,value in [('equity',equity),('initial_equity',start),('realized_pnl',cash-start),('unrealized_pnl',None if halted else pnl),('cumulative_return',equity/start-1 if equity is not None else None),('max_drawdown',D(a['max_drawdown']))]: close(row[field],value,f"{row['model_id']} {field}")
    return len(d['portfolios'])

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('account');parser.add_argument('program');parser.add_argument('history',type=Path);args=parser.parse_args()
    body=json.dumps({'jsonrpc':'2.0','id':1,'method':'getAccountInfo','params':[args.account,{'encoding':'base64','commitment':'finalized'}]}).encode()
    req=urllib.request.Request(RPC,data=body,headers={'Content-Type':'application/json'})
    with urllib.request.urlopen(req,timeout=20) as response: result=json.load(response)['result']
    account=result['value'];
    if not account or account['owner']!=args.program: raise ValueError('missing account or wrong owner')
    raw=base64.b64decode(account['data'][0],validate=True)
    if len(raw)!=2640 or raw[:8]!=b'VRSNAP01' or int.from_bytes(raw[124:128],'little')!=1256: raise ValueError('invalid account layout')
    seq=int.from_bytes(raw[40:48],'little');payload=raw[128:1384];digest=hashlib.sha256(payload).hexdigest()
    if digest!=raw[48:80].hex(): raise ValueError('invalid committed hash')
    matches=[x for line in args.history.read_text().splitlines() if (x:=json.loads(line))['sequence']==str(seq) and x['hash']==digest and x.get('source')]
    if not matches: raise ValueError('no matching local source archive; retry if publication is in progress')
    count=reconcile(payload,matches[-1]['source']);print(json.dumps({'sequence':str(seq),'portfolios':count,'hash':digest,'rpc_context_slot':result['context']['slot'],'commit_signature':matches[-1].get('commit_signature')}))
if __name__=='__main__': main()
