"""Synthetic, lossless decision compression level comparison; no deployment."""
import hashlib,json,os,sqlite3,sys,time,zlib
from pathlib import Path
from urllib.parse import quote
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;sys.path.insert(0,str(HERE))
from storage_codec import pack_decision_raw,unpack_decision
from reference_roster import REFERENCE_SOURCE
PY=ROOT.parent/'macrohft_benchmark/.venv311/bin/python'
def quantile(values,p):
 values=sorted(values);i=(len(values)-1)*p;lo=int(i);return values[lo]+(values[min(lo+1,len(values)-1)]-values[lo])*(i-lo)
def main():
 if Path(sys.executable).resolve()!=PY.resolve():raise ValueError('wrong interpreter')
 r=json.loads((ROOT/'receipts/PARTIAL_ADDITIVE_LOAD.json').read_text());v=json.loads((ROOT/'receipts/SYNTHETIC_STORAGE_BENCHMARK_V2.json').read_text());base=ROOT/'tmp/synthetic';source=Path(r['fixture']).absolute();compact=Path(v['output']).absolute()
 if r.get('scope')!='synthetic_only' or v.get('scope')!='synthetic_only' or base not in source.parents or base not in compact.parents or source.resolve()!=source or compact.resolve()!=compact:raise ValueError('unsafe synthetic benchmark source')
 db=sqlite3.connect('file:'+quote(str(source/'paper.sqlite3'),safe='/')+'?mode=ro',uri=True);other=sqlite3.connect('file:'+quote(str(compact/'compact.sqlite3'),safe='/')+'?mode=ro',uri=True);ids={name:i for i,name in other.execute('SELECT id,identity FROM models')};names={v:k for k,v in ids.items()};results={level:{'bytes':0,'times':[]} for level in (1,3,6)};full_times=[];count=0
 try:
  for _,blob in db.execute('SELECT t,payload FROM decisions ORDER BY t'):
   raw=zlib.decompress(blob);began=time.perf_counter_ns();packed=pack_decision_raw(raw,ids,REFERENCE_SOURCE);elapsed=(time.perf_counter_ns()-began)/1e6;structure=zlib.decompress(packed)
   if count>=10:full_times.append(elapsed)
   for level in (1,3,6):
    began=time.perf_counter_ns();out=zlib.compress(structure,level);elapsed=(time.perf_counter_ns()-began)/1e6
    if unpack_decision(out,names)!=raw:raise ValueError('compression-level reconstruction mismatch')
    if count>=10:results[level]['bytes']+=len(out);results[level]['times'].append(elapsed)
   count+=1
 finally:other.close();db.close()
 if count!=r['decision_count'] or len(full_times)<1000:raise ValueError('insufficient synthetic decisions')
 summary={str(k):{'bytes':v['bytes'],'p50_ms':quantile(v['times'],.5),'p95_ms':quantile(v['times'],.95),'p99_ms':quantile(v['times'],.99),'max_ms':max(v['times'])} for k,v in results.items()};result={'status':'pass_synthetic_decision_codec_comparison_only','scope':'synthetic_only','decisions':count,'timed_decisions':len(full_times),'levels':summary,'full_current_encode_p99_ms':quantile(full_times,.99),'full_current_encode_max_ms':max(full_times),'codec_sha256':hashlib.sha256((HERE/'storage_codec.py').read_bytes()).hexdigest(),'limitations':['Compression microbenchmark only; excludes model inference, SQLite commit, production scheduling and real market data.','No compression level has been changed in the live or synthetic compact journal by this comparison.']};out=ROOT/'receipts/SYNTHETIC_DECISION_CODEC_COMPARISON.json';fd=os.open(out,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'w') as f:json.dump(result,f,sort_keys=True,indent=2,allow_nan=False);f.write('\n');f.flush();os.fsync(f.fileno())
 print(json.dumps({k:v for k,v in result.items() if k!='limitations'},sort_keys=True),flush=True)
if __name__=='__main__':main()
