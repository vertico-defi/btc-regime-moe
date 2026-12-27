"""Diagnose early float32 batching on historical pre-2026 samples."""
import hashlib,json,os,sys,zipfile
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;EX=ROOT.parent;sys.path.insert(0,str(HERE));from early_models import Models
A=EX/'gate_hierarchical_moe';B=EX/'gate_hierarchical_moe_phase1b_20261219';SOURCE=EX/'gate_hierarchical_moe_phase2_20261221T095433Z/data/development_features.npz';STOP=1767225600000

def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def main():
 bind=json.loads((ROOT/'receipts/EARLY_MODEL_BINDINGS.json').read_text());az=A/'gate_hierarchical_moe_phase1_review.zip';bz=B/'phase1b_review.zip'
 if sha(az)!=bind['phase1_archive_sha256'] or sha(bz)!=bind['phase1b_archive_sha256'] or sha(SOURCE)!='a9c8b75542b286496b1a8a7e027aecd22f572cae8a09cbc596c9145c301befff':raise ValueError('source identity')
 with zipfile.ZipFile(az) as z:am={x['path']:x['sha256'] for x in json.loads(z.read('MANIFEST.json'))}
 with zipfile.ZipFile(bz) as z:bm={x['path']:x['sha256'] for x in json.loads(z.read('MANIFEST.json'))}
 path=A/'runs/phase1/fold3_seed42/predictions_e.npz';rel=str(path.relative_to(A))
 if sha(path)!=am[rel]:raise ValueError('reference binding')
 with np.load(path,allow_pickle=False) as z:t=z['timestamp'];raw=z['directions'];cal=z['calibrated_directions']
 if np.any(t>=STOP):raise ValueError('reserved clock')
 streams={}
 for budget in (50,300):
  for kind in ('affine','nonlinear'):
   for second in ('real','neutral'):
    rel=f'runs/fold3_seed42/budget{budget}/{kind}_{second}_forecast.npz';p=B/rel
    if sha(p)!=bm[rel]:raise ValueError('1B forecast binding')
    with np.load(p,allow_pickle=False) as z:tt=z['timestamp'];r=z['direction'];c=z['calibrated_direction']
    if np.any(tt>=STOP):raise ValueError('reserved clock')
    pos=np.searchsorted(tt,t)
    if np.any(pos>=len(tt)) or not np.array_equal(tt[pos],t):raise ValueError('stream join')
    streams[(budget,kind,second)]=(r[pos],c[pos])
 idx=np.unique(np.r_[np.linspace(0,len(t)-1,96,dtype=int),*[np.argsort(abs(v-boundary))[:3] for v in [raw[:,j] for j in range(7)]+[p for pair in streams.values() for p in pair] for boundary in (.45,.55)]])
 with np.load(SOURCE,allow_pickle=False) as z:f={k:z[k] for k in ('timestamp','log_v','T','Z','J','R','I','D')}
 if np.any(f['timestamp']>=STOP):raise ValueError('reserved feature clock')
 pos=np.searchsorted(f['timestamp'],t[idx]);model=Models();names=('trend','reversion','fixed','constant','affine','neural','unrestricted');batches={}
 for repeat in (1,2,4,8,16,32,64,128,256):
  errors={};mismatch={}
  for j,i in enumerate(idx):
   row={k:float(v[pos[j]]) for k,v in f.items() if k!='timestamp'};out=model.predict(row,42,repeat)
   for n,name in enumerate(names):
    for mode,saved in (('raw',raw[i,n]),('calibrated',cal[i,n])):
     key='1.'+name+'.'+mode;v=out[('1',name,mode)][1];errors[key]=max(errors.get(key,0.),abs(v-float(saved)));mismatch[key]=mismatch.get(key,0)+int((v>=.55)!=(saved>=.55) or (v<=.45)!=(saved<=.45))
   for (budget,kind,second),pair in streams.items():
    for mode,saved in (('raw',pair[0][i]),('calibrated',pair[1][i])):
     key=f'1B.{kind}.{second}.{budget}.{mode}';v=out[('1B',f'{kind}.{second}.budget{budget}',mode)][1];errors[key]=max(errors.get(key,0.),abs(v-float(saved)));mismatch[key]=mismatch.get(key,0)+int((v>=.55)!=(saved>=.55) or (v<=.45)!=(saved<=.45))
  batches[str(repeat)]={'max_error':max(errors.values()),'max_by_policy':errors,'direction_call_mismatches':sum(mismatch.values())};print(json.dumps({'repeat':repeat,'max_error':max(errors.values()),'direction_call_mismatches':sum(mismatch.values())}),flush=True)
 result={'status':'diagnostic_only_not_parity_receipt','origins':len(idx),'batches':batches,'limitations':['Compares repeated identical inputs to archived batches. A passing numerical pattern would still require an implementation decision, source-bound tests, full per-key parity and deadline verification.']};p=ROOT/'receipts/EARLY_BATCH_DIAGNOSTIC.json';fd=os.open(p,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
 with os.fdopen(fd,'w') as f:json.dump(result,f,sort_keys=True,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
if __name__=='__main__':main()
