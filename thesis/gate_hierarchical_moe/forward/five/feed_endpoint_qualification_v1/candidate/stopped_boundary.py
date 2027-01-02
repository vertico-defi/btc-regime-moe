"""One reviewed, clean v3 incident as an alternative to stopping a healthy predecessor."""
import io,json,os,re,sys,time,zlib
from pathlib import Path
from contextlib import closing
def evidence(rows,inv,unit,worker,uid):
    starts=[];errors=[];denials=[];boots=set();last=0
    for row in rows:
        at=int(row['__MONOTONIC_TIMESTAMP'])
        if at<last:return False
        last=at;boots.add(row.get('_BOOT_ID'));msg=row.get('MESSAGE','')
        if row.get('USER_UNIT')==unit and row.get('_COMM')=='systemd':
            if msg.startswith('Started '+unit):starts.append((row.get('USER_INVOCATION_ID'),at))
            if row.get('USER_INVOCATION_ID')==inv and msg==unit+': Start request repeated too quickly.':denials.append(at)
        if row.get('_SYSTEMD_USER_UNIT')==unit and row.get('_SYSTEMD_INVOCATION_ID')==inv and re.match(r'^\w*(Error|Exception):',msg):
            errors.append((row.get('_PID'),row.get('_UID'),msg,at))
    return (len(boots)==1 and None not in boots and starts and starts[-1][0]==inv and len(errors)==2
            and denials and starts[-1][1]<=errors[0][3]<=errors[1][3]<min(denials)
            and errors[0][:3]==(str(worker),str(uid),'RuntimeError: guard channel failed after clean accounting drain')
            and errors[1][1:3]==(str(uid),'RuntimeError: successor exited with a failure') and errors[1][0]!=str(worker))

def verify(u,state,rollback=False):
    import recover as r
    from lifecycle_readiness import Readiness
    import receiver
    c=u.c
    plan=u.read('proposal')
    inv=state['InvocationID']
    c.require(r.eligible(state) and (rollback or inv==plan.get('reviewed_paper_invocation')),'no reviewed stopped source')
    ck=u.first.snapshot()
    c.require(ck['flat'] and ck['session'][3]==ck['slot'] and ck['session'][5]==1,'source is not clean and flat')
    ready=Readiness();g=c.Grant(c.AUTH);g.allow('open_recovery')
    source=u.E if rollback else u.D
    p=json.loads((source/'release.json').read_bytes())
    frag=Path(state['FragmentPath'])
    c.require(frag==u.INST/c.UNIT and frag.resolve()==frag and c.sha(frag)==g.plan['supervisor_sha256']
              and g.amendment['release_sha256']==c.sha(source/'release.json') and
              c.sha(u.REC/'recover.py')==p['recovery'],'stopped source binding')
    r.validate_recovery(g,ready,ck['slot'])
    with closing(r.journal(c.STATE/'transition.sqlite3')) as db:
        child=json.loads(db.execute("select data from log where label like 'child:%' order by seq desc limit 1").fetchone()[0])
    c.require(c.sha(Path(child['receipt']))==child['digest'],'stopped writer identity')
    rows=r.read_log()
    if not rollback:c.require(evidence(rows,inv,c.UNIT,child['pid'],os.getuid()),'unrecognized stopped predecessor')
    index=receiver.Evidence(io.BytesIO((u.H/'diagnostics_deployment_20261231T102656Z/receipts/guard-diagnostics.jsonl').read_bytes()))
    matches=[x for x in index.uncontested().values() if x['invocation']==inv and x['actor']=='worker' and x['action']=='clean'
        and x['pid']==child['pid'] and x['start_ticks']==child['start_ticks'] and x['session']==ck['session'][0] and x['checkpoint']==ck['slot']]
    c.require(not index.conflict_keys() and len(matches)==1,'missing or contradictory stopped witness')
    if rollback:
        from chain import classify
        import importlib.util
        spec=importlib.util.spec_from_file_location('bound_candidate_recovery',u.REC/'recover.py')
        helper=importlib.util.module_from_spec(spec);sys.modules[spec.name]=helper;spec.loader.exec_module(helper)
        now=time.monotonic_ns()//1000
        incident=classify(rows,inv,now) or helper.repeat_failure(rows,inv,now)
        c.require(incident and incident['origin']==inv,'unclassified candidate stop; preserve for review')
        records=[x for x in index.uncontested().values() if x['invocation']==inv]
        c.require(helper.corroborate(incident,records,ck['session'][0])==ck['slot'],'candidate checkpoint mismatch')
    # Bind the same independently tested journal reconciliation used at the operator recovery.
    # Frozen evidence stays local. Import by explicit path to avoid same-named legacy helpers.
    import importlib.util
    audit_base=u.H/'recorder_repair_20270102'
    for name in ('observe','check_checkpoint'):
        source=audit_base/(name+'.py');c.require(c.sha(source)==plan['auditor'][name],'account auditor changed')
        spec=importlib.util.spec_from_file_location(name,source)
        module=importlib.util.module_from_spec(spec);sys.modules[name]=module;spec.loader.exec_module(module)
    audit=module.audit()
    c.require(audit['checkpoint']==ck['slot'] and audit['enrollment']==ck['cohort'],'stopped reconciliation differs')
    from five_pilot_plan import evaluate
    budget=evaluate()
    return g,dict(invocation=inv,parameter_manifest=c.digest(g.plan['frozen_parameters']),frames=[{'t0':ck['cohort']['five']['t0']}],
                  free_bytes=budget['free_bytes'],required_bytes=budget['required_free_bytes'],stopped=ck)
