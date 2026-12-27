"""Rebuild causal clock and filter state from a locked production journal.

This module provides no feed, launcher, handover action or authorization. It
must be integrated and tested against the eventual real production worker.
"""
import json,math,sys,zlib
from decimal import Decimal
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent/'gate_moe_forward_expanded/src'))
from features import Clock,WARM
def restore(engine,journal,mean,std):
 if journal.session_id is not None or journal.db.in_transaction:raise ValueError('recovery requires a locked, idle journal')
 if journal.last is None:
  if engine.last is not None:raise ValueError('unexpected engine state')
  return {'status':'fresh_no_checkpoint','clock_rows':0,'filter_restored':False}
 if engine.last!=journal.last:raise ValueError('engine and committed journal disagree')
 rows=journal.db.execute('SELECT t,exchange_ms,receive_ms,book_id,bid,bid_size,ask,ask_size FROM ticks ORDER BY t DESC LIMIT ?', (WARM+600,)).fetchall();rows.reverse()
 if not rows or rows[-1][0]!=journal.last:raise ValueError('missing final recovery slot')
 clock=Clock(mean,std)
 for t,exchange,receive,book_id,bid,bs,ask,az in rows:
  values=(exchange,receive,book_id,bid,bs,ask,az)
  if all(v is None for v in values):q=None
  elif any(v is None for v in values):raise ValueError('partial persisted quote')
  else:q={'exchange_ms':exchange,'receive_ms':receive,'id':book_id,'bid':bid,'bid_size':bs,'ask':ask,'ask_size':az,'mid':str((Decimal(bid)+Decimal(ask))/2)}
  clock.tick(t,q)
 if clock.last!=journal.last:raise ValueError('clock recovery mismatch')
 latest=journal.db.execute('SELECT t,payload FROM decisions WHERE t<=? ORDER BY t DESC LIMIT 1',(journal.last,)).fetchone();f=engine.models.hmm
 if f.t is not None or f.q is not None:raise ValueError('filter must start unloaded')
 if latest is not None:
  t,raw=latest;action=json.loads(zlib.decompress(raw));q=np.asarray(action.get('state'),dtype=np.float64)
  if type(t) is not int or t%60000 or action.get('timestamp_ms')!=t or q.shape!=(6,) or not np.isfinite(q).all() or np.any(q<0) or abs(float(q.sum())-1)>1e-12:raise ValueError('invalid persisted filter state')
  f.t=t;f.q=q.copy()
 engine.clock=clock
 return {'status':'reconstructed_from_committed_journal_only','clock_rows':len(rows),'clock_last':clock.last,'filter_restored':latest is not None,'last_filter_timestamp':None if latest is None else latest[0],'limitations':['Caller must ensure journal and engine identities are authenticated.','Recovery is not deployment authorization.']}
