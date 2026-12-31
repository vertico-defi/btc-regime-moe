"""Non-market parent-loss tests using only the two disposable children created here."""
import ctypes,fcntl,json,os,signal,subprocess,sys,tempfile,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import HERE,bind_parent,require,write_new
from guard import protected
def root_test():
    require(ctypes.CDLL(None).prctl(36,1,0,0,0)==0,'disposable test subreaper')
    with tempfile.TemporaryDirectory(dir=HERE/'private') as temp:
        temp=Path(temp)
        for mode in ('kernel','group'):
            path=temp/mode
            cmd=[sys.executable,'-IB',str(Path(__file__).resolve()),mode,str(path)]
            if mode=='kernel':
                require(subprocess.run(cmd).returncode==13,'missing injected parent exit')
            else:
                try:protected(cmd,'owned-loss-'+mode)
                except ValueError as exc:require('failed with 13' in str(exc),'wrong controlled exit')
                else:raise ValueError('lost leader accepted')
            child=int(path.read_text())
            for _ in range(50):
                pid,status=os.waitpid(child,os.WNOHANG)
                if pid:break
                time.sleep(.04)
            require(pid==child and os.WIFSIGNALED(status) and os.WTERMSIG(status)==signal.SIGTERM,'orphan remained or unexpected signal')
    result=dict(kernel_parent_death=True,failed_group_leader_cleanup=True,live_service_actions=0)
    write_new(HERE/'private'/f'custody-receipt-{time.time_ns()}.json',result);print(json.dumps(result))
def child_test(mode,path):
    owner=os.getpid();r,w=os.pipe();pid=os.fork()
    if pid==0:
        if mode=='kernel':bind_parent(owner)
        os.close(r);os.write(w,b'R');os.close(w)
        while True:signal.pause()
    os.close(w);require(os.read(r,1)==b'R','child not armed');os.close(r)
    path.write_text(str(pid));os._exit(13)
if __name__=='__main__':
    if len(sys.argv)==1:root_test()
    else:child_test(sys.argv[1],Path(sys.argv[2]))
