"""Independently verify private fill timestamps and joint probabilities."""
import collections,hashlib,json,re,sys
from datetime import datetime,timezone
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
sys.path.insert(0,str(ROOT/'phase5a_runner/src'))
import numpy as np
from worker5a import Context
ctx=Context();P4A=ROOT.parent/'gate_hierarchical_moe_phase4a_20261224T143203Z';P4B=ROOT.parent/'gate_hierarchical_moe_phase4b_20261225T084552Z'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text())
lock=read(ROOT/'receipts/annual/ALL_VERIFIED.json');records={r['key']:r for r in lock['records']};groups=collections.defaultdict(list)
for case in read(HERE/'private/inspection_rows.json'):groups[case['key']].extend(case['rows'])
count=0
for key,rows in groups.items():
 if not ctx.guard():raise RuntimeError('lost guard')
 m=re.fullmatch(r'fold([123])_e(42|43|44)_g(42|43|44)_(X1H?)_([AN])_p20',key)
 if not m:raise ValueError('bad key')
 f,e,g,c,a=m.groups();rec=records[key]
 if rec['origin']=='4a':account=P4A/'cells'/f'fold{f}_seed{e}'/'accounts'/f'X1_{a}_p20'/'account.npz'
 elif rec['origin']=='4b':account=P4B/'accounts'/key/'account.npz'
 else:account=ROOT/'accounts'/key/'account.npz'
 if sha(account)!=rec['account_sha256']:raise ValueError('account hash')
 bank=P4A/'forecasts'/f'fold{f}_seed{e}'/'E.npz';marker=read(bank.parent/'COMMIT.json')
 if sha(bank)!=marker['E_sha256']:raise ValueError('bank hash')
 with np.load(bank,allow_pickle=False) as z:t=z['timestamp']
 with np.load(account,allow_pickle=False) as z:trades=z['trades']
 for row in rows:
  b=row['breakout_probability']
  for v in row['matched_gates'].values():
   p=v['direction_probability'];joint=v['joint_mass'];expected=(b*p,b*(1-p),1-b)
   if not np.allclose([joint['upper'],joint['lower'],joint['neither']],expected,rtol=0,atol=1e-15):raise ValueError('joint probability mismatch')
  if row['fill'] is not None:
   ts=int(datetime.fromisoformat(row['utc']).timestamp()*1000);i=int(np.searchsorted(t,ts));match=trades[trades['index']==i]
   if len(match)!=1:raise ValueError('fill identity')
   for field,source in (('entry_utc','entry'),('exit_utc','exit')):
    expected=datetime.fromtimestamp(int(match[0][source])/1000,timezone.utc).isoformat()
    if row['fill'][field]!=expected:raise ValueError('fill timestamp mismatch')
   count+=1
result={'status':'pass_private_fill_timestamp_and_joint_comparison','fill_rows_checked':count,'key_groups':len(groups),'scope':'authenticated saved pre-2026 records; individual rows private'}
with (HERE/'INSPECTION_TIMES.json').open('x') as out:json.dump(result,out,sort_keys=True,indent=2);out.write('\n')
print(json.dumps(result,sort_keys=True),flush=True)
