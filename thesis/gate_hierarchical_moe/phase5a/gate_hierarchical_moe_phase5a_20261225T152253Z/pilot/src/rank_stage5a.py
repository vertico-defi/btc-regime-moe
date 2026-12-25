"""Seal fold-specific pre-E expert rankings, using only B-validation labels."""
import json
import hmmfit5a,ranking5a

def run(core,fold):
 core._guard()
 if fold not in (1,2,3):raise ValueError('invalid fold')
 design=core.design();qsha,clock,q=core.posterior(fold);rows=[]
 for e in (42,43,44):
  core._guard();key=core.prior_key(fold,e,e,'X1','A');tr,upstream,bundle=core.parent.training(key);part=tr['B_validation'];r=ranking5a.rank(fold,part.t,part.P,part.y,clock,q);core.parent.verify_bundle(key,bundle)
  rows.append({'fold':fold,'upstream_seed':e,'bundle_sha256':upstream,**r})
 value={'status':'pass_pre_E_rankings','fold':fold,'design_sha256':design,'posterior_sha256':qsha,'ranking_scope':'B-validation observed hits only','banks':rows}
 folder=core.root/'hmm'/f'fold{fold}';path=folder/'B_VALIDATION_RANKINGS.json';hmmfit5a._write_once(path,(json.dumps(value,sort_keys=True,allow_nan=False)+'\n').encode());return {'path':str(path.relative_to(core.root)),'sha256':hmmfit5a.sha(path)}

def require(core,fold):
 path=core.root/'hmm'/f'fold{fold}'/'B_VALIDATION_RANKINGS.json'
 if path.is_symlink() or not path.is_file():raise ValueError('pre-E ranking seal required')
 value=json.loads(path.read_text());posterior_sha,_,_=core.posterior(fold)
 if value.get('status')!='pass_pre_E_rankings' or value.get('fold')!=fold or value.get('design_sha256')!=core.design() or value.get('posterior_sha256')!=posterior_sha or [x.get('upstream_seed') for x in value.get('banks',[])]!=[42,43,44]:raise ValueError('pre-E ranking seal mismatch')
 return hmmfit5a.sha(path)
