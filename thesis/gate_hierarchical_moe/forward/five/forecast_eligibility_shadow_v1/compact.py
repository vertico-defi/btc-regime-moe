"""Length-bounded lossless records with ordered, integrity-checked independent chunks."""
import hashlib,io,os,struct,time,zlib
from common import require,MIB
HEADER=struct.Struct('!4sIII32s')
MAX=32768
LIMITS={'input':64*MIB,'offers':32*MIB,'timings':72*MIB,'feed':MIB,'routes':2*MIB,'strict-time':MIB,'forecasts':16*MIB}
class Archive:
    def __init__(self,file,limit):
        self.file=file;self.limit=limit;self.buf=bytearray();self.part=0;self.size=0;self.last=time.monotonic();self.total=hashlib.sha256()
    def flush(self,final=False):
        if not self.buf and not final:return
        raw=bytes(self.buf);data=zlib.compress(raw,3)
        tag=b'END1' if final else b'BLK1'
        checksum=hashlib.sha256(raw).digest() if not final else self.total.digest()
        frame=HEADER.pack(tag,self.part,len(raw),len(data),checksum)+data
        require(self.size+len(frame)<=self.limit,'archive byte cap')
        require(self.file.write(frame)==len(frame),'short archive write')
        self.size+=len(frame);self.part+=1;self.buf.clear();self.file.flush();os.fdatasync(self.file.fileno());self.last=time.monotonic()
    def put(self,line):
        require(0<len(line)<=MAX and line.endswith(b'\n') and b'\n' not in line[:-1],'invalid record framing')
        if len(self.buf)+len(line)>MAX:self.flush()
        self.buf.extend(line);self.total.update(line)
        if time.monotonic()-self.last>=5:self.flush()
    def finish(self):self.flush();self.flush(True)
def records(file,prefix=False):
    idx=0;total=hashlib.sha256()
    while True:
        h=file.read(HEADER.size)
        if len(h)!=HEADER.size:
            if prefix:return
            raise ValueError('incomplete archive header')
        tag,n,raw_n,size,checksum=HEADER.unpack(h)
        require(n==idx and tag in (b'BLK1',b'END1') and raw_n<=MAX and 0<size<=MAX+64,'invalid chunk header')
        data=file.read(size)
        if len(data)!=size:
            if prefix:return
            raise ValueError('incomplete archive chunk')
        de=zlib.decompressobj();raw=de.decompress(data,raw_n+1)
        require(de.eof and not de.unused_data and not de.unconsumed_tail and len(raw)==raw_n,'bad compressed block')
        if tag==b'END1':
            require(not raw and checksum==total.digest() and not file.read(1),'invalid close')
            return
        require(raw.endswith(b'\n') and hashlib.sha256(raw).digest()==checksum,'chunk digest')
        total.update(raw);idx+=1
        yield from raw.splitlines(keepends=True)
class TextStream:
    def __init__(self,p):self.p=p
    def open(self):
        class Reader:
            def __enter__(self_):self_.f=self.p.open('rb');return (line.decode() for line in records(self_.f))
            def __exit__(self_,*exc):self_.f.close()
        return Reader()
class EvidenceFolder:
    def __init__(self,root):self.root=root
    def __truediv__(self,key):
        if key.endswith('.jsonl'):return TextStream(self.root/(key[:-6]+'.elz'))
        return self.root/key
