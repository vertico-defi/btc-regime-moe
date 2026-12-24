"""Local atomic task store. No pickle. A receipt is committed last."""
import os,time
from pathlib import Path
import numpy as np
from inputs3d import sha,digest,require,encode,write,obj

def frozen(path,value):
    raw=encode(value)+b'\n'
    if path.exists():
        require(path.is_file() and not path.is_symlink() and path.read_bytes()==raw,'frozen identity differs: '+path.name)
    else:write(path,value)
    return sha(path)

def receipt(path):
    return path.with_name(path.name+'.receipt.json')

def valid(path,key):
    s=receipt(path)
    if not s.is_file():return False
    if path.is_symlink() or s.is_symlink() or not path.is_file():raise ValueError('unsafe/missing committed task '+path.name)
    v=obj(s)
    require(v['input']==digest(encode(key)) and v['sha256']==sha(path),'failed task binding '+path.name)
    return True

def task(path,key,produce,interrupt=False):
    meta=receipt(path)
    path.parent.mkdir(parents=True,exist_ok=True)
    require(not path.is_symlink() and not meta.is_symlink(),'symlink in store')
    if not valid(path,key):
        x=produce()
        temp=path.with_name(path.name+'.partial')
        require(not temp.is_symlink(),'unsafe temporary file')
        with temp.open('wb') as fp:
            if path.suffix=='.json':fp.write(encode(x)+b'\n')
            else:
                require(all(not np.asarray(v).dtype.hasobject for v in x.values()),'no objects in checkpoints')
                np.savez_compressed(fp,**x)
            fp.flush();os.fsync(fp.fileno())
        if interrupt:raise InterruptedError('injected before commit')
        os.replace(temp,path)
        write(meta,dict(key=key,input=digest(encode(key)),sha256=sha(path)))
        require(valid(path,key),'receipt readback')
    if path.suffix=='.json':return obj(path)
    with np.load(path,allow_pickle=False) as z:return {k:z[k] for k in z.files}

def recovery_test(dest,name,data):
    dest.mkdir(parents=True,exist_ok=True)
    test=dest/(str(time.time_ns())+'_'+name)
    key=['isolated pilot recovery',name]
    try: task(test,key,lambda:data,interrupt=True)
    except InterruptedError:pass
    else: raise ValueError('missing interrupted write')
    require(not receipt(test).exists() and not test.exists(),'interrupted receipt')
    y=task(test,key,lambda:data)
    if test.suffix=='.json':require(encode(y)==encode(data),'JSON recovery')
    else:
        require(set(y)==set(data),'recovery schema')
        for k in y:np.testing.assert_array_equal(y[k],data[k])
    task(test,key,lambda:(_ for _ in ()).throw(RuntimeError('unexpected recomputation')))
    v=obj(receipt(test)); v['sha256']='0'*64;write(receipt(test),v)
    try:valid(test,key)
    except ValueError:return True
    raise ValueError('corruption accepted')
