"""Lossless immutable log segments for synthetic fixtures only."""
import hashlib,os,struct,uuid,zlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];HEADER=struct.Struct('>4sQQ32s');MAX=4*1024*1024

def _folder(folder):
 folder=Path(folder).absolute();base=ROOT/'tmp/synthetic'
 if base not in folder.parents or folder.resolve()!=folder:raise ValueError('log segments restricted to synthetic fixtures')
 return folder

def write_segment(folder,sequence,raw):
 folder=_folder(folder)
 if type(sequence) is not int or sequence<0 or not isinstance(raw,bytes) or len(raw)>MAX:raise ValueError('invalid synthetic log segment')
 folder.mkdir(mode=0o700,parents=True,exist_ok=True);payload=zlib.compress(raw,6);data=HEADER.pack(b'GML1',len(raw),len(payload),hashlib.sha256(raw).digest())+payload;final=folder/(f'{sequence:016d}.gml');temp=folder/('.pending_'+uuid.uuid4().hex);fd=os.open(temp,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'wb') as f:f.write(data);f.flush();os.fsync(f.fileno())
 os.link(temp,final,follow_symlinks=False);dfd=os.open(folder,os.O_RDONLY|os.O_DIRECTORY)
 try:os.fsync(dfd);os.unlink(temp);os.fsync(dfd)
 finally:os.close(dfd)
 return final

def read_segment(folder,sequence):
 folder=_folder(folder)
 if type(sequence) is not int or sequence<0:raise ValueError('invalid synthetic log sequence')
 fd=os.open(folder/(f'{sequence:016d}.gml'),os.O_RDONLY|os.O_NOFOLLOW)
 with os.fdopen(fd,'rb') as f:data=f.read(MAX*2+HEADER.size+1)
 if len(data)<HEADER.size:raise ValueError('truncated log segment')
 magic,raw_len,packed_len,digest=HEADER.unpack(data[:HEADER.size]);payload=data[HEADER.size:]
 if magic!=b'GML1' or raw_len>MAX or len(payload)!=packed_len:raise ValueError('invalid log segment header')
 obj=zlib.decompressobj();raw=obj.decompress(payload,MAX+1)
 if len(raw)!=raw_len or not obj.eof or obj.unused_data or obj.unconsumed_tail or hashlib.sha256(raw).digest()!=digest:raise ValueError('log segment integrity')
 return raw
