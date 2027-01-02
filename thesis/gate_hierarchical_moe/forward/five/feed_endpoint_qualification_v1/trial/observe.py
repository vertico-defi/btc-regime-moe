"""Occasional read-only REST corroboration and passive per-process resource samples."""
import concurrent.futures,json,os,subprocess,sys,time,urllib.request
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here))
from collect45 import PRIVATE,guard
def pid(unit):
    v=subprocess.check_output(['systemctl','--user','show',unit,'-p','MainPID','--value'],text=True,timeout=2).strip()
    return int(v or 0)
def measure(p):
    d=Path('/proc',str(p))
    fields=(d/'stat').read_text().rsplit(')',1)[1].split()
    rss=int((d/'statm').read_text().split()[1])*os.sysconf('SC_PAGE_SIZE')
    io=dict(x.split(': ') for x in (d/'io').read_text().splitlines())
    return dict(pid=p,start=int(fields[19]),cpu=(int(fields[11])+int(fields[12]))/os.sysconf('SC_CLK_TCK'),rss=rss,write_bytes=int(io['write_bytes']))
def main():
    end=json.loads((PRIVATE/'window.json').read_text())['end']
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
    next_rest=0
    with (PRIVATE/'observe.jsonl').open('x') as out:
        while time.time()*1000<end:
            guard();now=time.time_ns()//1000000;row={'at':now}
            if now>=next_rest:
                next_rest=now+57100
                try:
                    with opener.open('https://api.gateio.ws/api/v4/spot/order_book?currency_pair=BTC_USDT&limit=5&with_id=true',timeout=4) as response:
                        row.update(rest=json.loads(response.read(65536)),rest_received=time.time_ns()//1000000)
                except (OSError,ValueError) as e:row['rest_error']=str(e)
            parent=pid('gate-five-feed45-comparison.service')
            owners={'A':pid('gate-five-capture.service')}
            if parent:
                for i in Path('/proc',str(parent),'task',str(parent),'children').read_text().split():
                    try:
                        cmd=Path('/proc',i,'cmdline').read_bytes().split(b'\0')
                        if cmd[-3].endswith(b'/collect45.py'):owners[cmd[-2].decode()]=int(i)
                    except (FileNotFoundError,IndexError):pass
            extra=pid('gate-five-feed45-depth-continuation.service')
            if extra:owners['D2']=extra
            row['resources']={}
            for key,ident in owners.items():
                if ident:
                    try:row['resources'][key]=measure(ident)
                    except FileNotFoundError:pass
            # Kernel TCP byte counters include TLS overhead. Never inspect encrypted payloads.
            import re
            tcp=subprocess.check_output(['ss','-tinHp','state','established','dport','=','443'],text=True,timeout=2)
            for record in re.split(r'\n(?=\S)',tcp):
                for key,info in row['resources'].items():
                    if 'pid='+str(info['pid'])+',' in record:
                        m=re.search(r'bytes_received:(\d+)',record)
                        if m:info['tcp_received']=int(m[1]);info['socket']=record.splitlines()[0].split()[2]
            out.write(json.dumps(row,separators=(',',':'))+'\n');out.flush()
            time.sleep(min(5,max(0,end/1000-time.time())))
if __name__=='__main__':os.umask(0o077);main()
