"""Run compiled OKX sampler; optionally compare all 30-second rows with Python replay."""
import argparse,hashlib,io,json,subprocess,tempfile
from pathlib import Path
import numpy as np,pandas as pd
ROOT=Path('runs/fallback_confirmation');OUT=ROOT/'okx_books';EXE=ROOT/'bin/okx_replay_fast'
def main():
 p=argparse.ArgumentParser();p.add_argument('--day',required=True);p.add_argument('--verify-reference',action='store_true');a=p.parse_args();path=ROOT/'raw/okx'/(a.day+'.tar.gz');receipt=path.with_name(path.name+'.json')
 if not path.is_file() or not receipt.is_file():raise RuntimeError('OKX archive not yet verified '+a.day)
 with path.open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()==json.loads(receipt.read_text())['sha256']
 OUT.mkdir(parents=True,exist_ok=True);target=OUT/(a.day+'.parquet');meta=OUT/(a.day+'.json')
 if not a.verify_reference and target.exists() and meta.exists():print('reuse OKX',a.day,flush=True);return
 if not EXE.exists() or EXE.stat().st_mtime_ns<Path('src/fallback_okx_fast.cpp').stat().st_mtime_ns:EXE.parent.mkdir(parents=True,exist_ok=True);subprocess.run(['g++','-O3','-std=c++17','src/fallback_okx_fast.cpp','-o',str(EXE)],check=True)
 start=int(pd.Timestamp(a.day,tz='UTC').value//1_000_000);print('phase=okx_fast_reconstruct',a.day,flush=True)
 with tempfile.TemporaryFile(dir=ROOT) as output:
  tar=subprocess.Popen(['tar','-xOzf',str(path)],stdout=subprocess.PIPE,stderr=subprocess.PIPE);p=subprocess.run([str(EXE),str(start)],stdin=tar.stdout,stdout=output,stderr=subprocess.PIPE);tar.stdout.close();tar_err=tar.stderr.read();code=tar.wait()
  if p.returncode or code:raise RuntimeError('archive replay failed: '+p.stderr.decode()[-1500:]+' '+tar_err.decode()[-500:])
  stats=json.loads(p.stderr.decode());output.seek(0);d=pd.read_csv(output);assert len(d)==2880 and d.t.is_unique;d['t']=d.t.astype('int64');d['ovalid']=d.ovalid.astype(bool);stats['day']=a.day;stats['sequence_qualification']='sequence links checked when supplied; missing fields do not prove continuity'
  if a.verify_reference:
   old=pd.read_parquet(target);assert np.array_equal(d.t,old.t) and np.array_equal(d.ovalid,old.ovalid)
   for col in ['omid','ospread','oimb','oage','obook_us']:np.testing.assert_allclose(d[col],old[col],rtol=1e-10,atol=1e-7,equal_nan=True,err_msg=col)
   print('independent OKX replay matches all 2880 Python reference rows',a.day,flush=True);return
  d.to_parquet(target,index=False);meta.write_text(json.dumps(stats,indent=2)+'\n');print(json.dumps(stats),flush=True)
if __name__=='__main__':main()
