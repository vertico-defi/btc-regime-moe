"""Prepare and test an inactive review tree. No grant acquisition, unit dispatch or live selector."""
from pathlib import Path
import hashlib,importlib.util,json,os,shutil,sys,tempfile,time
from unittest.mock import patch

D=Path(__file__).resolve().parent
PRIVATE=D/'private'
NAMES=('successor.py','cold_start.py','cutover.py','observed_loop.py','telemetry.py','receiver.py')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def validate_adapter(module,review):
    # Synthetic cached source addendum. Never open a host grant or call a credential provider.
    import copy
    from contextlib import ExitStack
    with tempfile.TemporaryDirectory() as td, ExitStack() as stack:
        state=Path(td)
        marker=state/'guard-diagnostics-active.cred';marker.write_bytes(b'local-fixture');marker.chmod(0o600)
        stack.enter_context(patch.object(module,'STATE',state))
        stack.enter_context(patch.object(module,'HERE',review))
        hashes={n:sha(review/n) for n in NAMES}
        old={str(review/n):'baseline' for n in NAMES[:3]}
        old['unrelated']='bound'
        current={**old,**{str(review/n):hashes[n] for n in NAMES[:3]}}
        sources=stack.enter_context(patch.object(module,'sources',return_value=current))
        g=module.Grant.__new__(module.Grant);g.fixture=False;g.envelope=b'disposable';g.read=lambda:g.envelope
        now=int(time.time())
        g.plan=dict(actions=['supervise','launch'],issued=now-20,switch_until=now+20,operate_until=now+300,
                    rollback_until=now+100,sources=old)
        g.fingerprint=module.digest(g.plan);g.amendment_envelope=marker.read_bytes()
        good=dict(purpose='approved-diagnostics-enrolled-recovery',uid=os.getuid(),issued=now-5,
                  operate_until=now+100,predecessor=g.fingerprint,files=hashes)
        g.amendment=good;assert g.allow('supervise')
        for change in ('unrelated','component','extra_file','predecessor','expired','launch'):
            g.amendment=copy.deepcopy(good);sources.return_value=current
            if change=='unrelated':sources.return_value={**current,'unrelated':'different'}
            if change=='component':g.amendment['files']['observed_loop.py']='unexpected'
            if change=='extra_file':g.amendment['files']['another.py']='unexpected'
            if change=='predecessor':g.amendment['predecessor']='other'
            if change=='expired':g.amendment['operate_until']=now-1
            try:g.allow('launch' if change=='launch' else 'supervise')
            except RuntimeError:pass
            else:raise AssertionError(change+' should be denied')
        return 6

def main(base):
    from contextlib import ExitStack
    sys.path[:0]=[str(base/'amendment'),str(base/'host')]
    import release_pair
    assert sha(Path(release_pair.__file__))=='ffbbcf7c58d18a55db007c013052208494947eb11a59b8041bbe7138c8e5bf03'
    assert sha(base/'recovery/recover.py')=='de03227c76565a20ca7434932209d8b68cf70a88ee8ea4f224fb60f5533cf11f'
    before=release_pair.fingerprint(base/'host')
    assert before=='f467a83d6a2b40c16f1a4b6829373483082eb1a8a87febeb5d1b0ac761eff12a'
    template=base/'amendment/staged/cutover.py'
    assert sha(template)=='5708f56cfc6b012d3c279706fa20e4cfb3725ca66f7aa77a6c40f11105b9c0cb'
    text=template.read_text()
    old="('successor.py','cold_start.py','cutover.py','guarded_loop.py','shadow_swap.py','veto.py')"
    assert text.count(old)==1
    text=text.replace(old,repr(NAMES)).replace('bounded-swap-active','guard-diagnostics-active').replace('approved-enrolled-recovery','approved-diagnostics-enrolled-recovery')
    assert 'bounded-swap-active' not in text and 'shadow_swap' not in text
    review=PRIVATE/'review-host';inputs=PRIVATE/'review-inputs'
    inputs.mkdir(mode=0o700)
    for n in NAMES:
        if n=='cutover.py':(inputs/n).write_text(text)
        else:shutil.copyfile((D if n=='receiver.py' else PRIVATE/'release')/n,inputs/n)
    # The existing release preparation implementation enforces exact predecessor and copy fingerprints.
    with patch.object(release_pair,'FILES',NAMES):oldtree,newtree=release_pair.prepare(base/'host',inputs,review)
    assert oldtree==before and all(sha(review/n)==sha(inputs/n) for n in NAMES)
    spec=importlib.util.spec_from_file_location('fixture_checked_binding',review/'cutover.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    rejected=validate_adapter(module,review)
    # Exercise reversible exchange of two other disposable copies, never the active host or staged review tree.
    with tempfile.TemporaryDirectory() as tmp:
        left=Path(tmp)/'left';right=Path(tmp)/'right'
        shutil.copytree(base/'host',left);shutil.copytree(review,right)
        release_pair.select_release(left,right,newtree,oldtree)
        release_pair.select_release(left,right,oldtree,newtree)
    return dict(predecessor_tree=oldtree,review_tree=newtree,files={n:sha(review/n) for n in NAMES},
                unchanged_recovery=sha(base/'recovery/recover.py'),rejected_binding_cases=rejected,disposable_exchange_and_restore=True)
if __name__=='__main__':print(json.dumps(main(Path(sys.argv[1]).resolve()),indent=2))
