"""Sequential bounded Group 2 restoration and explicitly allowlisted removal."""
import argparse,calendar,csv,datetime,fcntl,hashlib,json,os,shutil,signal,stat,subprocess,sys,tempfile,time
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent
BASE=HERE.parent
ROOT=BASE.parents[1]
CACHE=ROOT/'experiments/gate_exit_moe/cache'
DAILY=ROOT/'experiments/gate_oprea/work/tape'
FIVE=ROOT/'experiments/gate_moe_forward_five'
OLD=BASE/'recorder_continuity_20261231T112057Z'
ARCH=ROOT/'data/gate/spot/BTC-USDT/source/spot/deals'
MIB=1024**2
MONTHS=set('202108 202109 202110 202111 202112 202202 202203 202207 202208 202302 202304 202305 202307 202310 202401 202402 202403 202404 202405 202406 202407 202408 202409 202410 202411 202412 202501 202502 202503 202506 202507 202508 202509 202510 202511 202512'.split())
DTYPE=np.dtype([(k,'<i8') for k in ('id','t','p','q','side')])
def require(ok,reason):
    if not ok:raise ValueError(reason)
def digest(b):return hashlib.sha256(b).hexdigest()
def regular(p):
    s=p.lstat()
    require(stat.S_ISREG(s.st_mode) and p.resolve()==p and s.st_dev==ROOT.stat().st_dev,'unsafe file '+str(p))
    return (s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns,s.st_blocks*512,s.st_nlink)
def inventory():
    p=OLD/'private/public-review/group2-verified-metadata.json'
    require(digest(p.read_bytes())=='c54c07e649c6d3a8c9cb9c777922748117f248f7848c93d1a2ab119043f826dc','inventory binding')
    index={r['month']:r for r in json.loads(p.read_bytes())}
    require(set(index)==MONTHS and sum(r['allocated'] for r in index.values())==7857254400,'group roster')
    p=FIVE/'FIVE_CLEANUP_CANDIDATES.csv'
    require(digest(p.read_bytes())=='76e1473fc70f67afd575ba9c9eb108816d29651985089e09a50b270e5c89e409','candidate receipt')
    with p.open() as f: candidates={Path(r['path']).stem:r for r in csv.DictReader(f) if r['candidate_group']=='2'}
    require(set(candidates)==MONTHS,'candidate roster')
    result={}
    for month,item in index.items():
        row=candidates[month];q=FIVE/'tape_comparison_receipts'/(month+'.json')
        require(str(q)==row['evidence_path'] and regular(q) and digest(q.read_bytes())==item['receipt_sha256'],'comparison receipt')
        r=json.loads(q.read_bytes())
        require(r['month']==month and str(CACHE/(month+'.trades'))==r['monthly_path']==item['monthly_path']==row['path'],'monthly path')
        require(r['source']==item['source_path']==str(ARCH/month/('BTC_USDT-'+month+'.csv.gz')) and r['source_sha256']==item['source_sha256'],'source binding')
        require(r['monthly_sha256']==row['content_sha256']==item['monthly_sha256'] and r['monthly_allocated_bytes']==item['allocated']==int(row['allocated_bytes']),'monthly binding')
        dates=calendar.monthrange(int(month[:4]),int(month[4:]))[1]
        require([v['path'] for v in r['daily']]==[str(DAILY/f'{month}{day:02d}.npy') for day in range(1,dates+1)],'calendar scope')
        result[month]=r
    return result
def rebuild(r,out,check):
    """The restoration path needs only the named daily payloads and authenticated receipt."""
    total=0;h=hashlib.sha256();daily=[]
    for d in r['daily']:
        p=Path(d['path']);s=regular(p);require(s[2]==d['file_bytes'],'daily size')
        with p.open('rb') as f:
            version=np.lib.format.read_magic(f)
            require(version==(1,0),'unsupported NPY header')
            shape,fortran,dtype=np.lib.format.read_array_header_1_0(f)
            require(shape==(d['records'],) and not fortran and dtype==DTYPE and s[2]-f.tell()==shape[0]*40,'daily schema')
            part=hashlib.sha256()
            while chunk:=f.read(MIB):
                check();require(out.write(chunk)==len(chunk),'short restore write')
                total+=len(chunk);h.update(chunk);part.update(chunk)
                if total//(8*MIB)!=(total-len(chunk))//(8*MIB):
                    out.flush();os.fdatasync(out.fileno());time.sleep(.12)
        require(s==regular(p),'daily changed')
        daily.append((str(p),s,part.hexdigest()))
    out.flush();os.fsync(out.fileno())
    require(total==r['monthly_bytes']==r['records']*40 and h.hexdigest()==r['monthly_sha256'],'restored digest')
    return daily
