from pathlib import Path
import os,signal,subprocess,sys,time,json
base=Path(__file__).resolve().parent
script=str(base/'collect45.py')
python=str(base.parents[2]/'experiments/macrohft_benchmark/.venv311/bin/python')
end=json.loads((base/'private/window.json').read_text())['end']
assert time.time()*1000<end
assert not (base/'private/D2.db').exists()
cmd=subprocess.check_output(['systemctl','--user','show','gate-five-feed45-comparison','-p','MainPID','--value'],text=True)
parent=int(cmd);children=Path('/proc',cmd.strip(),'task',cmd.strip(),'children').read_text().split()
match=[int(pid) for pid in children if Path('/proc',pid,'cmdline').read_bytes().split(b'\0')[:-1]==[os.fsencode(python),b'-IB',os.fsencode(script),b'D']]
assert len(match)==1
import select
fd=os.pidfd_open(match[0]);poll=select.poll();poll.register(fd,select.POLLIN)
signal.pidfd_send_signal(fd,signal.SIGINT);assert poll.poll(12000),'prior disposable depth reader did not exit';os.close(fd)
assert (base/'private/D.end').exists()
os.execv(python,[python,'-IB',script,'D2'])
