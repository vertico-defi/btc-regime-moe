"""Independent bounded private sink. Receipts are diagnostic evidence only."""
import argparse
import json
import os
from pathlib import Path
import socket
import struct
import time

from telemetry import CAP,CODES,DEST,VERSION

LIMIT=4*1024*1024
def accept(raw,uid,flags,now,boot):
    if uid!=os.getuid() or flags & (socket.MSG_TRUNC|socket.MSG_CTRUNC) or len(raw)>CAP:return None
    try:
        d=json.loads(raw)
        import re
        if (d['schema']!=VERSION or d['boot']!=boot or not re.fullmatch('[a-f0-9]{32}',d['invocation'])
                or type(d['mono_ns']) is not int or not 0<=now-d['mono_ns']<=690_000_000_000
                or type(d['sequence']) is not int or not 0<d['sequence'] or type(d['pid']) is not int
                or type(d['start_ticks']) is not int or d['actor'] not in ('parent','worker','recovery')
                or not isinstance(d['predicate'],list) or not set(d['predicate'])<=CODES):return None
        return d
    except (UnicodeError,TypeError,KeyError,ValueError):return None

def main(folder):
    folder=folder.resolve(strict=True)
    if folder.stat().st_uid!=os.getuid() or folder.stat().st_mode & 0o077:raise ValueError('private sink required')
    boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip().replace('-','')
    target=folder/'guard-diagnostics.jsonl'
    with socket.socket(socket.AF_UNIX,socket.SOCK_DGRAM) as sock:
        sock.setsockopt(socket.SOL_SOCKET,socket.SO_PASSCRED,1)
        # Exclusive endpoint. Leave pre-existing listeners alone.
        sock.bind(DEST)
        try:
            fd=os.open(target,os.O_APPEND|os.O_NOFOLLOW|os.O_CREAT|os.O_WRONLY,0o600)
            with os.fdopen(fd,'ab',buffering=0) as out:
                info=os.fstat(fd)
                import stat
                if not stat.S_ISREG(info.st_mode) or info.st_uid!=os.getuid() or info.st_nlink!=1 or info.st_mode&0o077:
                    raise ValueError('unsafe receipt destination')
                while os.fstat(fd).st_size+CAP+1<=LIMIT:
                    raw,anc,flags,_=sock.recvmsg(CAP,socket.CMSG_SPACE(12))
                    creds=[struct.unpack('3i',v) for level,k,v in anc if (level,k)==(socket.SOL_SOCKET,socket.SCM_CREDENTIALS)]
                    d=accept(raw,creds[0][1] if len(creds)==1 else -1,flags,time.monotonic_ns(),boot)
                    if d and (d['actor']!='worker' or d['pid']==creds[0][0]):
                        out.write(raw+b'\n')
        finally:os.unlink(DEST)
if __name__=='__main__':
    os.umask(0o077)
    ap=argparse.ArgumentParser();ap.add_argument('folder',type=Path);main(ap.parse_args().folder)
