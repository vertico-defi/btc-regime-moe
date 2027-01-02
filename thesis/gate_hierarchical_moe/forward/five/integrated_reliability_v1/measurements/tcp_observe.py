"""Private, bounded sample of counters on the authenticated recorder's existing TCP socket."""
import ipaddress,json,os,re,sqlite3,subprocess,time
from pathlib import Path
from contextlib import closing
BASE=Path(__file__).resolve().parent
def pid():
    return int(subprocess.check_output(['systemctl','--user','show','gate-five-capture.service','-p','MainPID','--value'],text=True))
def endpoint(proc):
    inodes=set()
    for fd in (proc/'fd').iterdir():
        try:link=os.readlink(fd)
        except FileNotFoundError:continue
        if link.startswith('socket:['):inodes.add(link[8:-1])
    matches=[]
    for family in ('tcp','tcp6'):
        for line in (proc/'net'/family).read_text().splitlines()[1:]:
            row=line.split()
            if row[9] in inodes and row[3]=='01' and row[2].endswith(':01BB'):
                matches.append((int(row[1].split(':')[1],16),row[9]))
    assert len(matches)==1
    return matches[0]
def run():
    owner=pid();proc=Path('/proc',str(owner));port,inode=endpoint(proc)
    assert (proc/'cwd').resolve()==BASE.parent/'operations_20270101_v3'
    args=['ss','-tinHe','sport','=',str(port),'and','dport','=','443']
    db=BASE.parent/'operations_20270101/state/capture.sqlite3'
    counts=dict(stale_no_delivered_tcp_bytes=0,stale_with_delivered_tcp_bytes=0,fresh=0,transition=0)
    with closing(sqlite3.connect(db.as_uri()+'?mode=ro',uri=True)) as cx:
        prev=None;start=time.monotonic();n=0
        while time.monotonic()-start<60:
            raw=subprocess.check_output(args,text=True,timeout=2)
            assert 'ino:'+inode in raw
            num=int(re.search(r'bytes_received:(\d+)',raw)[1])
            t,b=cx.execute('select t,quote from frame order by t desc limit 1').fetchone()
            fresh=b is not None
            if prev:
                last,old_t,old_fresh=prev
                assert num>=last and t>=old_t
                k='transition' if fresh!=old_fresh else 'fresh' if fresh else 'stale_with_delivered_tcp_bytes' if num>last else 'stale_no_delivered_tcp_bytes'
                counts[k]+=1
            prev=(num,t,fresh);n+=1
            time.sleep(.20)
    assert pid()==owner and endpoint(proc)==(port,inode)
    return dict(observed_until=time.time(),samples=n,intervals=counts)
if __name__=='__main__':
    os.umask(0o077);v=run()
    with (BASE/('tcp-'+str(time.time_ns())+'.json')).open('x') as out:json.dump(v,out)
    print(v)
