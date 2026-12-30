"""Private same-filesystem release preparation and reversible directory exchange."""
import ctypes
import hashlib
import json
import os
from pathlib import Path
import shutil
import stat

FILES=('cutover.py','cold_start.py','successor.py','guarded_loop.py','shadow_swap.py','veto.py')


def check(ok, why):
    if not ok:raise RuntimeError(why)


def fingerprint(root):
    check(root.resolve()==root and root.is_dir() and not root.stat().st_mode & 0o077,'unsafe release root')
    rows=[]
    for p in (root,*sorted(root.rglob('*'))):
        info=p.lstat()
        check(info.st_uid==os.getuid() and
              (stat.S_ISDIR(info.st_mode) or stat.S_ISREG(info.st_mode) and info.st_nlink==1),
              'untrusted release member')
        digest=hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None
        rows.append((str(p.relative_to(root)),stat.S_IMODE(info.st_mode),digest))
    return hashlib.sha256(json.dumps(rows,separators=(',',':')).encode()).hexdigest()


def sync(root):
    fd=os.open(root,os.O_DIRECTORY|os.O_NOFOLLOW)
    try:os.fsync(fd)
    finally:os.close(fd)


def prepare(original,staged,alternate):
    before=fingerprint(original)
    check(not alternate.exists() and alternate.parent.resolve()==alternate.parent,'unsafe alternate path')
    shutil.copytree(original,alternate)
    check(fingerprint(alternate)==before,'copy inconsistent')
    for n in FILES:
        src=staged/n
        check(src.is_file() and src.resolve()==src,'invalid candidate source')
        with (alternate/n).open('wb') as f:
            if not (original/n).exists():os.fchmod(f.fileno(),0o600)
            f.write(src.read_bytes());f.flush();os.fsync(f.fileno())
    # All cloned files, including unmodified dependencies, must survive power loss.
    for p in alternate.rglob('*'):
        if p.is_file():
            with p.open('rb') as f:os.fsync(f.fileno())
    for directory in sorted((p for p in alternate.rglob('*') if p.is_dir()),reverse=True):
        sync(directory)
    sync(alternate);sync(alternate.parent)
    return before,fingerprint(alternate)


def select_release(active,alternate,desired,other):
    actual=(fingerprint(active),fingerprint(alternate))
    check(desired!=other and actual in ((desired,other),(other,desired)), 'unreviewed or incomplete release pair')
    if actual==(other,desired):
        libc=ctypes.CDLL(None,use_errno=True)
        rename=libc.renameat2
        rename.argtypes=(ctypes.c_int,ctypes.c_char_p,ctypes.c_int,ctypes.c_char_p,ctypes.c_uint)
        if rename(-100,os.fsencode(active),-100,os.fsencode(alternate),2)!=0:
            err=ctypes.get_errno()
            raise OSError(err,os.strerror(err))
    sync(active.parent);sync(alternate.parent)
    check((fingerprint(active),fingerprint(alternate))==(desired,other),'release reconciliation failed')
