"""Allowlisted milestones for the authorised repo. No scientific runner imports."""
import csv, json, os, re, subprocess, time
from pathlib import Path
from inputs3d import ROOT, RUN, KIT, obj, write, require, sha, digest, encode

URL='https://github.com/vertico-defi/btc-regime-moe.git'
DEST='thesis/gate_hierarchical_moe/phase3d/'+RUN+'/'
RULES={'AGENTS.md':'629ec6a84cfeb46855dc436d93ba42625a868bf75d0c7d578fed4cb94793382b',
       'thesis/publication/README.md':'b5fef9ee51cf60e3ab9ab60893cf6f5f47b104a5c8eb56a50c776f4ec4a9481b',
       'thesis/publication/publish.py':'0015461f94d4a4c9081619269b78be1ee71e10684bb5c62da508dd1bbf48df87'}
STAGES=['implementation','verified_pilot','final_results']
def command(cwd,*args):
    v=subprocess.run(args,cwd=cwd,timeout=420,capture_output=True,text=True,stdin=subprocess.DEVNULL,
                     env={**os.environ,'GIT_TERMINAL_PROMPT':'0','GH_PROMPT_DISABLED':'1'})
    if v.returncode:
        # Never put raw Git stderr, URLs with embedded credentials or the environment in the public export.
        err=v.stderr.strip().splitlines()
        reason=re.sub(r'https?://\S+','[remote]',err[-1])[:220] if err else 'exit '+str(v.returncode)
        raise RuntimeError(args[0]+' '+reason)
    return v.stdout.strip()
def exports(stage):
    require(stage in STAGES,'unknown milestone')
    payload={}; manifest={}
    def add(name,data,source=None):
        require(not name.startswith('/') and '..' not in Path(name).parts and name not in payload,'unsafe export')
        text=data.decode('utf-8')
        require(b'\x00' not in data and len(data)<5*1024**2 and not re.search(r'/ho' r'me/[^/\s]+|/Us' r'ers/[^/\s]+|ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}',text),'sensitive export '+name)
        payload[name]=data
        manifest[name]={'source_sha256':sha(source) if source else digest(data),'export_sha256':digest(data)}
    allow=obj(KIT/'CODE_MANIFEST.json')
    for name,h in allow.items():
        p=KIT/name
        require(not p.is_symlink() and p.resolve().is_relative_to(KIT) and sha(p)==h,'changed code '+name)
        require(re.fullmatch(r'src/[a-zA-Z0-9_]+\.py|Gate_MoE_Phase3D_Codex\.md|README\.md|launch\.sh|registry\.json',name),'unexpected source '+name)
        add(name,p.read_bytes(),p)
    add('CODE_MANIFEST.json',(KIT/'CODE_MANIFEST.json').read_bytes())
    for name in ('test_receipt.json','DESIGN_FROZEN.json'):
        add('verification/'+name,(ROOT/name).read_bytes())
    if stage!='implementation':
        pilot=obj(ROOT/'pilot_check.json')
        add('verification/pilot_summary.json',encode({k:pilot[k] for k in ('status','days','recovery','corrupt_copy_rejected','source_prefixes','verified')}),ROOT/'pilot_check.json')
    if stage=='final_results':
        require(obj(ROOT/'ARCHIVE_VERIFIED.json')['status']=='pass','archive required')
        add('verification/counts.json',encode(obj(ROOT/'SCIENCE_COMPLETE.json')['counts']))
        for name in ('REPORT.md','results_section.tex','standalone.tex','REPRODUCE.md'):
            p=ROOT/'review'/name;add('review/'+name,p.read_bytes())
        def table(p,name):
            with p.open(encoding='utf8',newline='') as fp:
                data=list(csv.reader(fp))
            require(data and all(len(r)==len(data[0]) for r in data) and
                    not {'timestamp','time_ms','entry_slot','exit_slot','day','date','price','order_id','entry_price','decision_utc_ms'}.intersection(data[0]),'review table columns '+name)
            add(name+'.json',encode(data),p)
        for k in ('annual','linked','seed_summary','sensitivity','contrasts'):
            table(ROOT/'review/tables'/(k+'.csv'),'review/tables/'+k)
        for fold in (2,3):
            for seed in (42,43,44):
                key=f'fold{fold}_seed{seed}'
                for k in ('policy_exposure','exit_classes','outcome_classes','entry_matching','entry_contributions',
                          'episode_summary','episode_direction','pair_calls','value_bins','value_groups','support'):
                    p=ROOT/'cells'/key/'diagnostics'/(k+'.csv')
                    if p.is_file():table(p,'aggregates/'+key+'/'+k)
        add('FINAL.md',b'# Phase 3D historical diagnostics\n\n[Research report](review/REPORT.md) and [LaTeX section](review/results_section.tex). The code contains the figure generator. Tables use JSON row arrays with a header. Private records remain local. See the runbook for reproduction limits.\n')
    name='EXPORT_MANIFEST.json'
    payload[name]=encode(dict(stage=stage,status='science_complete' if stage=='final_results' else 'incomplete',files=manifest,
                              excluded=['private observations','per-day and per-trade histories','checkpoints','binary files','logs','archives','credentials','operational metadata']))
    return payload

