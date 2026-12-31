"""Named datagram receiver checks. Both endpoints are private fixture paths."""
import json,os,socket,subprocess,sys,tempfile,time
from pathlib import Path
from unittest.mock import patch
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import receiver as rx, telemetry as tx
BOOT=Path('/proc/sys/kernel/random/boot_id').read_text().strip().replace('-','')
class Done(Exception):pass

def serve(folder,count):
    assert folder.parent==Path('/tmp') and folder.name.startswith('guard-rx-')
    rx.DEST=tx.DEST=str(folder/'sock')
    original=rx.receive_one
    def receive(*args):
        nonlocal count
        args[0].settimeout(4)
        original(*args)
        count-=1
        if not count:raise Done()
    with patch.object(rx,'receive_one',receive):
        try:rx.main(folder)
        except Done:pass

def send_run(folder,packets):
    rx.DEST=tx.DEST=str(folder/'sock')
    proc=subprocess.Popen([sys.executable,'-IB',__file__,'serve',str(folder),str(len(packets))])
    try:
        until=time.monotonic()+3
        while not Path(tx.DEST).is_socket():
            if proc.poll() is not None or time.monotonic()>until:raise RuntimeError('private receiver unavailable')
            time.sleep(.005)
        for packet in packets:
            if isinstance(packet,bytes):
                with socket.socket(socket.AF_UNIX,socket.SOCK_DGRAM) as sender:
                    sender.settimeout(1);sender.sendto(packet,tx.DEST)
            else:assert tx.deliver(packet)
        assert proc.wait(timeout=5)==0
    finally:
        if proc.poll() is None:proc.terminate();proc.wait(timeout=2)

def audit(folder):
    run=subprocess.run([sys.executable,'-IB',str(HERE/'receiver.py'),'--audit',str(folder)],capture_output=True,timeout=4)
    return run.returncode,json.loads(run.stdout) if run.stdout else None

def main():
    a=dict(schema=tx.VERSION,boot=BOOT,invocation='b'*32,pid=os.getpid(),start_ticks=1,
           actor='worker',session='disposable',sequence=2,predicate=['writer_lease_lost'],mono_ns=time.monotonic_ns(),utc_ms=50)
    b={**a,'predicate':['writer_lease_check_raised']}
    for reverse in (False,True):
        with tempfile.TemporaryDirectory(dir='/tmp',prefix='guard-rx-') as name:
            folder=Path(name);first,second=(b,a) if reverse else (a,b)
            send_run(folder,[first,dict(reversed(list(first.items()))),second,{**first,'session':'different'}])
            # Reopen the same log in a fresh receiver process, with a freshly bound socket.
            send_run(folder,[first,{**first,'actor':'parent','pid':os.getpid()+10},{**first,'invocation':'c'*32},
                             {**first,'pid':os.getpid()+11},{**first,'mono_ns':a['mono_ns']-701000000000},
                             b'x'*(tx.CAP+1),b'{'])
            with rx.open_sink(folder,readonly=True) as f:index=rx.Evidence(f)
            assert index.key(a) not in index.uncontested()
            assert len(index.uncontested())==2 and len(index.conflict_keys())==1
            status,summary=audit(folder); assert status==2 and summary['retained_variants']==5
            f=folder/'guard-diagnostics.jsonl'
            with f.open('ab') as out:out.write(b'{"schema":')
            unchanged=f.read_bytes();assert audit(folder)[0]!=0 and f.read_bytes()==unchanged
    with tempfile.TemporaryDirectory(dir='/tmp',prefix='guard-rx-') as name:
        folder=Path(name)
        rx.DEST=tx.DEST=str(folder/'sock')
        # A closed, complete log with less than one worst-case packet of space.
        raw=rx._canonical(a)+b'\n'
        with rx.open_sink(folder,readonly=False) as out:out.write(raw*(rx.LIMIT//len(raw)))
        rc,summary=audit(folder);assert rc==2 and summary['capacity_reached'] and not summary['conflicted_keys']
    print(json.dumps(dict(arrival_orders=2,process_reopen=True,retained_variants_per_order=5,
               disputed_keys=1,uncontested_keys=2,conflict_audit=2,capacity_audit=2,partial_tail_rejected=True)))
if __name__=='__main__':
    os.umask(0o077)
    if sys.argv[1]=='serve':serve(Path(sys.argv[2]),int(sys.argv[3]))
    else:main()
