"""Run one bounded synthetic asynchronous-writer stall experiment."""
import json,os,sys,uuid
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;sys.path.insert(0,str(HERE));from async_writer_fixture import run
PY=ROOT.parent/'macrohft_benchmark/.venv311/bin/python'
def main():
 if Path(sys.executable).resolve()!=PY.resolve() or len(sys.argv)>2 or (len(sys.argv)==2 and sys.argv[1]!='--crash'):raise ValueError('invalid synthetic writer invocation')
 crash=len(sys.argv)==2;folder=ROOT/'tmp/synthetic'/('async_writer_'+uuid.uuid4().hex);result=run(folder,kill_after=10 if crash else None);result['output']=str(folder);out=ROOT/'receipts'/('SYNTHETIC_ASYNC_WRITER_CRASH.json' if crash else 'SYNTHETIC_ASYNC_WRITER.json');fd=os.open(out,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'w') as f:json.dump(result,f,sort_keys=True,indent=2,allow_nan=False);f.write('\n');f.flush();os.fsync(f.fileno())
 print(json.dumps({k:v for k,v in result.items() if k!='limitations'},sort_keys=True),flush=True)
if __name__=='__main__':main()
