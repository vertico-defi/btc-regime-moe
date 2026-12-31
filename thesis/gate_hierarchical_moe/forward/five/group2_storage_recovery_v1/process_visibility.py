"""List same-user processes whose working directory cannot be verified without privileges."""
import json,os,sys,time
from pathlib import Path
def start_ticks(p):return int((p/'stat').read_text().rsplit(')',1)[1].split()[19])
def scan():
    denied=[]
    for p in Path('/proc').iterdir():
        if not p.name.isdigit():continue
        try:
            if p.stat().st_uid!=os.getuid():continue
            ticks=start_ticks(p)
            try:os.readlink(p/'cwd');continue
            except PermissionError:pass
            cmd=(p/'cmdline').read_bytes().split(b'\0')
            denied.append(dict(pid=int(p.name),start_ticks=ticks,name=(p/'comm').read_text().strip(),
                               argv0=os.fsdecode(cmd[0]),unit=(p/'cgroup').read_text().strip()))
        except (FileNotFoundError,ProcessLookupError):continue
    return denied
if __name__=='__main__':print(json.dumps(scan()))
