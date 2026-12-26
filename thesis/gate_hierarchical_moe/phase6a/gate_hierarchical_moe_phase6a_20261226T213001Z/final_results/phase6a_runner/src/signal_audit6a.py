"""Authenticate monthly signal artifacts and independently reconstruct samples."""
import hashlib,json,os,sys
from datetime import datetime,timezone
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(HERE));import signals6a,chronology6a
EX=ROOT.parent;A=EX/'gate_hierarchical_moe_phase4a_20261224T143203Z';B=EX/'gate_hierarchical_moe_phase5b_20261226T110718Z';H=EX/'gate_hierarchical_moe_phase5a_20261225T152253Z';CUTOFF=1767225600000

def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
if json.loads((ROOT/'receipts/PARENT_MANIFESTS.json').read_text())['status']!='pass_parent_archive_manifests_acceptance_and_frozen_source':raise ValueError('parent metadata prerequisite')
if sha(A/'DESIGN_FROZEN.json')!='4b134c8a52710a0b991cc14dd549bf81a08fa2307d56073d513460f69fd96d37':raise ValueError('4A design mismatch')
design=json.loads((A/'DESIGN_FROZEN.json').read_text());source=B/'phase5b_runner/src/models5b.py';expected=json.loads((B/'CODE_MANIFEST.json').read_text())['src/models5b.py']
if sha(source)!=expected:raise ValueError('5B model source mismatch')
clock=json.loads((H/'receipts/hmm_clock_join.json').read_text());emissions=H/'data/hmm_emissions.npz'
if sha(emissions)!=clock['output_sha256']:raise ValueError('HMM clock changed')
with np.load(emissions,allow_pickle=False) as z:clock_t=z['timestamp']
if len(clock_t)!=2040251 or np.any(clock_t>=CUTOFF) or np.any(np.diff(clock_t)<=0):raise ValueError('invalid clock')
counts={};samples={str(f):0 for f in (1,2,3)};positions=0;last=None
for year in range(2022,2026):
 for month in range(1,13):
  key=f'{year:04d}-{month:02d}';src=A/'features'/f'{key}.npz';out=B/'features'/f'{key}.npz';rec=json.loads((B/'receipts/features'/f'{key}.json').read_text());want=design['feature_months'][key]
  if rec['status']!='verified' or rec['source_sha256']!=want or rec['implementation_sha256']!=expected or sha(src)!=want or sha(out)!=rec['output_sha256']:raise ValueError('feature commitment mismatch '+key)
  with np.load(src,allow_pickle=False) as x, np.load(out,allow_pickle=False) as y:
   t=x['selected_timestamp'];saved_t=y['timestamp'];n=len(t);lo=int(datetime(year,month,1,tzinfo=timezone.utc).timestamp()*1000);end=int(datetime(year+1,1,1,tzinfo=timezone.utc).timestamp()*1000) if month==12 else int(datetime(year,month+1,1,tzinfo=timezone.utc).timestamp()*1000)
   if not n or not np.array_equal(t,saved_t) or not np.array_equal(t,clock_t[positions:positions+n]) or np.any(t<lo) or np.any(t>=end) or np.any(t>=CUTOFF) or np.any(np.diff(t)<=0) or (last is not None and t[0]<=last):raise ValueError('monthly clock mismatch '+key)
   U=x['U'];L=x['L']
   for fold in (1,2,3):
    fit_end=chronology6a.partition(fold)['B_fit'][1];eligible=np.flatnonzero(t<fit_end-chronology6a.HORIZON)
    if len(eligible):
     index=eligible[np.unique(np.linspace(0,len(eligible)-1,min(32,len(eligible)),dtype=np.int64))];actual=signals6a.signals(x[f'X_fold{fold}'][index],U[index],L[index]);archived=y[f'signal_fold{fold}'][index]
     if not np.array_equal(actual,archived):raise ValueError('signal mismatch '+key+' fold '+str(fold))
     samples[str(fold)]+=len(index)
   positions+=n;last=int(t[-1]);counts[str(year)]=counts.get(str(year),0)+n
  print(json.dumps({'stage':'authenticated_signal_month','month':key,'rows':n,'samples':samples}),flush=True)
if counts!={'2022':494461,'2023':516535,'2024':506530,'2025':522725} or positions!=len(clock_t) or min(samples.values())<256:raise ValueError('signal support or sample count')
result={'status':'pass_monthly_signal_bindings_and_samples','annual_counts':counts,'rows':positions,'sample_count':samples,'sample_method':'up to 32 chronological positions per eligible month and fold, including endpoints','source_model_sha256':expected,'adapted_source_sha256':sha(HERE/'signals6a.py'),'remaining':'Validate edge fixtures, active scales, independent bounded labels, saved expert predictions, and all registered support decisions.'};p=ROOT/'receipts/SIGNAL_BINDINGS_SAMPLED.json';fd=os.open(p,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
with os.fdopen(fd,'w') as f:json.dump(result,f,sort_keys=True,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
print(json.dumps(result),flush=True)
