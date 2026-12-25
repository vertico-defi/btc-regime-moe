"""Aggregate previously verified post-lock predictive scores; no replay or fit."""
import hashlib,json,math,sys
from collections import defaultdict
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'phase5a_runner/src'))
import annual_lock5a,hmmfit5a
from keys5a import KEYS
from worker5a import Context

META={'fold','e','g','condition','arm','screen','version','expert','bin'}
def mean(values):
 good=[float(v) for v in values if v is not None and math.isfinite(float(v))]
 return {'mean':sum(good)/len(good) if good else None,'valid':len(good),'undefined':len(values)-len(good)}

def reduce_rows(rows, dimensions):
 groups=defaultdict(list)
 for row in rows:groups[tuple(row[k] for k in dimensions)].append(row)
 out=[]
 for key,items in sorted(groups.items()):
  if len(items)!=9:raise ValueError('expected nine crossed seed pairs per aggregate')
  names=sorted(set(items[0])-META)
  if any(set(row)-META!=set(names) for row in items):raise ValueError('metric schema changed')
  values={}
  for name in names:
   seq=[row[name] for row in items]
   if all(isinstance(v,(int,float)) and not isinstance(v,bool) or v is None for v in seq):values[name]=mean(seq)
   elif all(isinstance(v,list) and len(v)==4 for v in seq):values[name]=[mean([v[i] for v in seq]) for i in range(4)]
   else:raise ValueError('unsupported metric '+name)
  out.append({**dict(zip(dimensions,key)),'crossed_seed_pairs':len(items),'metrics':values})
 return out

def aggregate(records):
 if len(records)!=108:raise ValueError('score inventory')
 prediction=[];gate=[];reliability=defaultdict(list);experts={};slopes=defaultdict(list)
 for x in records:
  prediction.extend(x['prediction']);gate.extend(x['gate_stability'])
  key=tuple(x['key'].split('_'));slopes[(key[0],key[3],key[4])].append(x['C_slope'])
  for row in x['reliability']:
   k=tuple(row[n] for n in ('fold','condition','arm','screen','version','bin'));reliability[k].append(row)
  for row in x['expert_prediction']:
   key=tuple(row[n] for n in ('fold','e','expert','screen'))
   clean={n:v for n,v in row.items() if n not in {'g','condition','arm'}}
   if key in experts and experts[key]!=clean:raise ValueError('frozen expert scores differ across repeated gate cells')
   experts[key]=clean
 rel=[]
 for k,items in sorted(reliability.items()):
  count=sum(v['count'] for v in items)
  if count<=0:raise ValueError('empty reliability bin')
  rel.append({**dict(zip(('fold','condition','arm','screen','version','bin'),k)),
              'repeated_seed_pair_observations':count,'seed_pairs_with_bin':len(items),
              'mean_probability':sum(v['count']*v['mean_probability'] for v in items)/count,
              'observed_rate':sum(v['count']*v['observed_rate'] for v in items)/count})
 return {'schema':'phase5a-predictive-score-addendum-v1',
  'interpretation':'Means across nine crossed seed pairs per fold; reliability counts repeat shared dates and are not independent samples.',
  'prediction':reduce_rows(prediction,('fold','condition','arm','screen','version')),
  'gate_stability':reduce_rows(gate,('fold','condition','arm','screen')),
  'reliability':rel,'unique_bank_expert_scores':[experts[k] for k in sorted(experts)],
  'C_scoring_slopes':[{'fold':int(k[0][4:]),'condition':k[1],'arm':k[2],**mean(v)} for k,v in sorted(slopes.items())]}

def main():
 ctx=Context(); design=hmmfit5a.sha(ROOT/'DESIGN_FROZEN.json');lock=annual_lock5a.verify(ROOT,design,ctx.guard)
 science=json.loads((ROOT/'SCIENCE_COMPLETE.json').read_text());records=[]
 for k in KEYS:
  if not ctx.guard():raise RuntimeError('resource guard lost')
  rel='receipts/stages/score/'+k.name+'.json';receipt=ROOT/rel
  if science['files'].get(rel)!=hmmfit5a.sha(receipt):raise ValueError('score receipt differs from scientific commitment')
  stage=json.loads(receipt.read_text());artifact='scores/'+k.name+'/score.json';path=ROOT/artifact
  if stage['artifacts'][artifact]['sha256']!=hmmfit5a.sha(path):raise ValueError('score artifact changed')
  obj=json.loads(path.read_text())
  if obj.get('status')!='pass_post_account_scoring' or obj.get('key')!=k.name or obj.get('design_sha256')!=design or obj.get('annual_lock_sha256')!=lock['sha256']:raise ValueError('score provenance mismatch')
  records.append(obj)
 result=aggregate(records);result['design_sha256']=design;result['annual_lock_sha256']=lock['sha256'];result['source_score_count']=len(records)
 path=ROOT/'score_addendum/predictive_scores.json';hmmfit5a._write_once(path,(json.dumps(result,sort_keys=True,allow_nan=False,indent=2)+'\n').encode())
 rec={'status':'pass_aggregate_scores','design_sha256':design,'annual_lock_sha256':lock['sha256'],'source_score_count':108,'output_sha256':hmmfit5a.sha(path),'scope':'aggregate predictive metrics, no individual decisions or live observations'}
 hmmfit5a._write_once(ROOT/'score_addendum/VERIFIED.json',(json.dumps(rec,sort_keys=True)+'\n').encode());print(json.dumps(rec,sort_keys=True),flush=True)

if __name__=='__main__':main()
