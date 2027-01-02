"""One bounded rejoin within the registered interval. Each new incarnation starts cold."""
from pathlib import Path
import json,os,subprocess,sys,time
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from collect45 import PRIVATE,guard
def main():
    os.umask(0o077);end=json.loads((PRIVATE/'window.json').read_bytes())['end']
    ps=[]
    for i in range(3):
        guard()
        if int(next(l.split()[1] for l in Path('/proc/meminfo').read_text().splitlines() if l.startswith('MemAvailable:')))<4800*1024:raise RuntimeError('insufficient rejoin headroom')
        if i<2:time.sleep(3)
    if time.time()*1000>=end-30000:raise RuntimeError('end too close')
    for n in ('gate-five-feed45-comparison','gate-five-feed45-depth-continuation'):
        if subprocess.check_output(['systemctl','--user','show',n,'-p','MainPID','--value'],text=True).strip()!='0':raise RuntimeError('original reader alive')
    for k in ('B','C','D2'):
        if not (PRIVATE/(k+'.end')).exists():raise RuntimeError('unclosed input')
    if any((PRIVATE/(k+'3.db')).exists() for k in 'BCD'):raise RuntimeError('repeat rejoin forbidden')
    try:
        for k in 'BCD':ps.append(subprocess.Popen([sys.executable,'-IB',str(HERE/'collect45.py'),k+'3']))
        results=[p.wait() for p in ps]
        if any(results):raise RuntimeError('rejoin ended early '+str(results))
    finally:
        for p in ps:
            if p.poll() is None:p.terminate()
        for p in ps:p.wait()
if __name__=='__main__':main()
