"""Crash-safe gate epoch checkpoints. No scientific completion flags.

Use one private, non-symlinked subdirectory *inside* the 4B run per key,
after guard, design freeze, caller root checks and singleton acquisition.
Immutable per-epoch markers are installed last. Ignore orphaned blobs left
before a commit. Never fall back past an invalid committed checkpoint.
"""
from pathlib import Path
from hashlib import sha256
import json
import os
import re
import tempfile
from cross_keys import Key

def _sync(directory):
    d=os.open(directory,os.O_RDONLY|os.O_DIRECTORY)
    try:
        os.fsync(d)
    finally:
        os.close(d)

def _append(path,content):
    # Link the fully synced file into place without replacing an earlier one.
    fd,tmp=tempfile.mkstemp(dir=path.parent,prefix='.unfinished-')
    try:
        with os.fdopen(fd,'wb') as h:
            h.write(content)
            h.flush()
            os.fsync(h.fileno())
        os.link(tmp,path)
        _sync(path.parent)
    finally:
        os.unlink(tmp)

def _read(path):
    if path.is_symlink() or not path.is_file():
        raise ValueError('unsafe or missing checkpoint')
    return path.read_bytes()

class EpochStore:
    """The owner must verify the path and pin each gate's final chain head
    in the selected model receipt. Do not mix pilot test copies and production.
    """
    def __init__(self,run_root,folder,key,fingerprint):
        root=Path(run_root).absolute()
        folder=Path(folder).absolute()
        if (root.resolve(strict=True)!=root or folder.resolve(strict=True)!=folder
                or root not in folder.parents or not folder.is_dir()
                or not isinstance(key,Key) or key.inherited
                or not re.fullmatch('[a-f0-9]{64}',fingerprint)):
            raise ValueError('invalid epoch-store root or fingerprint')
        self.folder=folder
        self.key=key
        self.fp=fingerprint
        self.epoch=0
        self.head=None
        self.load_verified=False

    def _identity(self,epoch,previous,digest):
        return dict(key=self.key.name,epoch=epoch,previous=previous,
                    fingerprint=self.fp,bytes_sha256=digest)

    def scan(self):
        """Return verified bytes of last epoch, or None before any commit."""
        self.load_verified=False
        markers=sorted(self.folder.glob('*.json'))
        if len(markers)>300:
            raise ValueError('too many epochs')
        prev=None
        payload=None
        for seq,marker in enumerate(markers,start=1):
            if marker.name!=f'epoch_{seq:03d}.json':
                raise ValueError('epoch chain gap or foreign marker')
            raw=_read(marker)
            item=json.loads(raw)
            digest=item['bytes_sha256']
            if (not re.fullmatch('[a-f0-9]{64}',digest) or
                item!=self._identity(seq,prev,digest)):
                raise ValueError('epoch binding')
            payload=_read(self.folder/(digest+'.pt'))
            if sha256(payload).hexdigest()!=digest:
                raise ValueError('bad epoch payload')
            prev=sha256(raw).hexdigest()
        self.head=prev
        self.epoch=len(markers)
        self.load_verified=True
        return payload

    def append(self,epoch,payload):
        if (not self.load_verified or type(epoch) is not int or epoch!=self.epoch+1
                or epoch>300 or not isinstance(payload,bytes) or not payload):
            raise ValueError('invalid next epoch or unverified store')
        digest=sha256(payload).hexdigest()
        path=self.folder/(digest+'.pt')
        if not path.exists():
            _append(path,payload)
        if _read(path)!=payload:
            raise ValueError('inconsistent checkpoint blob')
        item=self._identity(epoch,self.head,digest)
        raw=json.dumps(item,sort_keys=True,allow_nan=False).encode()
        _append(self.folder/f'epoch_{epoch:03d}.json',raw)
        self.head=sha256(raw).hexdigest()
        self.epoch=epoch

    def load(self):
        payload=self.scan()
        if payload is None:
            return None
        import io,torch
        state=torch.load(io.BytesIO(payload),map_location='cpu',weights_only=True)
        if state['epoch']!=self.epoch or state['fingerprint']!=self.fp:
            raise ValueError('checkpoint metadata does not match contents')
        return state

    def save(self,state):
        import io,torch
        if state['fingerprint']!=self.fp:
            raise ValueError('wrong state fingerprint')
        b=io.BytesIO()
        torch.save(state,b)
        self.append(state['epoch'],b.getvalue())

