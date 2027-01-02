"""One graceful, authenticated switch of capture and paper code on the existing journals."""
import fcntl,hashlib,importlib.util,json,os,sqlite3,subprocess,sys,time
from pathlib import Path
from contextlib import closing
E=Path(__file__).resolve().parent
H=E.parent
D=H/'operations_20270101_v3'
STORE=H/'operations_20270101/state'
sys.path.insert(0,str(H/'operations_20270101'))
import deploy as first
from release_pair import fingerprint,select_release
c=first.c;s=first.s
LIVE=H/'host';CAND=E/'candidate-host'
REC=H/'recovery'
UNIT='gate-five-capture.service';HELP='gate-five-recovery.service'
INST=Path.home()/'.config/systemd/user'
CRED=c.STATE/'five-continuity-endpoint-v1.cred'
CAPFILES=first.CAPFILES
NAME='gate-five-endpoint-ops-v1'
HNAME='gate-five-endpoint-capture-recovery'
HOOK='gate-five-capture-recover.service'
AUX='gate-five-feature-forecasts.service'
def auxiliary_bindings():
    scientific=H.parents[1]/'experiments'
    paths=[E/n for n in ('auxiliary.py','forecast_policies.py',AUX)]
    paths.extend(H/'eligibility24_20261231'/n for n in ('common.py','scorer.py','compact.py','endpoint.py'))
    paths.append(H/'eligibility_review/compare.py')
    paths.append(scientific/'gate_moe_forward_five/src/five_models.py')
    paths.extend(scientific/'gate_moe_forward_expanded/src'/n for n in ('features.py','features4a.py','signals6a.py','regime.py','frozen.py','experts.py','economic.py','thin_path.py'))
    return {str(path):c.sha(path) for path in paths}

def save(name,doc):c.create(E/(name+'.json'),c.canonical(doc))
def read(name):return json.loads((E/(name+'.json')).read_bytes())
def encrypt(name,doc,path):
    raw=c.canonical(doc)
    blob=subprocess.check_output(['systemd-creds','--user','--with-key=host','--name='+name,'--not-after=@'+str(doc['operate_until'] if 'operate_until' in doc else doc['until']),'encrypt','-','-'],input=raw)
    c.require(subprocess.check_output(['systemd-creds','--user','--name='+name,'decrypt','-','-'],input=blob)==raw,'credential roundtrip')
    c.create(path,blob)