def git_oid(data):
    import hashlib
    return hashlib.sha1(b'blob '+str(len(data)).encode('ascii')+b'\0'+data).hexdigest()

def verify_bytes(checkout,ref,payload):
    names=sorted(DEST+k for k in payload)
    feed=''.join(ref+':'+n+'\n' for n in names).encode()
    got=subprocess.run(['git','cat-file','--batch'],input=feed,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
                       cwd=checkout,check=True,timeout=240).stdout
    offset=0
    for name in names:
        j=got.index(b'\n',offset)
        oid,kind,n=got[offset:j].split()
        content=got[j+1:j+1+int(n)]
        wanted=payload[name[len(DEST):]]
        require(kind==b'blob' and digest(content)==digest(wanted) and git_oid(wanted)==oid.decode(),'remote content '+name)
        offset=j+2+int(n)
    require(offset==len(got),'trailing git data')

def publish(stage):
    # Retry a pending scoped commit before advancing to another milestone.
    pub=ROOT/'publication';pub.mkdir(exist_ok=True)
    checkout=pub/'checkout'
    if not checkout.exists():
        command(pub,'git','clone','--quiet','--single-branch','--branch','main','--filter=blob:none','--sparse',URL,'checkout')
        command(checkout,'git','sparse-checkout','set','thesis/publication','thesis/gate_hierarchical_moe/phase3d')
    def git(*args):return command(checkout,'git',*args)
    require(git('remote','get-url','origin')==URL and git('remote','get-url','--push','origin')==URL
            and git('branch','--show-current')=='main','checkout mismatch')
    require(not git('diff','--cached','--name-only'),'unrelated staged work')
    changes=git('status','--porcelain','--untracked-files=all').splitlines()
    require(all(line.split(maxsplit=1)[-1].startswith(DEST) for line in changes),'unrelated working file')
    remote=git('ls-remote','--heads','origin','refs/heads/main').split()[0]
    head=git('rev-parse','HEAD')
    if head!=remote:
        git('fetch','--no-tags','origin','refs/heads/main')
        if git('merge-base',head,remote)==head:git('merge','--ff-only',remote)
        else:require(git('rev-parse',head+'^')==remote,'remote divergence. Review pending commit before retry')
    for n,h in RULES.items():require(sha(checkout/n)==h,'review updated publication workflow '+n)
    data=exports(stage)
    allow=pub/(stage+'_allowlist.json')
    names=sorted(DEST+k for k in data)
    previous=git('ls-tree','-r','--name-only','HEAD','--',DEST).splitlines()
    require(set(previous)<=set(names),'unexpected existing paths')
    for k,b in data.items():
        target=checkout/(DEST+k)
        require(target.resolve().is_relative_to(checkout.resolve()) and not target.is_symlink(),'unsafe publish target')
        if target.exists() and k!='EXPORT_MANIFEST.json':
            require(target.read_bytes()==b,'would overwrite a changed export '+k)
        target.parent.mkdir(parents=True,exist_ok=True)
        target.write_bytes(b)
    write(allow,names)
    args=('python3','thesis/publication/publish.py','--checkout',str(checkout),'--allowlist',str(allow))
    command(checkout,*args,'--dry-run')
    result=json.loads(command(checkout,*args,'--message','Publish Gate MoE Phase 3D '+stage+(' (incomplete)' if stage!='final_results' else '')))
    require(result['status'] in ('published','unchanged'),'publisher failed')
    head=result['commit']
    require(git('ls-remote','--heads','origin','refs/heads/main').split()[0]==head,'remote verification failed')
    git('fetch','--no-tags','origin','refs/heads/main')
    require(git('rev-parse','FETCH_HEAD')==head,'HEAD moved during verification')
    if result['status']=='published':
        changed=set(git('diff','--name-only',head+'^',head).splitlines())
        require(bool(changed) and changed<=set(names),'unexpected published changes')
    listing=git('ls-tree','-r','FETCH_HEAD','--',DEST).splitlines()

    actual={l.split('\t',1)[1]:l.split()[2] for l in listing}
    expected={DEST+k:git_oid(v) for k,v in data.items()}
    require(actual==expected,'exported blobs or key set differ')
    verify_bytes(checkout,head,data)
    return dict(status='verified',stage=stage,commit=head,url='https://github.com/vertico-defi/btc-regime-moe/commit/'+head,
                verified_files=len(names),utc_verified=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()))
