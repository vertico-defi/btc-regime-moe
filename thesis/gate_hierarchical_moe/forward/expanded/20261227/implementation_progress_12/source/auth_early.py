"""Authenticate selected early models after proving source data are pre-2026 bounded."""
import hashlib,json,os,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];EX=ROOT.parent;A=EX/'gate_hierarchical_moe';B=EX/'gate_hierarchical_moe_phase1b_20261219';F=EX/'gate_hierarchical_moe_phase1f_20261220T173246Z';C=EX/'gate_hierarchical_moe_phase1c_20261219T170338Z'
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def readj(p):return json.loads(p.read_text())
def open_verified(path,digest):
 if sha(path)!=digest:raise ValueError('archive hash mismatch '+path.name)
 z=zipfile.ZipFile(path);infos=z.infolist();names=[i.filename for i in infos]
 if len(names)!=len(set(names)) or 'MANIFEST.json' not in names or any(i.filename.startswith('/') or '..' in Path(i.filename).parts for i in infos):raise ValueError('unsafe archive inventory')
 m=json.loads(z.read('MANIFEST.json'));return z,{v['path']:v for v in m}
def main():
 # The previously authenticated Phase 1F bounded-prefix receipt establishes
 # that the entire original input CSVs have exactly the pre-2026 prefix size.
 fpath=F/'phase1f_calibration_review_small.zip';z,m=open_verified(fpath,'e0d751c822956757339ef8852282f0ca7daa625fc0edd1b544c938ddb2ff56ff');raw=z.read('review/provenance.json');entry=m['review/provenance.json']
 if hashlib.sha256(raw).hexdigest()!=entry['sha256']:raise ValueError('bounded provenance identity')
 prov=json.loads(raw);inputs=prov['checks'][0]['csv_inputs'];manifest=readj(B/'RUN_MANIFEST.json');c=readj(C/'CONFIG_FROZEN.json')
 if sha(B/'RUN_MANIFEST.json')!=c['phase1b_manifest_sha256']:raise ValueError('Phase 1B source manifest identity')
 for name in ('features.csv','phase0_corrected.csv'):
  p=A/'data'/name;r=inputs[name];expected=[v for k,v in manifest['files'].items() if k.endswith('/data/'+name)]
  if len(expected)!=1 or p.stat().st_size!=r['bytes'] or r['exclusive_stop_ms']!=1767225600000 or expected[0]!=r['sha256'] or sha(p)!=r['sha256']:raise ValueError('source is not authenticated bounded data '+name)
 z.close();archives=[('phase1',A/'gate_hierarchical_moe_phase1_review.zip','80798dfcb0abbb631dfd750dfbe7f72ae50bf65b95368dc2351c5a99a4b9887a'),('phase1b',B/'phase1b_review.zip','9b68f8881d8e7319124c1fcebaf7985b9b3ab2273fca43b16c84a5002d975922')];entries=[]
 for phase,path,digest in archives:
  print(json.dumps({'stage':'early_archive_hash','phase':phase,'bytes':path.stat().st_size}),flush=True);z,m=open_verified(path,digest)
  for seed in (42,43,44):
   if phase=='phase1':
    prefix=f'runs/phase1/fold3_seed{seed}/';names=['transforms.json']+[x+'_best.pt' for x in ('breakout','trend','reversion','free','gate_constant','gate_affine','gate_nonlinear')]
    files=[prefix+n for n in names];root=A
   else:
    files=[f'runs/fold3_seed{seed}/budget{budget}/{gate}_{kind}_{suffix}' for budget in (50,300) for gate in ('affine','nonlinear') for kind in ('real','neutral') for suffix in ('best.pt','calibration.json')];root=B
   for name in files:
    entry=m[name];raw=z.read(name);local=root/name;digest_file=hashlib.sha256(raw).hexdigest()
    if digest_file!=entry['sha256'] or sha(local)!=digest_file:raise ValueError('selected model identity '+name)
    entries.append({'phase':phase,'relative_path':name,'sha256':digest_file,'bytes':len(raw)})
  z.close()
 result={'status':'pass_pre2026_source_and_selected_early_model_bindings','selected_files':entries,'phase1_archive_sha256':archives[0][2],'phase1b_archive_sha256':archives[1][2],'phase1_expected_source':'published Phase 1 archive integrity receipt','phase1b_expected_source':'preserved Phase 1B production log ARCHIVE_VERIFIED','input_csv_scope':'entire physical files equal independently verified exclusive 2026 bounded prefixes','limitations':['Model architecture, historical prediction parity and live trading enrollment are not certified by this receipt.']};p=ROOT/'receipts/EARLY_MODEL_BINDINGS.json';fd=os.open(p,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
 with os.fdopen(fd,'w') as f:json.dump(result,f,sort_keys=True,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
 print(json.dumps({'status':result['status'],'selected_files':len(entries)}),flush=True)
if __name__=='__main__':main()
