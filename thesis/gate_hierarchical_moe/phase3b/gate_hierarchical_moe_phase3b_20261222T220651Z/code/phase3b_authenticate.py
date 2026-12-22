"""Read-only authentication of Phase 3A starts and archived references."""
import hashlib,json,os,zipfile
from pathlib import Path,PurePosixPath
import numpy as np
P=Path(__file__).resolve().parent.parent;ROOT=P.parents[1];A=ROOT/'experiments/gate_hierarchical_moe_phase3a_20261221T222741Z'
EXPECTED={'phase3a_four_expert_review_small.zip':'054f84ff02bda6ecf940f793ae46f9e08f74fa67822bfda4687b6242672cba2c','PROTOCOL.md':'21ac1fd7d4839c5e91d5ae426b26b920417f7e4ac5b3b0ccde4a4853192c6b63','DESIGN_FROZEN.json':'00149c3db5fbbddd4aca0fa54b24ff975a4e561eb5dc74ebb5d0b92c969698a9','CONFIG_FROZEN.json':'c4f786cd70544b7c80d42709da993eed15470c1c5cf6e3f4757e01c98e4db3f8','review/EVALUATION_COMMIT.json':'0243fc36692509b84c780af7fadffba80a4b0c366bd5df7632aca4076a2da05a'}
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(4*1024*1024),b''):h.update(b)
 return h.hexdigest()
def main():
 for name,h in EXPECTED.items():
  if sha(A/name)!=h:raise ValueError('Phase 3A identity mismatch: '+name)
 zpath=A/'phase3a_four_expert_review_small.zip'
 if zpath.stat().st_size!=1762503:raise ValueError('archive size mismatch')
 with zipfile.ZipFile(zpath) as z:
  info=z.infolist();names=[x.filename for x in info]
  if len(names)!=len(set(names)) or len(names)!=339 or z.testzip() is not None:raise ValueError('archive uniqueness or CRC')
  for item in info:
   path=PurePosixPath(item.filename)
   if path.is_absolute() or '..' in path.parts or '\\' in item.filename or (item.external_attr>>16)&0o170000==0o120000:raise ValueError('unsafe archive member')
  manifest=json.loads(z.read('MANIFEST.json'))
  if len(manifest)!=338 or set(names)-{'MANIFEST.json'}!={x['path'] for x in manifest}:raise ValueError('archive membership')
  for x in manifest:
   data=z.read(x['path'])
   if len(data)!=x['bytes'] or hashlib.sha256(data).hexdigest()!=x['sha256']:raise ValueError('archive member: '+x['path'])
 design=json.loads((A/'DESIGN_FROZEN.json').read_text());config=json.loads((A/'CONFIG_FROZEN.json').read_text());evaluation=json.loads((A/'review/EVALUATION_COMMIT.json').read_text());inventory=json.loads((A/'review/fit_inventory.json').read_text())
 if config['design_sha256']!=EXPECTED['DESIGN_FROZEN.json'] or evaluation.get('status')!='pass' or evaluation['config_sha256']!=EXPECTED['CONFIG_FROZEN.json'] or inventory['status']!='pass':raise ValueError('cross-receipt mismatch')
 for name,h in design['source_inventory_sha256'].items():
  if sha(A/'code'/name)!=h:raise ValueError('frozen source mismatch: '+name)
 selected=[]
 for fold in (1,2,3):
  scaler=f'models/fold{fold}_scaler.json'
  if sha(A/scaler)!=config['artifact_sha256'][scaler]:raise ValueError('scaler mismatch: '+scaler)
  for seed in (42,43,44):
   for name in ('E1','E2','E3','E4','S'):
    base=f'models/fold{fold}_seed{seed}/{name}';sel=base+'/selected.npz';commit=base+'/COMMIT.json'
    for key in (sel,commit):
     if sha(A/key)!=config['artifact_sha256'][key]:raise ValueError('selected artifact mismatch: '+key)
    width=40 if name=='S' else 8
    with np.load(A/sel,allow_pickle=False) as z:
     shape={'0.weight':(width,9),'0.bias':(width,),'2.weight':(1,width),'2.bias':(1,)}
     if set(z.files)!=set(shape):raise ValueError('tensor names: '+sel)
     for k,v in shape.items():
      if z[k].shape!=v or z[k].dtype!=np.float64 or not np.isfinite(z[k]).all():raise ValueError('tensor shape/dtype/finite: '+sel+'/'+k)
    if json.loads((A/commit).read_text())['selected_sha256']!=config['artifact_sha256'][sel]:raise ValueError('selected commit mismatch: '+sel)
    selected.append({'fold':fold,'seed':seed,'model':name,'sha256':config['artifact_sha256'][sel]})
 required=('annual_metrics.csv','linked_metrics.csv','daily_returns.csv.gz','U_reproduction.csv','paired.csv')
 for name in required:
  if sha(A/'review'/name)!=evaluation['sha256'][name]:raise ValueError('reference result mismatch: '+name)
 pre=json.loads((P/'review/preflight.json').read_text())
 if pre.get('status')!='pass' or len(pre['grid_months'])!=49 or not pre['no_reserved_quote_or_label_access']:raise ValueError('bounded inherited preflight incomplete')
 out={'status':'pass','phase3a_identities':EXPECTED,'archive_members':338,'archive_crc':'pass','frozen_source_files':len(design['source_inventory_sha256']),'selected_models':selected,'selected_scalers':3,'historical_reference_outputs':list(required),'bounded_grid_months':49,'no_reserved_quote_or_label_access':True,'intentional_archive_omissions':'Full configuration-linked arrays and private per-decision/first-divergence data are not required as archive members.'};dest=P/'review/phase3a_authentication.json';tmp=dest.with_suffix('.tmp');tmp.write_text(json.dumps(out,indent=2)+'\n');os.replace(tmp,dest);print('PHASE3A_AUTHENTICATION_PASS',len(selected))
if __name__=='__main__':main()