def attempt(stage,log):
    path=ROOT/'github_status.json'
    info=obj(path) if path.is_file() else {'verified':{}}
    for item in STAGES[:STAGES.index(stage)+1]:
        if item in info['verified']:
            continue
        for retry in range(2):
            try:
                result=publish(item)
                info['verified'][item]=result
                info.update(status='verified',stage=item,reason=None)
                write(path,info);log('github_verified',**result)
                break
            except Exception as exc:
                info.update(status='pending',stage=item,reason=str(exc)[:400])
                write(path,info);log('github_pending',stage=item,reason=info['reason'])
                if retry: return False
                time.sleep(3)
    return True

def final_audit():
    info=obj(ROOT/'github_status.json')
    require(info['status']=='verified' and set(info['verified'])==set(STAGES),'unverified stages')
    checkout=ROOT/'publication'/'checkout'
    def git(*args):return command(checkout,'git',*args)
    require(git('remote','get-url','origin')==URL and git('branch','--show-current')=='main','publication location')
    git('fetch','--no-tags','origin','refs/heads/main')
    remote=git('rev-parse','FETCH_HEAD')
    require(remote==git('ls-remote','--heads','origin','refs/heads/main').split()[0],'remote moved')
    prev=None
    for stage in STAGES:
        rec=info['verified'][stage]
        head=rec['commit']
        require(re.fullmatch('[a-f0-9]{40}',head) and git('merge-base',head,remote)==head,'remote ancestry')
        if prev:require(git('merge-base',prev,head)==prev,'milestone order')
        data=exports(stage)
        names=set(DEST+k for k in data)
        require(set(git('ls-tree','-r','--name-only',head,'--',DEST).splitlines())==names,'wrong scoped snapshot')
        changed=git('diff','--name-only',head+'^',head).splitlines()
        require(changed and set(changed)<=names,'unexpected changes')
        verify_bytes(checkout,head,data)
        prev=head
    require(set(git('ls-tree','-r','--name-only',remote,'--',DEST).splitlines())==names,'remote scope changed')
    verify_bytes(checkout,remote,data)
    return dict(info,remote_main=remote,branch='main',scope=DEST)
