"""Read-only production heartbeat and resource supervision for disposable work."""
from pathlib import Path
import json
import os
import shutil
import threading
import time


def values(path, names):
    return [int(next(line.split()[1] for line in path.read_text().splitlines() if line.split()[0].rstrip(":")==n)) for n in names]


def pressure(name):
    lines=Path('/proc/pressure',name).read_text().splitlines()
    return [float(line.split()[1].split('=')[1]) for line in lines]


class Health:
    def __init__(self, project, minimum):
        production=project/'experiments/gate_moe_forward_five/production'
        generation=json.loads((production/'generation.json').read_text())['folder']
        self.panel=max((production/generation/'panels').glob('*/panel.json'),key=lambda p:p.stat().st_mtime_ns)
        self.pid=json.loads(self.panel.read_text())['writer_pid']
        self.root=project
        self.minimum=minimum
        self.last_swap=self.offset=None
        self.budget_root=None

    def read(self):
        now=time.time()
        p=json.loads(self.panel.read_text())
        mem=values(Path('/proc/meminfo'),['MemAvailable'])[0]
        swap=values(Path('/proc/vmstat'),['pswpin','pswpout'])
        ram,io=pressure('memory'),pressure('io')
        free=shutil.disk_usage(self.root).free
        off=now-time.monotonic()
        checks={'heartbeat':p['running'] and p['writer_pid']==self.pid and 0<=now-p['last_slot_ms']/1000<=3,
                'production_risk':not p.get('faulted',True) and not p['risk']['alerts'] and not p['risk']['draining'] and
                    0<=time.monotonic()-p['risk']['updated_monotonic']<=4 and p['cohorts']['five']['accounts']==5,
                'memory':mem>=2*1024**2 and ram[0]<5 and ram[1]<1,
                'io':io[0]<20 and io[1]<5,'disk':free>=self.minimum,
                'swap':self.last_swap is None or self.last_swap==swap,
                'clock':self.offset is None or abs(off-self.offset)<=.1}
        owned=0
        if self.budget_root:
            root,budget=self.budget_root
            for folder,dirs,files in os.walk(root):
                for name in files:
                    try:owned+=os.stat(os.path.join(folder,name)).st_blocks*512
                    except FileNotFoundError:pass
            checks['trial_budget']=owned<=budget
        self.last_swap,self.offset=swap,off
        return dict(utc_ms=int(now*1000),alerts=[k for k,v in checks.items() if not v],warnings=[],
                    owned_bytes=owned,production_decisions=p.get('decisions'),writer_pid=self.pid,mem_kib=mem,swap=swap,free=free,memory_psi=ram,io_psi=io,
                    production_slot=p['last_slot_ms'],production_missed=p.get('missed'))


class Watch:
    def __init__(self,health,path):
        self.health,self.path=health,path
        self.stop=threading.Event()
        self.error=None
        self.last=0.
        self.thread=threading.Thread(target=self.loop,daemon=True)
        self.ready=threading.Event()
        self.thread.start()
        if not self.ready.wait(4):raise RuntimeError('missing first resource sample')
        self.check()

    def loop(self):
        try:
            with self.path.open('x',buffering=1) as log:
                while not self.stop.is_set():
                    row=self.health.read()
                    print(json.dumps(row),file=log)
                    if row['alerts']:raise RuntimeError(','.join(row['alerts']))
                    self.last=time.monotonic()
                    self.ready.set()
                    self.stop.wait(2)
        except Exception as exc:self.error=str(exc)
        finally:self.ready.set()

    def check(self):
        if self.error or (self.last and time.monotonic()-self.last>4):
            raise RuntimeError('disposable guard stop: '+str(self.error or 'monitor stale'))

    def close(self):
        self.stop.set()
        self.thread.join(3)
