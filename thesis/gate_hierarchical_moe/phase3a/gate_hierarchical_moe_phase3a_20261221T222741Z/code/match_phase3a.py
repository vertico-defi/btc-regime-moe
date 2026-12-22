"""Match complete Phase 2 ledgers by actual entry slot and side.

Results are additive log-wealth components; they are not Sharpe contributions.
"""
from collections import defaultdict
import math
import numpy as np

def require(ok,message):
 if not ok:raise ValueError('Phase 3A trade matching: '+message)

def indexed(account,trace):
 t=np.asarray(trace['timestamp'],dtype=np.int64);slots=t//100;trades=account['trades'];out={};last=-1
 for trade in trades:
  entry=int(trade['entry_slot']);exit_=int(trade['exit_slot']);side=int(trade['side']);require(entry>last and entry<exit_ and side in (-1,1),'duplicate or overlapping ledger');last=exit_;j=int(np.searchsorted(slots,entry-1));require(j<len(slots) and slots[j]==entry-1,'entry not on decision clock');require(bool(trace['order'][j]),'entry without submitted order');key=(entry,side);require(key not in out,'duplicate entry key');require(trade['return']>-1,'invalid log return');out[key]=(j,trade)
 require(math.isclose(math.fsum(math.log1p(q['return']) for _,q in out.values()),math.log(account['equity']),abs_tol=1e-9,rel_tol=1e-10),'trade logs do not equal terminal wealth')
 return out

def match(left_name,right_name,left,right,left_trace,right_trace,cutoff):
 require(np.array_equal(left_trace['timestamp'],right_trace['timestamp']),'different decision clocks');require(np.array_equal(left_trace['B'],right_trace['B']),'different breakout clocks');require(np.array_equal(left_trace['group'],right_trace['group']),'different feature groups')
 traces={left_name:left_trace,right_name:right_trace};accounts={left_name:left,right_name:right};ledgers={left_name:indexed(left,left_trace),right_name:indexed(right,right_trace)};a=ledgers[left_name];b=ledgers[right_name];stats=defaultdict(lambda:[0,0,0.]);counts=defaultdict(int);logs=defaultdict(float);example=None
 closing={name:set(int(t['exit_slot']) for t in accounts[name]['trades']) for name in accounts}
 cancelled={name:set(int(e[0]) for e in accounts[name]['events'] if e[1]=='cancel_entry') for name in accounts}
 for key in sorted(a.keys()|b.keys()):
  owner=left_name if key in a else right_name;other=right_name if owner==left_name else left_name;j,trade=ledgers[owner][key];own=traces[owner];q=traces[other];reason=trade['reason'];require(reason in ('hit','timeout','gap'),'unknown exit reason');logret=math.log1p(trade['return'])
  if key in a and key in b:
   k,opposite=b[key];require(j==k,'matched decision differs')
   for field in ('entry_price','exit_slot','exit_price','reason','return'):require(trade[field]==opposite[field],'common trade mismatch: '+field)
   category='common';screen='common';state='common'
  else:
   category='left_only' if owner==left_name else 'right_only';logs[category]+=logret;slot=int(q['timestamp'][j]//100);prob=float(q['direction'][j]);bpass=float(q['B'][j])>=cutoff;other_side=1 if bpass and prob>=.55 else (-1 if bpass and prob<=.45 else 0);screen='same_side' if other_side==key[1] else ('opposite_side' if other_side else 'blocked')
   if not q['scheduled'][j]:state='calendar_blocked'
   elif slot in closing[other]:state='closing_tick'
   elif q['pending'][j]==2:state='pending_exit'
   elif q['position'][j]!=0:state='occupied'
   elif q['order'][j]:state='simultaneous_order_cancelled' if slot+1 in cancelled[other] else 'simultaneous_order'
   else:state='flat'
   require(not (state=='flat' and screen=='same_side'),'unexplained flat opportunity')
   if example is None:example={'contrast':left_name+'-'+right_name,'owner':owner,'category':category,'decision_utc_ms':int(q['timestamp'][j]),'side':key[1],'reason':reason,'counterpart_screen':screen,'counterpart_state':state}
  counts[category]+=1;v=stats[(category,screen,state,reason,int(own['group'][j]))];v[0]+=1;v[1]+=int(trade['exit_slot'])-int(trade['entry_slot']);v[2]+=logret
 require(counts['common']+counts['left_only']==len(a) and counts['common']+counts['right_only']==len(b),'trade counts do not reconcile')
 difference=logs['left_only']-logs['right_only'];actual=math.log(left['equity'])-math.log(right['equity']);require(math.isclose(difference,actual,abs_tol=1e-9,rel_tol=1e-10),'matched log-wealth identity')
 rows=[{'contrast':left_name+'-'+right_name,'category':c,'counterpart_screen':s,'counterpart_state':st,'reason':r,'group':g,'trades':v[0],'duration_seconds':v[1]/10.,'log_growth':v[2]} for (c,s,st,r,g),v in sorted(stats.items())]
 opposite_pairs=sum(1 for (slot,side) in a if (slot,-side) in b)
 summary={'opposite_entry_pairs':opposite_pairs,'contrast':left_name+'-'+right_name,'common':counts['common'],'left_only':counts['left_only'],'right_only':counts['right_only'],'net_fills':len(a)-len(b),'left_only_log':logs['left_only'],'right_only_log':logs['right_only'],'log_difference':difference}
 return summary,rows,example
