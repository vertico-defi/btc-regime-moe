"""Run the original six bounded fold-3 development reference checks."""
import hashlib,json,os,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;EX=ROOT.parent;sys.path.insert(0,str(HERE));from frozen import Frozen

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 manifest=json.loads((EX/'gate_moe_forward/paper_state/manifest.json').read_text());source=manifest['signature']['code']
 for name in ('frozen','experts','account'):
  if sha(HERE/(name+'.py'))!=source[name]:raise ValueError('legacy source identity mismatch '+name)
 model=Frozen(EX.parent);checks=model.check()
 if len(checks)!=6 or any(x['rows']<96 or x['max_abs_b']>1e-6 or x['max_abs_p']>1e-12 for x in checks):raise ValueError('incomplete reference parity')
 out={'status':'pass_six_bounded_reference_checks','checks':checks,'legacy_manifest_sha256':sha(EX/'gate_moe_forward/paper_state/manifest.json'),'candidate_source_sha256':{k:sha(HERE/(k+'.py')) for k in ('frozen','experts','account')},'limitations':['Historical reference checks only; prospective live features, decision deadlines and full paper-account integration remain unverified.']};p=ROOT/'receipts/PARTIAL_REFERENCE_PARITY.json';fd=os.open(p,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
 with os.fdopen(fd,'w') as f:json.dump(out,f,sort_keys=True,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
 print(json.dumps({'status':out['status'],'checks':len(checks),'rows':[x['rows'] for x in checks],'max_abs_b':max(x['max_abs_b'] for x in checks),'max_abs_p':max(x['max_abs_p'] for x in checks)}),flush=True)
if __name__=='__main__':main()
