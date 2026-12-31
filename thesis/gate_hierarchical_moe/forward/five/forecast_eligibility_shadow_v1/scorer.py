"""One-way forecast process with read-only endpoint IPC and an append-only evidence FD."""
import ctypes as C,errno,json,os,socket,sys,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import paths,require,encoded,bind_parent
from compact import Archive,LIMITS
from endpoint import Endpoint
def restrict(input_fd,archive_fd,ready_fd):
    lib=C.CDLL('libseccomp.so.2',use_errno=True)
    lib.seccomp_init.argtypes=[C.c_uint32];lib.seccomp_init.restype=C.c_void_p
    lib.seccomp_syscall_resolve_name.argtypes=[C.c_char_p]
    class Arg(C.Structure):
        _fields_=[('arg',C.c_uint),('op',C.c_uint),('a',C.c_uint64),('b',C.c_uint64)]
    lib.seccomp_rule_add_array.argtypes=[C.c_void_p,C.c_uint32,C.c_int,C.c_uint,C.POINTER(Arg)]
    lib.seccomp_load.argtypes=[C.c_void_p];lib.seccomp_release.argtypes=[C.c_void_p]
    ctx=lib.seccomp_init(0x00050000|errno.EPERM);require(ctx,'seccomp init')
    def allow(name,fd=None):
        nr=lib.seccomp_syscall_resolve_name(name.encode());require(nr>=0,'unknown syscall '+name)
        arg=None if fd is None else Arg(0,4,fd,0)
        require(lib.seccomp_rule_add_array(ctx,0x7fff0000,nr,int(arg is not None),C.byref(arg) if arg is not None else None)==0,'filter '+name)
    for n in ('exit','exit_group','brk','munmap','mremap','mprotect','madvise','futex','clock_gettime','gettimeofday','rt_sigreturn','rt_sigprocmask','getpid','gettid','close','sched_yield','getrandom'):
        allow(n)
    # Anonymous heap mappings only. No path opens, sockets, process creation,
    # descriptor acquisition, ptrace, file namespace changes or seeks.
    nr=lib.seccomp_syscall_resolve_name(b'mmap')
    anon=Arg(3,7,0x20,0x20)
    require(lib.seccomp_rule_add_array(ctx,0x7fff0000,nr,1,C.byref(anon))==0,'anonymous mapping rule')
    allow('read',input_fd);allow('write',archive_fd);allow('write',ready_fd)
    allow('fdatasync',archive_fd);allow('fsync',archive_fd)
    require(lib.seccomp_load(ctx)==0,'install filter');lib.seccomp_release(ctx)
def run(fd,output,ready):
    bind_parent(int(os.environ["FORECAST24_PARENT"]));paths()
    from five_models import load
    from compare import minimal_replay,endpoint_row
    # Ensure frozen kernels and their lazy imports are resident before closing path access.
    model=load();probe=Endpoint(model)
    for i in range(31):
        t=(1000+i)*60000
        probe.step('init',t,t*10**6,dict(bid='1',ask='2',bid_size='3',ask_size='4',mid='1.5',exchange_ms=t,receive_ms=t,id=i))
    model.hmm.q=model.hmm.t=None;engine=Endpoint(model)
    f=os.fdopen(output,'wb',buffering=0);archive=Archive(f,LIMITS['forecasts'])
    restrict(fd,output,ready)
    for test in (lambda:os.open('/dev/null',os.O_WRONLY),lambda:socket.socket()):
        try:test()
        except PermissionError:pass
        else:raise ValueError('forecast output boundary failed')
    os.write(ready,b'R');os.close(ready)
    while True:
        packet=os.read(fd,32768)
        require(packet,'endpoint channel ended without a close record')
        if packet==b'END':break
        session,t,cap,book,enqueued=json.loads(packet);began=time.time_ns()
        row=engine.step(session,t,cap,book)
        finish=time.time_ns();row.update(enqueued=enqueued,began=began,finish=finish,cap=cap)
        archive.put(encoded(row)+b'\n')
        # One durable endpoint receipt per minute, outside both capture and strict execution.
        archive.flush()
    archive.finish()
if __name__=='__main__':run(*map(int,sys.argv[1:]))