def active_production(rollback=False):
    spec=importlib.util.spec_from_file_location('bound_live_health',E/'live_health.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module.production(c,s.pp.Readiness,s.pp.recover,rollback)
def prior_production(rollback=False):
    state=c.show(c.UNIT)
    if state['ActiveState']=='failed':
        spec=importlib.util.spec_from_file_location('bound_stopped_source',E/'stopped_boundary.py')
        module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        return module.verify(sys.modules[__name__],state,rollback)
    return active_production(rollback)
def prior_capture(source,h):
    if source==D:
        capture_ready(source)
        return
    # Rollback may be necessary during a prolonged public feed gap. Verify a live
    # exclusive recorder and advancing committed slots without using a stale price.
    st=c.show(UNIT)
    if st['ActiveState']=='failed':
        spec=importlib.util.spec_from_file_location('bound_capture_recovery',E/'recover_capture.py')
        helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)
        helper.authority()
        state=helper.show(UNIT);inv=state['InvocationID']
        raw=subprocess.check_output(['journalctl','--user','-b','_SYSTEMD_INVOCATION_ID='+inv,'-n','33','-o','json','--no-pager'],text=True,timeout=10)
        rows=list(map(json.loads,raw.splitlines()))
        c.require(len(rows)<33,'unverified recorder failure volume')
        boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip().replace('-','')
        helper.incident(state,rows,boot,time.monotonic_ns()//1000)
        with helper.preflight():pass
        return
    from continuity import Captures
    reader=Captures()
    try:
        reader.owner()
        a=reader.db.execute('select max(t) from frame').fetchone()[0]
        time.sleep(.25)
        b=reader.db.execute('select max(t) from frame').fetchone()[0]
        c.require(a<b and 0<=time.time()*1000-b<500,'recorder persistence unavailable')
    finally:reader.db.close()
APPROVAL_NAME='gate-five-endpoint-switch-v1'
def acknowledge(digest):
    c.require(digest==c.sha(E/'proposal.json'),'reviewed proposal digest differs')
    c.require(read('qualified').get('deployment_eligible') is True,'prospective qualification does not support a live switch')
    now=int(time.time())
    encrypt(APPROVAL_NAME,dict(uid=os.getuid(),scope='one integrated reliability switch with guarded rollback',
            issued=now,until=now+4*3600,proposal_sha256=digest),E/'approval.cred')
def approved():
    proposal=json.loads((E/'proposal.json').read_bytes())
    c.require(read('qualified').get('deployment_eligible') is True,'prospective qualification does not support a live switch')
    approval=json.loads(subprocess.check_output(['systemd-creds','--user','--name='+APPROVAL_NAME,'decrypt',str(E/'approval.cred'),'-'],timeout=5))
    c.require(approval['uid']==os.getuid() and approval.get('proposal_sha256')==c.sha(E/'proposal.json') and
              approval.get('scope')=='one integrated reliability switch with guarded rollback' and
              approval['issued']<=time.time()<=approval['until'] and
              approval['until']-approval['issued']<=4*3600,'explicit current proposal approval required')
    c.require(c.sha(D/'release.json')==proposal['predecessor'] and
              all(c.sha(E/n)==digest for n,digest in proposal['files'].items()) and
              set((fingerprint(LIVE),fingerprint(CAND)))=={proposal['host_before'],proposal['host_after']},
              'proposal sources changed')
    return approval
def seal():
    approval=approved()
    prior=json.loads((D/'release.json').read_bytes());g,h=prior_production();s.ctl.jobs(c);s.ctl.receiver(c)
    c.require(g.amendment['release_sha256']==c.sha(D/'release.json') and
              h['parameter_manifest']==prior['frozen'] and h['free_bytes']>h['required_bytes']+s.DB.stat().st_size+896*2**20,'frozen or capacity binding')
    c.require((E/'qualified.json').is_file() and read('qualified')['status']=='passed' and read('qualified').get('deployment_eligible') is True,'qualification required')
    c.require(c.sha(REC/'chain.py')==c.sha(E/'chain.py') and c.sha(REC/'recover.py')==prior['recovery'] and
              c.sha(INST/HELP)==c.sha(REC/HELP)==c.sha(D/HELP) and c.sha(INST/UNIT)==c.sha(D/UNIT),'previous adapters changed')
    now=int(time.time())
    p=dict(version='exact-endpoints-l1-v1',before=fingerprint(LIVE),after=fingerprint(CAND),frozen=h['parameter_manifest'],
           grant=g.fingerprint,predecessor=c.sha(D/'release.json'),generation=c.sha(c.ROOT/'production/generation.json'),
           files={n:c.sha(CAND/n) for n in (*first.HFILES,'endpoint_clock.py')},capture={str(E/n):c.sha(E/n) for n in CAPFILES},
           recovery=c.sha(E/'recover.next.py'),chain=c.sha(E/'chain.py'),helper=c.sha(E/'recover_capture.py'),helper_unit=c.sha(E/HELP),
           old_helper=c.sha(D/HELP),enrollment=h['frames'][-1]['t0'],source_invocation=h['invocation'],qual=c.sha(E/'qualified.json'),
           issued=now,switch_until=min(now+3600,approval['until']-3600),rollback_until=approval['until'],operate_until=prior['operate_until'])
    p['proposal']=c.sha(E/'proposal.json')
    p['prior_stopped']=bool(h.get('stopped'))
    p['hook_unit']=c.sha(E/HOOK)
    p['aux_unit']=c.sha(E/AUX);p['auxiliary']=auxiliary_bindings()
    c.require(not os.path.lexists(INST/AUX) and p['auxiliary']==read('proposal')['auxiliary'],'foreign auxiliary unit or changed bindings')
    p['timer']=c.sha(INST/'gate-five-recovery.timer')
    c.require(p['switch_until']>now and p['timer']==c.sha(REC/'gate-five-recovery.timer') and not (INST/HOOK).exists(),'deployment timing or timer differs')
    save('release',p)
    body=dict(purpose='approved-endpoint-reliability-enrolled-recovery',uid=os.getuid(),issued=now,operate_until=p['operate_until'],
              files=p['files'],capture_files=p['capture'],predecessor=g.fingerprint,generation=p['generation'],
              release_sha256=c.sha(E/'release.json'),frozen=p['frozen'])
    encrypt(NAME,body,CRED)
    files={str(E/n):c.sha(E/n) for n in ('recover_capture.py',*CAPFILES,HOOK,HELP)}
    files.update({str(INST/n):c.sha(E/n) for n in (UNIT,HOOK,HELP)})
    files[str(INST/'gate-five-recovery.timer')]=p['timer']
    encrypt(HNAME,dict(scope='known recorder transient only',uid=os.getuid(),issued=now,until=p['operate_until'],
                       files=files,release=body['release_sha256']),E/'capture-recovery.cred')
    print('Release sealed',body['release_sha256'],flush=True)
def sealed():
    approved()
    p=read('release')
    c.require(p['proposal']==c.sha(E/'proposal.json') and p['hook_unit']==c.sha(E/HOOK) and p['timer']==c.sha(INST/'gate-five-recovery.timer'),'proposal or unit bindings')
    body=json.loads(subprocess.check_output(['systemd-creds','--user','--name='+NAME,'decrypt',str(CRED),'-']))
    c.require(body['release_sha256']==c.sha(E/'release.json') and body['uid']==os.getuid() and body['predecessor']==p['grant'] and
              body['files']==p['files'] and body['capture_files']==p['capture'] and body['generation']==p['generation'] and
              c.sha(E/'qualified.json')==p['qual'] and c.sha(D/'release.json')==p['predecessor'],'release authorization')
    for path,digest in p['capture'].items():c.require(Path(path).resolve()==Path(path) and c.sha(Path(path))==digest,'capture changed')
    c.require(all(c.sha(E/n)==p[key] for n,key in (('recover.next.py','recovery'),('chain.py','chain'),('recover_capture.py','helper'),(HELP,'helper_unit'))),'adapter changed')
    c.require(p['auxiliary']==read('proposal')['auxiliary']==auxiliary_bindings(),'forecast source binding changed')
    return p
def capture_ready(source,after=0):
    # Load by immutable location. Owner verification uses the running generation's
    # installed unit, PID, held lock, open database descriptor and command line.
    end=time.monotonic()+70
    while time.monotonic()<end:
        st=c.show(UNIT)
        if st['ActiveState']=='active' and c.sha(Path(st['FragmentPath']))==c.sha(source/UNIT):
            db=STORE/'capture.sqlite3'
            with closing(sqlite3.connect(db.as_uri()+'?mode=ro',uri=True)) as cx:
                t,raw=cx.execute('select t,quote from frame order by t desc limit 1').fetchone()
            if t>after and raw and 0<=time.time_ns()//1000000-t<300 and 0<=time.time_ns()//1000000-json.loads(raw)['exchange_ms']<2000:
                pid=int(st['MainPID'])
                argv=Path('/proc',str(pid),'cmdline').read_bytes().split(b'\0')[:-1]
                import service_identity as si
                c.require(any(os.path.samestat(db.stat(),fd.stat()) for fd in Path('/proc',str(pid),'fd').iterdir() if fd.exists()),'recorder database descriptor')
                c.require(argv==[os.fsencode(z) for z in (c.PY,'-I','-B',source/'capture.py')] and
                          si.owner_is_held(STORE/'capture.lock',pid) and si.proc_identity(pid)['cwd']==str(source),'recorder custody')
                return (t,pid,st['InvocationID'])
        time.sleep(.15)
    raise RuntimeError('fresh public capture did not resume')
def config(p,forward):
    root=E if forward else D
    c.require(c.sha(REC/'chain.py')==p['chain'],'unexpected recovery chain')
    c.require(c.sha(REC/'recover.py') in {c.sha(E/'recover.next.py'),c.sha(D/'recover.next.py')},'unrecognized paper helper')
    if forward:
        if not (INST/AUX).exists():c.create(INST/AUX,(E/AUX).read_bytes())
        c.require((INST/AUX).resolve()==INST/AUX and c.sha(INST/AUX)==p['aux_unit'],'unexpected forecast unit')
        if not (INST/HOOK).exists():c.create(INST/HOOK,(E/HOOK).read_bytes())
        c.require((INST/HOOK).resolve()==INST/HOOK and c.sha(INST/HOOK)==p['hook_unit'],'unexpected companion')
    first.write_code(REC/'recover.py',root/'recover.next.py')
    for target,src in ((REC/HELP,root/HELP),(INST/HELP,root/HELP),(INST/UNIT,root/UNIT)):
        allowed={c.sha(E/src.name),c.sha(D/src.name)}
        c.require(target.resolve()==target and c.sha(target) in allowed,'unrecognized unit')
        first.write_code(target,src)
    select_release(LIVE,CAND,p['after'] if forward else p['before'],p['before'] if forward else p['after'])
    if not forward and (INST/HOOK).exists():
        c.require((INST/HOOK).resolve()==INST/HOOK and c.sha(INST/HOOK)==p['hook_unit']
                  and c.show(HOOK)['ActiveState'] in ('inactive','failed'),'unsafe companion rollback')
        (INST/HOOK).unlink()
    if not forward and os.path.lexists(INST/AUX):
        c.require((INST/AUX).resolve()==INST/AUX and c.sha(INST/AUX)==p['aux_unit'] and
                  c.show(AUX)['ActiveState'] in ('inactive','failed'),'unsafe auxiliary rollback')
        (INST/AUX).unlink()
    c.ctl('daemon-reload')
def stop_capture():
    if os.path.lexists(INST/AUX):
        c.require((INST/AUX).resolve()==INST/AUX and c.sha(INST/AUX)==c.sha(E/AUX),'unexpected forecast service')
        c.ctl('--job-mode=fail','stop',AUX)
        aux=c.show(AUX)
        c.require(aux['MainPID']=='0' and not aux['Job'],'forecast service still running')
    c.ctl('--job-mode=fail','stop',UNIT)
    state=c.show(UNIT)
    c.require(state['MainPID']=='0' and not state['Job'] and (state['ActiveState']=='inactive' or (state['ActiveState']=='failed' and state['Result'] in ('start-limit-hit','exit-code'))),'recorder stop unconfirmed')
    with (STORE/'capture.lock').open('rb') as f:
        fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        db=STORE/'capture.sqlite3'
        with closing(sqlite3.connect(db.as_uri()+'?mode=ro',uri=True)) as cx:
            c.require(cx.execute('pragma quick_check').fetchall()==[('ok',)],'capture journal integrity')
            return cx.execute('select max(t) from frame').fetchone()[0]
def native_room(unit,seconds,burst,slots=1):
    raw=subprocess.check_output(['journalctl','--user','-b','-u',unit,'-o','json','--no-pager'],text=True,timeout=10)
    times=[int(r['__MONOTONIC_TIMESTAMP'])/1e6 for r in map(json.loads,raw.splitlines()) if
           r.get('_COMM')=='systemd' and r.get('USER_UNIT')==unit and r['MESSAGE'].startswith('Started '+unit)]
    available=burst-sum(time.monotonic()<=t+seconds+2 for t in times)
    return available>=slots

def switch(forward):
    p=sealed()
    if forward:
        c.require(native_room(c.UNIT,3600,3,2) and native_room(UNIT,600,3,2),'insufficient native start allowance for switch and rollback')
        c.require(int(time.time())<p['switch_until'] and (fingerprint(LIVE),fingerprint(CAND))==(p['before'],p['after']),'release selection or expiry')
    else:c.require(time.time()<p['rollback_until'] and fingerprint(LIVE)==p['after'],'rollback window or release differs')
    g,h=prior_production(rollback=not forward);s.ctl.jobs(c);s.ctl.receiver(c)
    c.require(g.fingerprint==p['grant'] and g.amendment['release_sha256']==(p['predecessor'] if forward else c.sha(E/'release.json')) and
              h['parameter_manifest']==p['frozen'] and h['frames'][-1]['t0']==p['enrollment'] and
              h['free_bytes']>h['required_bytes']+s.DB.stat().st_size+896*2**20,'production prerequisites')
    if forward:c.require(h['invocation']==p['source_invocation'] and bool(h.get('stopped'))==p['prior_stopped'],'paper lifecycle changed after sealing')
    source=D if forward else E
    prior_capture(source,h)
    before=h.get('stopped')
    if before is not None:
        c.require(s.stopped() and c.show(c.UNIT)['InvocationID']==h['invocation'],'stopped source changed')
        save('stopped-intent' if forward else 'rollback-stopped-intent',dict(utc_ns=time.time_ns(),invocation=h['invocation'],slot=before['slot']))
    while h.get('stopped') is None:
        c.require(time.time()<(p['switch_until'] if forward else p['rollback_until']),'switch window expired')
        state=c.show(c.UNIT)
        c.require(state['InvocationID']==h['invocation'] and state['ActiveState']=='active','paper incarnation changed')
        if 2<time.time()%60<36:
            before=first.snapshot()
            if before['flat'] and not before['session'][4] and 0<=time.time()*1000-before['slot']<2000:
                if native_room(c.UNIT,3600,3,2 if forward else 1) and native_room(UNIT,600,3,2 if forward else 1):
                    prior_capture(source,h)
                    confirm=first.snapshot()
                    if confirm['flat'] and confirm['session'][0]==before['session'][0] and 2<time.time()%60<36:
                        before=confirm
                        save('stop-intent' if forward else 'rollback-intent',dict(utc_ns=time.time_ns(),invocation=h['invocation']))
                        c.ctl('--job-mode=fail','--no-block','stop',c.UNIT);s.wait_stop()
                        break
        time.sleep(1)
    interrupted_capture=False
    verified_cut=None
    try:
        with s.leases():
            cut=first.snapshot()
            if h.get('stopped') is not None:c.require(c.show(c.UNIT)['InvocationID']==h['invocation'] and cut==before,'stopped checkpoint changed')
            c.require(cut['session'][0]==before['session'][0] and cut['flat'] and cut['session'][5]==1 and
                      cut['session'][3]==cut['slot'] and cut['cohort']==before['cohort'] and cut['plan']==before['plan'],'unsafe stopped boundary')
            for k,acct in cut['accounts'].items():
                c.require(all(v==before['accounts'][k][n] for n,v in acct.items() if n!='last_ms'),'account changed during stop')
            verified_cut=cut
            if forward:
                backup=E/'paper-boundary.sqlite3';c.require(not backup.exists(),'prior backup')
                with closing(sqlite3.connect(s.DB.as_uri()+'?mode=ro',uri=True)) as src,closing(sqlite3.connect(backup)) as dst:
                    src.backup(dst,pages=128,progress=lambda *_:time.sleep(.002))
                    c.require(dst.execute('pragma integrity_check').fetchall()==[('ok',)] and s.prices(dst)==cut,'closed copy differs')
                save('boundary',dict(cut=cut,copy_sha256=c.sha(backup)))
            s.ctl.jobs(c);s.ctl.receiver(c)
            c.require(time.time()<(p['switch_until'] if forward else p['rollback_until']),'switch window expired at stopped checkpoint')
            interrupted_capture=True
            end_capture=stop_capture()
            config(p,forward)
            c.ctl('--job-mode=fail','start',UNIT)
            t,pid,inv=capture_ready(E if forward else D,end_capture)
            c.require(first.snapshot()==cut,'stopped accounting journal changed')
            save('effective-release' if forward else 'rollback',dict(utc_ns=time.time_ns(),recorder_version='4' if forward else '3',prior_checkpoint=cut['slot'],
                        capture_slot=t,capture_pid=pid,capture_invocation=inv,version=p['version']))
        if forward or not p['prior_stopped']:
            c.ctl('--job-mode=fail','start',c.UNIT)
            print('Enrolled service normal start, closed boundary',cut['slot'],flush=True)
        else:
            save('restored-stopped-paper',dict(slot=cut['slot'],utc_ns=time.time_ns()))
    except BaseException:
        # Never roll a database back to its backup. Disambiguate ownership first.
        if forward and interrupted_capture and s.stopped() and time.time()<p['rollback_until']:
            with s.leases():
                c.require(first.snapshot()==cut and not os.path.lexists(STORE/'capture-v4-fatal.json'),'uncertain stopped state or recorder fatal latch')
                c.require(cut['flat'] and cut['session'][5]==1 and cut['slot']==cut['session'][3],'unsafe rollback')
                stop_capture();config(p,False);c.ctl('--job-mode=fail','start',UNIT);capture_ready(D)
                save('rollback-after-failed-switch',dict(utc_ns=time.time_ns(),slot=cut['slot']))
            if not p['prior_stopped']:c.ctl('--job-mode=fail','start',c.UNIT)
        elif (forward and not interrupted_capture and not p['prior_stopped'] and verified_cut is not None
              and s.stopped() and time.time()<p['rollback_until']):
            with s.leases():
                c.require(first.snapshot()==verified_cut and fingerprint(LIVE)==p['before'] and
                          c.sha(REC/'recover.py')==c.sha(D/'recover.next.py') and c.sha(INST/UNIT)==c.sha(D/UNIT),
                          'previous release or closed checkpoint changed')
                s.ctl.jobs(c);s.ctl.receiver(c);capture_ready(D)
                save('rollback-before-recorder-switch',dict(utc_ns=time.time_ns(),slot=verified_cut['slot']))
            c.ctl('--job-mode=fail','start',c.UNIT)
        raise
if __name__=='__main__':
    os.umask(0o077);c.require(Path(sys.executable)==c.PY and sys.flags.isolated and sys.dont_write_bytecode,'pinned interpreter')
    {'approve':lambda:acknowledge(sys.argv[2]),'seal':seal,'apply':lambda:switch(True),'rollback':lambda:switch(False)}[sys.argv[1]]()
