"""Private diagnostic sink. Never provides trading or recovery authority."""
import argparse
import json
import os
from pathlib import Path
import re
import socket
import stat
import sys
import struct
import time

if __name__=='__main__':
    sys.path.insert(0,str(Path(__file__).resolve().parent))
from telemetry import CAP,CODES,DEST,VERSION

LIMIT=4*1024*1024


def _unique(items):
    result={}
    for key,value in items:
        if key in result:
            raise ValueError("ambiguous JSON member")
        result[key]=value
    return result


def _canonical(row):
    return json.dumps(row,sort_keys=True,allow_nan=False,separators=(',',':')).encode()


def _decode(raw):
    if len(raw)>CAP:
        raise ValueError("oversized packet")
    d=json.loads(raw.decode("utf-8"), object_pairs_hook=_unique)
    if not isinstance(d,dict) or (
        type(d['schema']) is not int or d['schema']!=VERSION
        or not re.fullmatch('[a-f0-9]{32}',d['boot'])
        or not re.fullmatch('[a-f0-9]{32}',d['invocation'])
        or any(type(d[n]) is not int or d[n]<=0 for n in ('sequence','pid','start_ticks'))
        or type(d['mono_ns']) is not int or d['mono_ns']<0
        or d['actor'] not in ('parent','worker','recovery')
        or not isinstance(d['predicate'],list) or not set(d['predicate'])<=CODES
        or len(_canonical(d))>CAP):
        raise ValueError("invalid receipt")
    return d


def accept(raw,uid,flags,now,boot):
    if uid!=os.getuid() or flags & (socket.MSG_TRUNC|socket.MSG_CTRUNC):
        return None
    try:
        d=_decode(raw)
        if d['boot']==boot and 0<=now-d['mono_ns']<=690_000_000_000:
            return d
    except (TypeError,KeyError,ValueError,RecursionError,OverflowError):
        pass
    return None


class Evidence:
    """One bounded private file, append-only. A conflict stays disputed on reopen."""
    def __init__(self,stream):
        self.stream=stream
        self._variants={}
        self.size=0
        stream.seek(0)
        for line in stream:
            self.size+=len(line)
            if self.size>LIMIT or not line.endswith(b'\n'):
                raise ValueError("incomplete or oversized evidence, preserve for review")
            # Enforce format here. Boot and freshness were checked at receipt.
            d=_decode(line[:-1])
            self._variants.setdefault(self.key(d),set()).add(_canonical(d))

    @staticmethod
    def key(d):
        # A parent reports the subject writer's PID. The actor disambiguates
        # parent and worker. Changes to PID, start ticks or session under the
        # same key are contradictory evidence, not another identity.
        return (d['boot'],d['invocation'],d['actor'],d['sequence'])

    def append_validated(self,d):
        key=self.key(d)
        variants=self._variants.get(key)
        raw=_canonical(d)
        if variants is not None and raw in variants:
            return 'conflict' if len(variants)>1 else 'duplicate'
        if len(raw)>CAP or self.size+len(raw)+1>LIMIT:
            raise ValueError("receipt limit")
        if self.stream.write(raw+b'\n')!=len(raw)+1:
            raise OSError("partial diagnostic write, preserve for review")
        self.size+=len(raw)+1
        self._variants.setdefault(key,set()).add(raw)
        return 'conflict' if variants is not None else 'recorded'

    def conflict_keys(self):
        return {key for key,rows in self._variants.items() if len(rows)>1}

    def uncontested(self):
        # For use on a closed snapshot only. Never resolve conflicting values
        # by taking the earliest, latest or most frequent.
        return {key:json.loads(next(iter(rows))) for key,rows in self._variants.items()
                if len(rows)==1}

    def summary(self):
        conflicts=self.conflict_keys()
        return dict(observed_keys=len(self._variants),conflicted_keys=len(conflicts),
                    retained_variants=sum(map(len,self._variants.values())),
                    capacity_reached=self.size+CAP+1>LIMIT,
                    disposition='conflict' if conflicts else 'no_observed_conflict')


def open_sink(folder,*,readonly):
    folder=folder.resolve(strict=True)
    if folder.stat().st_uid!=os.getuid() or folder.stat().st_mode & 0o077:
        raise ValueError('private sink required')
    flags=os.O_RDONLY if readonly else os.O_APPEND|os.O_CREAT|os.O_RDWR
    fd=os.open(folder/'guard-diagnostics.jsonl',flags|os.O_NOFOLLOW|os.O_NONBLOCK,0o600)
    try:
        info=os.fstat(fd)
        if (not stat.S_ISREG(info.st_mode) or info.st_uid!=os.getuid() or info.st_nlink!=1
                or info.st_mode&0o077 or info.st_size>LIMIT):
            raise ValueError('unsafe receipt destination')
        return os.fdopen(fd,'rb' if readonly else 'a+b',buffering=0)
    except BaseException:
        os.close(fd)
        raise


def receive_one(sock,index,boot):
    raw,anc,flags,_=sock.recvmsg(CAP,socket.CMSG_SPACE(12))
    creds=[struct.unpack('3i',v) for level,k,v in anc if
           (level,k)==(socket.SOL_SOCKET,socket.SCM_CREDENTIALS) and len(v)==12]
    if len(creds)!=1:
        return 'rejected'
    d=accept(raw,creds[0][1],flags,time.monotonic_ns(),boot)
    if d is None or (d['actor']=='worker' and d['pid']!=creds[0][0]):
        return 'rejected'
    return index.append_validated(d)


def main(folder):
    boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip().replace('-','')
    with socket.socket(socket.AF_UNIX,socket.SOCK_DGRAM) as sock:
        sock.setsockopt(socket.SOL_SOCKET,socket.SO_PASSCRED,1)
        sock.bind(DEST)
        try:
            with open_sink(folder,readonly=False) as out:
                index=Evidence(out)
                while index.size+CAP+1<=LIMIT:
                    receive_one(sock,index,boot)
        finally:
            os.unlink(DEST)


if __name__=='__main__':
    os.umask(0o077)
    ap=argparse.ArgumentParser()
    ap.add_argument('folder',type=Path)
    ap.add_argument('--audit',action='store_true',help='Read a closed private receipt file without opening a socket')
    args=ap.parse_args()
    if args.audit:
        with open_sink(args.folder,readonly=True) as src:
            result=Evidence(src).summary()
        print(json.dumps(result,sort_keys=True))
        if result['conflicted_keys'] or result['capacity_reached']:
            raise SystemExit(2)
    else:
        main(args.folder)
