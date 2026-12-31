"""One guarded offline qualification or explicitly approved UTC public comparison."""
import argparse,fcntl,hashlib,json,os,signal,subprocess,sys,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import HERE,BASE,PRIOR,ROOT,PUB,REFERENCE,MIB,allocated,paths,require,sha,write_new
paths()
from host_health import Health,Watch
from five_pilot_plan import evaluate
PUBLIC_START=1798761600000
PUBLIC_CAP=640*MIB
QUAL_CAP=256*MIB
def validate_plan(digest,grant):
    plan=HERE/'proposal.json'
    require(sha(plan)==digest and len(digest)==64,'wrong proposal digest')
    doc=json.loads(plan.read_bytes())
    require(all((HERE/n).parent==HERE and sha(HERE/n)==h for n,h in doc['sources'].items()),'source binding')
    require(doc['public_start_ms']==PUBLIC_START and doc['separate_budget_bytes']==PUBLIC_CAP,'plan limits')
    require(grant.resolve()==HERE/'private/live-approval.json' and not grant.is_symlink() and (grant.stat().st_mode&0o077)==0,'private approval must be owner-only')
    consent=json.loads(grant.read_bytes())
    require(consent==dict(plan_sha256=digest,action='one 24-hour public-input forecast comparison',utc_start_ms=PUBLIC_START,attempts=1),'authorization scope')
    now=time.time_ns()//1000000
    require(PUBLIC_START-90000<=now<=PUBLIC_START-30000,'outside protected launch window')
    return doc
def auth():
    src=BASE/'publication-checkout';prefix=PUB+'public_input_shadow_v1/'
    def published(commit,path):return subprocess.check_output(['git','-C',str(src),'show',commit+':'+path])
    require(published(REFERENCE,prefix+'ELIGIBILITY_PROPOSAL.md')==(PRIOR/'private/public-review/ELIGIBILITY_PROPOSAL.md').read_bytes(),'accepted proposal identity')
    require(published(REFERENCE,prefix+'review_trial.py')==(PRIOR/'private/public-review/review_trial.py').read_bytes(),'accepted independent fill-ledger reviewer')
    manifest=json.loads((PRIOR/'shadow-proposal.json').read_bytes())
    require(sha(PRIOR/'shadow-proposal.json')=='65906145126b80d96fddf7d9561a6db029f9a9b28bb793ebd9bdbccc813d598f','recorder proposal')
    require(all(sha(PRIOR/n)==h for n,h in manifest['bound_files'].items()),'qualified recorder binding')
    require((BASE/'eligibility_review/compare.py').read_bytes()==published(REFERENCE,PUB+'feature_eligibility_review_v1/compare.py'),'frozen endpoint reconstruction')
    subprocess.run([sys.executable,'-IB',str(PRIOR/'authenticate.py')],check=True)
class CombinedHealth(Health):
    def __init__(self,minimum,public):
        super().__init__(ROOT,minimum);self.public=public;self.base_missed=None
    def read(self):
        r=super().read()
        if self.base_missed is None:self.base_missed=r['production_missed']
        if r['production_missed']!=self.base_missed:r['alerts'].append('production_missed')
        # The previous workspace keeps its existing allowance in both modes.
        old=allocated(PRIOR);now=allocated(HERE)
        live=HERE/'private/public'
        public_bytes=(allocated(live) if live.exists() else 0)+sum(p.stat().st_blocks*512 for p in (HERE/'private').glob('public*-health-*.jsonl'))
        if public_bytes and not self.public:r['alerts'].append('unexpected_public_workspace')
        if old+now-public_bytes>QUAL_CAP:r['alerts'].append('qualification_workspace_budget')
        if public_bytes>PUBLIC_CAP:r['alerts'].append('separate_public_budget')
        r.update(combined_qualification_bytes=old+now-public_bytes,public_bytes=public_bytes)
        return r
def protected(cmd,label,public=False):
    ev=evaluate();require(all(ev['checks'].values()) and ev['reserve_bytes']>=20*1024**3,'host prerequisites')
    minimum=max(32914573422,ev['required_free_bytes'])+QUAL_CAP+(PUBLIC_CAP if public else 0)
    h=CombinedHealth(minimum,public)
    watch=Watch(h,HERE/'private'/f'{label}-health-{time.time_ns()}.jsonl')
    try:
        env=dict(os.environ,FORECAST24_GUARDED='1',FORECAST24_PARENT=str(os.getpid()))
        with subprocess.Popen(cmd,env=env,start_new_session=True) as child:
            try:
                while child.poll() is None:
                    watch.check()
                    if public and label!='prefix':require(time.time_ns()//1000000<PUBLIC_START+86400000+1800000,'public experiment custody deadline')
                    time.sleep(.12)
                require(child.returncode==0,label+' failed with '+str(child.returncode));watch.check()
            except BaseException:
                # A dead leader may still have members in the session we created.
                try:os.killpg(child.pid,signal.SIGTERM)
                except ProcessLookupError:pass
                raise
    finally:watch.close()
def main():
    os.umask(0o077)
    ap=argparse.ArgumentParser();ap.add_argument('mode',choices=('qualify','public','audit-prefix'))
    ap.add_argument('--plan-sha256');ap.add_argument('--approval',type=Path);args=ap.parse_args()
    from verify import settings
    settings()
    with (HERE/'private/experiment.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        public=args.mode=='public'
        if public:
            require(args.approval is not None,'independent approval missing')
            validate_plan(args.plan_sha256,args.approval)
            require(not (HERE/'private/public').exists() and not (HERE/'private/launch-consumed.json').exists(),'public attempt already consumed')
        if args.mode=='audit-prefix':
            protected([sys.executable,'-IB',str(HERE/'analysis.py'),'prefix',str(HERE/'private/public')],'prefix',public=(HERE/'private/public').exists());return
        auth()
        if public:
            protected([sys.executable,'-IB',str(PRIOR/'production.py')],'public-preflight',True)
            validate_plan(args.plan_sha256,args.approval)
            write_new(HERE/'private/launch-consumed.json',dict(plan=args.plan_sha256,utc_ns=time.time_ns()))
            protected([sys.executable,'-IB',str(HERE/'runtime.py'),'public',str(HERE/'private/public'),'864000',str(PUBLIC_START)],'public',True)
            protected([sys.executable,'-IB',str(HERE/'analysis.py'),'full',str(HERE/'private/public')],'public-audit',True)
            protected([sys.executable,'-IB',str(PRIOR/'production.py')],'public-post',True)
        else:
            protected([sys.executable,'-IB',str(HERE/'qualify.py')],'qualification')
if __name__=='__main__':main()
