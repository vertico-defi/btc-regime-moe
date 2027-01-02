"""Register exactly one common 45-minute interval, then supervise the three public readers."""
from pathlib import Path
import json,os,sys,subprocess,time
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here))
from collect45 import PRIVATE,guard
def main():
    os.umask(0o077);PRIVATE.mkdir(mode=0o700,exist_ok=True);guard()
    start=((time.time_ns()//10**6+14999)//60000+1)*60000+100
    with (PRIVATE/'window.json').open('x') as out:json.dump(dict(start=start,end=start+2700000,primary='C/E',source_order=['C','D','B'],denominator=15),out)
    ps=[]
    try:
        for k in 'BCD':ps.append(subprocess.Popen([sys.executable,'-IB',str(here/'collect45.py'),k]))
        results=[p.wait() for p in ps]
        if any(results):raise RuntimeError('partial comparison '+str(results))
    finally:
        for p in ps:
            if p.poll() is None:p.terminate()
        for p in ps:p.wait()
if __name__=='__main__':main()