def verify_stream(path,check,mirror=None):
    signature=regular(path);h=hashlib.sha256()
    with path.open('rb') as f:
        while chunk:=f.read(MIB):
            check();h.update(chunk)
            if mirror is not None:require(mirror.read(len(chunk))==chunk,'preview differs from original')
        if mirror is not None:require(not mirror.read(1),'preview trailing bytes')
    require(regular(path)==signature,'changed during verification')
    return h.hexdigest(),signature
def workflow_quiet():
    # The normal workflow holds run.lock. Also detect direct, unlocked invocations.
    att=json.loads((HERE/'private/cwd-attestation.json').read_bytes())
    require(att['boot']==Path('/proc/sys/kernel/random/boot_id').read_text().strip(),'attestation boot mismatch')
    observed={pid:(ticks,name,exe,Path(cwd)) for pid,ticks,name,exe,cwd in att['rows']}
    for p in Path('/proc').iterdir():
        if not p.name.isdigit():continue
        try:
            if p.stat().st_uid!=os.getuid():continue
            args=(p/'cmdline').read_bytes().split(b'\0')
            if not args:continue
            try:cwd=(p/'cwd').resolve(strict=True)
            except PermissionError:
                ticks=int((p/'stat').read_text().rsplit(')',1)[1].split()[19])
                ident=(ticks,(p/'comm').read_text().strip(),os.fsdecode(args[0]))
                old=observed.get(int(p.name))
                require(old is not None and ident==old[:3],'unresolved protected process '+p.name)
                cwd=old[3]
                require(cwd in (Path('/'),Path.home()),'protected cwd outside attestation')
            for arg in args[:8]:
                if not arg or len(arg)>4096:continue
                q=Path(os.fsdecode(arg))
                if q.name not in ('study.py','prepare.py','run.sh','label','verify_tape_more.py','verify_tape_months.py'):continue
                q=(cwd/q).resolve()
                if q.parent in (CACHE,CACHE.parent) or q in (FIVE/'src/verify_tape_more.py',FIVE/'src/verify_tape_months.py'):
                    raise ValueError('active tape consumer '+p.name)
        except (FileNotFoundError,ProcessLookupError):continue
