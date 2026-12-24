"""Read-only native replication. It does not purport to validate a single tick or order."""
import csv, gzip, hashlib, io, json, stat, zipfile
from pathlib import Path, PurePosixPath
import numpy as np

PINS = {
 'a':('phase3a_four_expert_review_small.zip','054f84ff02bda6ecf940f793ae46f9e08f74fa67822bfda4687b6242672cba2c',('F','A','N','S')),
 'b':('phase3b_joint_moe_review_small.zip','218e9e58518059617515bc91aa51a60b258087d2df83944f3bcc4866399c703b',('Aj','Nj'))}
PROTOCOL='e434909466c4f5d6a4d646fd05fa68feca871ea2a3499bf0a43c903bb27c36c0'
BOUNDS=(1672531200000,1704067200000,1735689600000,1767225600000)
DAY=86400000
SEEDS=(42,43,44)
def require(cond,msg):
    if not cond: raise ValueError(msg)
def sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for buf in iter(lambda:f.read(2**20),b''): h.update(buf)
    return h.hexdigest()
def digest(s): return hashlib.sha256(s).hexdigest()
def rows(data): return list(csv.DictReader(io.StringIO(data.decode('utf-8-sig'))))
def check_zip(z):
    names=z.namelist()
    require(len(names)==len(set(names)) and all(not PurePosixPath(n).is_absolute() and '..' not in PurePosixPath(n).parts and '\\' not in n and not stat.S_ISLNK(z.getinfo(n).external_attr>>16) for n in names),'archive path')
    require(z.testzip() is None,'ZIP CRC')
    m=json.loads(z.read('MANIFEST.json'))
    require(len(m)==len(names)-1 and set(x['path'] for x in m)==set(names)-{'MANIFEST.json'},'manifest keys')
    for x in m:
        data=z.read(x['path'])
        require(digest(data)==x['sha256'] and len(data)==x['bytes'],'manifest '+x['path'])
    return len(m)
def authenticate(path,phase):
    name,pin,arms=PINS[phase]
    require(sha(path)==pin,'incorrect archive '+name)
    with zipfile.ZipFile(path) as z:
        count=check_zip(z)
        def obj(f): return json.loads(z.read(f))
        def chk(f,h): require(digest(z.read(f))==h,'provenance '+f)
        design=obj('DESIGN_FROZEN.json')
        config=obj('CONFIG_FROZEN.json')
        chk('PROTOCOL.md',design['protocol_sha256'])
        chk('review/preflight.json',design['preflight_sha256'])
        chk('DESIGN_FROZEN.json',config['design_sha256'])
        ev=obj('review/EVALUATION_COMMIT.json')
        require(ev['status']=='pass' and obj('review/production_complete.json')['status']=='pass','prior status')
        chk('CONFIG_FROZEN.json',ev['config_sha256'])
        omitted=[f for f in ev['sha256'] if 'review/'+f not in z.namelist()]
        require(omitted==['first_divergence.csv'],'unexpected evaluation omissions')
        for f,h in ev['sha256'].items():
            if f not in omitted: chk('review/'+f,h)
        for f,h in config['artifact_sha256'].items():
            if f in z.namelist(): chk(f,h)
        annual=rows(z.read('review/annual_metrics.csv'))
        linked=rows(z.read('review/linked_metrics.csv'))
        daily=rows(gzip.decompress(z.read('review/daily_returns.csv.gz')))
        require((len(annual),len(linked),len(daily))==(ev['annual_accounts'],ev['linked_accounts'],ev['daily_rows']),'prior key counts')
        return dict(phase=phase,zip_sha256=pin,members=count,config=ev['config_sha256'],evaluation_files=len(ev['sha256'])-len(omitted),local_only=omitted),annual,linked,daily,rows(z.read('review/paired.csv'))
def metrics(r):
    path=np.r_[1.,np.cumprod(1+r)]
    return dict(gross_return=path[-1]-1,sharpe=365**.5*r.mean()/r.std(ddof=1),
                max_drawdown_daily=np.max(1-path/np.maximum.accumulate(path)))
def same(got,row):
    for k,v in got.items():
        require(abs(float(row[k])-v)<=2e-10,'metric mismatch '+k)
