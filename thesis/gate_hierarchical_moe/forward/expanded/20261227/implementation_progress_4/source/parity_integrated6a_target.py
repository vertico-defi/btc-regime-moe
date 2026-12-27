"""One-origin reference-plus-6A checks from bounded historical inputs."""
import hashlib,json,os,sys
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;EX=ROOT.parent;sys.path.insert(0,str(HERE))
from parity_features import month_projection,sha,readj,GRID,TBASE,CUTOFF,A,B
from features import original
from features4a import price_features,book_features
from signals6a import signals
from thin_path import load_candidate
P6=EX/'gate_hierarchical_moe_phase6a_20261226T213001Z';P5=EX/'gate_hierarchical_moe_phase5a_20261225T152253Z';A3=EX/'gate_hierarchical_moe_phase3a_20261221T222741Z';B3=EX/'gate_hierarchical_moe_phase3b_20261222T220651Z';SEEDS=(42,43,44)
def main():
 for name,status in [('PARTIAL_FEATURE_PARITY_V2.json','pass_bounded_historical_feature_samples'),('PARTIAL_6A_DIRECTIONAL_PARITY.json','pass_partial_6a_directional_parity'),('PARTIAL_6A_HMM_PARITY.json','pass_bounded_fold3_causal_hmm_parity'),('PARTIAL_REFERENCE_PARITY.json','pass_six_bounded_reference_checks')]:
  if readj(ROOT/'receipts'/name).get('status')!=status:raise ValueError('missing partial prerequisite '+name)
 candidate=load_candidate();fit=candidate.fit;transform=EX/'gate_hierarchical_moe/runs/phase1/fold3_seed42/transforms.json';tr=readj(transform);mean=np.asarray(tr['mean']);std=np.asarray(tr['std']);expected_keys={v['key'] for v in readj(ROOT/'MODEL_INVENTORY.json')['labels']}
 ff=P6/'forecasts/fold3';fc=readj(ff/'COMMIT.json')
 if sha(ff/'arrays.npz')!=fc['arrays_sha256'] or sha(ff/'binding.json')!=fc['binding_sha256']:raise ValueError('6A forecast commitment')
 with np.load(ff/'arrays.npz',allow_pickle=False) as z:tall=z['timestamp'];p6=z['probabilities']
 hp=P5/'hmm/fold3/filtered.npz';hm=readj(hp.parent/'FILTERED.json')
 if sha(hp)!=hm['arrays_sha256']:raise ValueError('HMM commitment')
 with np.load(hp,allow_pickle=False) as z:ht=z['timestamp'];hq=z['q']
 if np.any(tall>=CUTOFF) or np.any(ht>=CUTOFF):raise ValueError('reserved clock')
 reference={}
 import zipfile
 for source,arms in ((A3,('F','A','N','S')),(B3,('Aj','Nj'))):
  archive=source/('phase3a_four_expert_review_small.zip' if source==A3 else 'phase3b_joint_moe_review_small.zip')
  with zipfile.ZipFile(archive) as z:hashes=json.loads(z.read('CONFIG_FROZEN.json'))['artifact_sha256']
  for seed in SEEDS:
   key=f'data/fold3_seed{seed}_E.npz';path=source/key
   if sha(path)!=hashes[key]:raise ValueError('reference source binding')
   with np.load(path,allow_pickle=False) as z:reference[(source.name,seed)]={'timestamp':z['timestamp'],'B':z['B'],**{a:z['p_'+a] for a in arms},**({'Aj_eq':z['P_Aj'].mean(axis=1),'Nj_eq':z['P_Nj'].mean(axis=1)} if source==B3 else {})}
   if np.any(reference[(source.name,seed)]['timestamp']>=CUTOFF):raise ValueError('reserved reference')
 economic_data={};C=EX/'gate_hierarchical_moe_phase5c_20261226T174325Z'
 for seed in SEEDS:
  folder=B/'forecasts'/f'fold3_e{seed}';c=readj(folder/'COMMIT.json')
  if sha(folder/'arrays.npz')!=c['arrays_sha256'] or sha(folder/'binding.json')!=c['binding_sha256']:raise ValueError('economic forecast binding')
  with np.load(folder/'arrays.npz',allow_pickle=False) as z:ts=z['timestamp'];ep=z['policies'];selected=z['selected'];eb=z['breakout']
  if not np.array_equal(ts,tall):raise ValueError('economic clock')
  ad=C/'accounts'/f'fold3_e{seed}_K6N_p20';ac=readj(ad/'COMMIT.json')
  if sha(ad/'arrays.npz')!=ac['arrays_sha256'] or sha(ad/'binding.json')!=ac['binding_sha256']:raise ValueError('neutral-slot account commitment')
  with np.load(ad/'arrays.npz',allow_pickle=False) as z:neutral_calls=z['calls'];scheduled=z['scheduled']
  economic_data[seed]={'policies':ep,'selected':selected,'breakout':eb,'neutral_calls':neutral_calls,'scheduled':scheduled}
 six_calls={}
 for seed in SEEDS:
  for policy in ('G','GC','H','S','P'):
   folder=P6/'accounts'/f'fold3_e{seed}_{policy}_p20';commit=readj(folder/'COMMIT.json');binding=readj(folder/'binding.json');path=folder/'arrays.npz'
   if binding['lo']!=1735689600000 or binding['end']!=CUTOFF or sha(path)!=commit['arrays_sha256'] or sha(folder/'binding.json')!=commit['binding_sha256']:raise ValueError('6A account binding')
   with np.load(path,allow_pickle=False) as z:six_calls[(seed,policy)]={'calls':z['calls'],'scheduled':z['scheduled']}
 targeted=set()
 for j in range(5):
  for edge in (.45,.55):targeted.update(map(int,tall[np.argsort(abs(p6[:,j]-edge))[:10]]))
 for seed in SEEDS:
  ref=reference[(A3.name,seed)]
  for cutoff in (.07648871093988419,.1,.15,.2,.3,.4,.5):targeted.update(map(int,ref['timestamp'][np.argsort(abs(ref['B']-cutoff))[:10]]))
  for source,arms in ((A3,('F','A','N','S')),(B3,('Aj','Nj','Aj_eq','Nj_eq'))):
   ref=reference[(source.name,seed)]
   for arm in arms:
    for boundary in (.45,.55):targeted.update(map(int,ref['timestamp'][np.argsort(abs(ref[arm]-boundary))[:3]]))
 worst={'state':0.,'6A':0.,'economic':0.,'phase3c':0.,'reference_direction':0.,'reference_breakout':0.};mismatches=0;count=0;prev=month_projection('2024-12')
 for month in range(1,13):
  key=f'2025-{month:02d}';rows=month_projection(key);joined=prev[-30:]+rows;prev=rows;qt=np.asarray([r['utc_ms'] for r in joined],dtype=np.int64);src=A/'features'/f'{key}.npz';out=B/'features'/f'{key}.npz';rec=readj(B/'receipts/features'/f'{key}.json')
  if sha(src)!=rec['source_sha256'] or sha(out)!=rec['output_sha256']:raise ValueError('source commitment')
  with np.load(src,allow_pickle=False) as z:t=z['selected_timestamp']
  added=np.searchsorted(t,np.asarray(sorted(x for x in targeted if int(t[0])<=x<=int(t[-1])),dtype=np.int64));added=added[(added<len(t))];indices=np.unique(np.r_[np.linspace(0,len(t)-1,8,dtype=int),added])
  for idx in indices:
   ts=int(t[idx]);qi=int(np.searchsorted(qt,ts));hi=int(np.searchsorted(ht,ts));fi=int(np.searchsorted(tall,ts))
   if qi<1 or qi>=len(qt) or qt[qi]!=ts or qt[qi-1]!=ts-60000 or hi>=len(ht) or ht[hi]!=ts or fi>=len(tall) or tall[fi]!=ts:raise ValueError('clock join')
   rb=joined[qi]['row'];pb=joined[qi-1]['row'];offset=((ts-TBASE)//100-18000)*8;n=18001*8
   if offset<0 or offset+n>((CUTOFF-TBASE)//100)*8:raise ValueError('reserved boundary')
   with GRID.open('rb',buffering=0) as f:f.seek(offset);data=f.read(n)
   prices=np.frombuffer(data,dtype='<f8')[::600]
   if len(prices)!=31 or np.any(~np.isfinite(prices)) or np.any(prices<=0):raise ValueError('missing grid history')
   original_values=original(prices);ctx=(np.asarray([original_values['log_v'],abs(original_values['T']),abs(original_values['Z'])])-mean)/np.maximum(std,1e-8);h=np.r_[ctx,original_values['I'],original_values['D']];x=np.r_[original_values['T'],original_values['Z'],original_values['J'],original_values['R'],h];u=price_features(np.log(prices));l=book_features(rb['book'],pb['book']);s=signals(x[None,:],u[None,:],l[None,:])[0]
   filt=candidate.hmm
   if hi and ht[hi-1]==ts-60000:filt.t=int(ht[hi-1]);filt.q=hq[hi-1].copy()
   else:filt.t=None;filt.q=None
   actual=candidate.infer({'timestamp_ms':ts,'original':original_values,'signals':s,'X0':x,'price_extra':u,'L1':l,'hmm_emission':[original_values['log_v'],u[1]]})
   if len(expected_keys)!=621 or set(actual['predictions'])!=expected_keys:raise ValueError('candidate roster mismatch')
   worst['state']=max(worst['state'],float(np.max(abs(np.asarray(actual['state'])-hq[hi]))))
   for seed in SEEDS:
    econ=economic_data[seed];names=('E1','E2','E3','E4','E5','E6','F4','Z6','F6','K4','K6','ACT6')
    for j,name in enumerate(names):
     result=actual['predictions'][f'5B.{name}.p20.e{seed}'];expected_p=float(econ['policies'][fi,j]);worst['economic']=max(worst['economic'],abs(result['direction']-expected_p));expected=0 if econ['breakout'][fi]<.2 else (1 if expected_p>=.55 else -1 if expected_p<=.45 else 0);mismatches+=int(result['call']!=expected)
    worst['economic']=max(worst['economic'],abs(actual['predictions'][f'5B.S.p20.e{seed}']['direction']-float(econ['selected'][fi])))
    if econ['scheduled'][fi]:mismatches+=int(actual['predictions'][f'5C.K6N.p20.e{seed}']['call']!=econ['neutral_calls'][fi])
    for policy in ('G','GC','H','S','P'):
     result=actual['predictions'][f'6A.{policy}.p20.e{seed}'];p=result['direction'];j=('G','GC','H','S','P').index(policy);worst['6A']=max(worst['6A'],abs(p-float(p6[fi,j])));saved=six_calls[(seed,policy)]
     if saved['scheduled'][fi]:mismatches+=int(result['call']!=saved['calls'][fi])
    for source,arms in ((A3,('F','A','N','S')),(B3,('Aj','Nj'))):
     archive=reference[(source.name,seed)];ix=int(np.searchsorted(archive['timestamp'],ts))
     if ix>=len(archive['timestamp']) or archive['timestamp'][ix]!=ts:raise ValueError('reference timestamp missing')
     for arm in arms:
      name=('3B.' if arm in ('Aj','Nj') else '3A.')+arm+'.native.e'+str(seed);res=actual['predictions'][name];bp=float(archive['B'][ix]);pr=float(archive[arm][ix]);worst['reference_direction']=max(worst['reference_direction'],abs(res['direction']-pr));worst['reference_breakout']=max(worst['reference_breakout'],abs(res['breakout']-bp));expected=0 if bp<res['threshold'] else (1 if pr>=.55 else -1 if pr<=.45 else 0);mismatches+=int(res['call']!=expected)
      for label in ('native','p10','p15','p20','p30','p40','p50'):
       z=actual['predictions'][f'3C.{arm}.{label}.e{seed}'];worst['phase3c']=max(worst['phase3c'],abs(z['direction']-pr));expected=0 if bp<z['threshold'] else (1 if pr>=.55 else -1 if pr<=.45 else 0);mismatches+=int(z['call']!=expected)
      if arm in ('Aj','Nj'):
       pr_eq=float(archive[arm+'_eq'][ix]);z=actual['predictions'][f'3C.{arm}_eq.native.e{seed}'];worst['phase3c']=max(worst['phase3c'],abs(z['direction']-pr_eq));expected=0 if bp<z['threshold'] else (1 if pr_eq>=.55 else -1 if pr_eq<=.45 else 0);mismatches+=int(z['call']!=expected)
   count+=1
  print(json.dumps({'stage':'connected_historical_parity','month':key,'origins':count,'max_abs':worst,'reference_call_mismatches':mismatches}),flush=True)
 if count<96 or worst['state']>1e-10 or worst['6A']>1e-12 or worst['economic']>1e-12 or worst['phase3c']>1e-12 or worst['reference_direction']>1e-12 or worst['reference_breakout']>1e-6 or mismatches:raise ValueError('connected historical parity failed')
 value={'status':'pass_sampled_connected_6a_target_parity','origins':count,'candidate_labels':621,'years':[2025],'max_abs':worst,'call_mismatches':mismatches,'scope':'One-origin historical features, causal state step from independently verified previous state, frozen reference, 3C, 5B, 5C and 6A calculations; includes 6A direction-threshold-nearest cases and 6A scheduled account calls.','limitations':['Other connected families, full roster, complete replay accounting, performance and live feed are not certified.'],'adapter_sha256':sha(HERE/'thin_path.py')};p=ROOT/'receipts/PARTIAL_INTEGRATED6A_TARGET_PARITY.json';fd=os.open(p,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
 with os.fdopen(fd,'w') as f:json.dump(value,f,sort_keys=True,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
 print(json.dumps(value),flush=True)
if __name__=='__main__':main()