def remove(r,check,minimum,event):
    month=r['month'];p=Path(r['monthly_path']);sig=regular(p);raw=Path(r['source'])
    earlier=[json.loads(line) for q in (HERE/'private').glob('proofs-*.jsonl') for line in q.read_bytes().splitlines()]
    earlier.extend(json.loads(q.read_bytes()) for q in (HERE/'private').glob('compressed-proof-*.json'))
    require(any(x.get('passed') and x['month']==month and tuple(x['identity'])==sig and x['preview_and_monthly_sha256']==r['monthly_sha256'] for x in earlier),'prior independent identity proof')
    require(sig[2]==r['monthly_bytes'] and sig[5]==r['monthly_allocated_bytes'] and sig[6]==1,'target metadata')
    require(shutil.disk_usage(ROOT).free>=minimum+sig[5]+2*MIB,'insufficient protected restore space')
    prev=(datetime.date(int(month[:4]),int(month[4:]),1)-datetime.timedelta(days=1)).strftime('%Y%m')
    deps=[CACHE/(m+'.labels.csv') for m in (prev,month)]
    meta=CACHE/(month+'.tape.json')
    deps.extend([meta,CACHE.parent/'prepare.py',CACHE.parent/'label.cpp',CACHE.parent/'run.sh',CACHE.parent/'study.py'])
    pins={str(q):regular(q) for q in deps}
    require(all(v[2]>0 for v in pins.values()),'missing dependent artifact')
    tape=json.loads(meta.read_bytes());require(tape['sha256']==r['source_sha256'] and tape['bytes']==sig[2],'raw parser receipt')
    checksum,raw_sig=verify_stream(raw,check);require(checksum==r['source_sha256'],'raw gzip identity')
    with tempfile.TemporaryFile(dir=HERE/'private') as tmp:
        daily=rebuild(r,tmp,check);tmp.seek(0)
        checksum,original=verify_stream(p,check,tmp)
        require(checksum==r['monthly_sha256'] and original==sig,'current cache mismatch')
    workflow_quiet()
    used=subprocess.run(['lsof','-nP','-F','p','--',str(p)],capture_output=True,timeout=15)
    require(used.returncode==1 and not used.stdout.strip() and not used.stderr.strip(),'open-file check inconclusive or busy')
    with p.open('rb') as fd:
        fcntl.fcntl(fd,fcntl.F_SETLEASE,fcntl.F_WRLCK)
        require(fd.fileno()>=0 and os.fstat(fd.fileno()).st_ino==sig[1],'leased identity')
        require(all(regular(Path(q))==s for q,s,_ in daily) and regular(raw)==raw_sig and all(regular(Path(q))==s for q,s in pins.items()),'retained dependencies changed')
        event(dict(event='verified',month=month,identity=sig,source_digest=r['source_sha256'],preview_sha256=checksum,days=daily,dependencies=pins))
        check()
        require(fcntl.fcntl(fd,fcntl.F_GETLEASE)==fcntl.F_WRLCK and regular(p)==sig,'exclusive original changed')
        before=shutil.disk_usage(ROOT).free
        p.unlink()
        d=os.open(CACHE,os.O_DIRECTORY)
        try:os.fsync(d)
        finally:os.close(d)
    event(dict(event='removed',month=month,allocated=sig[5],free_before=before,free_after=shutil.disk_usage(ROOT).free))
    print('removed',month,sig[5],flush=True)
def main():
    os.umask(0o077);ap=argparse.ArgumentParser()
    ap.add_argument('mode',choices=('restore','remove'));ap.add_argument('--month',choices=sorted(MONTHS));ap.add_argument('--destination',type=Path)
    args=ap.parse_args();catalog=inventory()
    sys.path[:0]=[str(FIVE/'src'),str(BASE/'recorder_recovery_20261230T202604Z')]
    from five_pilot_plan import evaluate
    from host_health import Health,Watch
    plan=evaluate();require(all(plan['checks'].values()),'operating prerequisites')
    minimum=max(32914573422,plan['required_free_bytes'])+256*MIB
    guard=Watch(Health(ROOT,minimum),HERE/'private'/f'health-{time.time_ns()}.jsonl')
    signal.signal(signal.SIGIO,lambda *_: (_ for _ in ()).throw(RuntimeError('competing file access')))
    try:
        if args.mode=='restore':
            require(args.month and args.destination and args.destination.resolve()==args.destination and len(args.destination.parents)>0,'explicit isolated destination required')
            r=catalog[args.month];require(args.destination.is_dir() and args.destination!=CACHE and args.destination.stat().st_dev==ROOT.stat().st_dev,'isolated same-filesystem preview')
            require(shutil.disk_usage(ROOT).free>=minimum+r['monthly_allocated_bytes']+2*MIB,'restore space')
            with (args.destination/(args.month+'.trades')).open('xb') as f:rebuild(r,f,guard.check)
            return
        require(not args.month and not args.destination,'use complete authorized inventory')
        with (CACHE.parent/'run.lock').open('rb') as lock,(HERE/'private'/f'cleanup-{time.time_ns()}.jsonl').open('x') as log:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);workflow_quiet()
            def event(v):
                print(json.dumps(dict(**v,utc_ns=time.time_ns())),file=log);log.flush();os.fsync(log.fileno())
            event(dict(event='begin',free=shutil.disk_usage(ROOT).free))
            for r in sorted(catalog.values(),key=lambda x:x['monthly_bytes']):
                guard.check()
                try:remove(r,guard.check,minimum,event)
                except (ValueError,OSError,subprocess.TimeoutExpired) as exc:
                    event(dict(event='skip',month=r['month'],reason=str(exc)));print('skipped',r['month'],str(exc),flush=True)
            event(dict(event='end',free=shutil.disk_usage(ROOT).free))
    finally:guard.close()
if __name__=='__main__':main()
