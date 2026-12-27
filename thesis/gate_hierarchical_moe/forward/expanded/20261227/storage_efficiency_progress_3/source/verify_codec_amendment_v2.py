"""Verify strengthened exact-alias codec preserves existing synthetic stores."""
import hashlib,itertools,json,os,sqlite3,sys,zlib
from pathlib import Path
from urllib.parse import quote
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;sys.path.insert(0,str(HERE));from storage_codec import pack_decision,unpack_decision;from reference_roster import REFERENCE_SOURCE
PY=ROOT.parent/'macrohft_benchmark/.venv311/bin/python'
def connect(path):
 path=Path(path).absolute();base=ROOT/'tmp/synthetic'
 if base not in path.parents or path.resolve()!=path or path.is_symlink() or not path.is_file():raise ValueError('unsafe synthetic store')
 return sqlite3.connect('file:'+quote(str(path),safe='/')+'?mode=ro',uri=True)
def verify(src,dst):
 a=connect(src);b=connect(dst)
 try:
  models={name:i for i,name in b.execute('SELECT id,identity FROM models')};names={v:k for k,v in models.items()};count=0
  for x,y in itertools.zip_longest(a.execute('SELECT t,payload FROM decisions ORDER BY t'),b.execute('SELECT t,payload FROM decisions ORDER BY t')):
   if x is None or y is None or x[0]!=y[0]:raise ValueError('decision clock mismatch')
   new=pack_decision(x[1],models,REFERENCE_SOURCE)
   if new!=y[1] or unpack_decision(new,names)!=zlib.decompress(x[1]):raise ValueError('strengthened alias encoding differs')
   count+=1
  return count
 finally:b.close();a.close()
def main():
 if Path(sys.executable).resolve()!=PY.resolve():raise ValueError('wrong interpreter')
 read=lambda n:json.loads((ROOT/'receipts'/n).read_text());full=read('SYNTHETIC_STORAGE_BENCHMARK_V2.json');subset=read('SYNTHETIC_33_STORAGE_PROJECTION.json');original=read('PARTIAL_ADDITIVE_LOAD.json');audit=read('INDEPENDENT_SYNTHETIC_STORAGE_AUDIT.json')
 if full.get('status')!='pass_synthetic_lossless_storage_benchmark_v2_only' or subset.get('status')!='pass_synthetic_33_policy_storage_projection_only' or audit.get('status')!='pass_independent_synthetic_storage_audit_only':raise ValueError('missing benchmark evidence')
 prior_path=ROOT/'receipts/SYNTHETIC_CODEC_AMENDMENT.json';prior=json.loads(prior_path.read_text())
 if prior.get('status')!='pass_synthetic_exact_alias_codec_amendment_only' or prior.get('full_decisions')!=full['decisions'] or prior.get('subset_decisions')!=subset['decisions']:raise ValueError('missing prior codec amendment')
 a=verify(Path(original['fixture'])/'paper.sqlite3',Path(full['output'])/'compact.sqlite3');b=verify(Path(subset['output'])/'baseline.sqlite3',Path(subset['output'])/'compact.sqlite3')
 if a!=full['decisions'] or b!=subset['decisions']:raise ValueError('decision count mismatch')
 result={'status':'pass_synthetic_exact_alias_codec_amendment_v2_only','full_decisions':a,'subset_decisions':b,'prior_amendment_sha256':hashlib.sha256(prior_path.read_bytes()).hexdigest(),'previous_codec_sha256':prior['amended_codec_sha256'],'amended_codec_sha256':hashlib.sha256((HERE/'storage_codec.py').read_bytes()).hexdigest(),'limitations':['Synthetic data only; compact storage remains disconnected from live production and is not an enrollment receipt.']};out=ROOT/'receipts/SYNTHETIC_CODEC_AMENDMENT_V2.json';fd=os.open(out,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'w') as f:json.dump(result,f,sort_keys=True,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
 print(json.dumps({k:v for k,v in result.items() if k!='limitations'},sort_keys=True))
if __name__=='__main__':main()
