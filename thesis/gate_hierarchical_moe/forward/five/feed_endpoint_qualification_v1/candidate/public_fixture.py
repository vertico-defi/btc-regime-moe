"""One disposable flat paper service attached read-only to the existing public recorder."""
import json,os,sqlite3,sys,time,uuid
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE));import rehearsal as r
sys.path.append(str(HERE.parent/'feed_eligibility_45'));from collect45 import guard,PRIVATE
def run():
    guard();pdir=r.BASE/'rehearsals'/('gate-five-test-'+uuid.uuid4().hex)
    pdir.mkdir(mode=0o700);p=r.fixture.layout(pdir);r.prepare(p)
    before=r.state(p)
    assert all(not a['position'] and not a['pending_side'] and not a['pending_reason'] for a in before['accounts'].values())
    end=json.loads((PRIVATE/'window.json').read_bytes())['end']
    (pdir/'public-read-only.json').write_text(json.dumps({'end':end,'scope':'entry veto every slot'}))
    unit=r.launch(p,'bounded')
    with (PRIVATE/('public-fixture-'+pdir.name+'.json')).open('x') as out:json.dump(dict(folder=str(p.folder),unit=unit,first_checkpoint=before['slot']),out)
    try:
        r.wait(lambda:r.state(p)['slot']>before['slot'],60)
        while time.time_ns()//1000000+300<end:
            if r.show(unit)['ActiveState']!='active':raise RuntimeError('disposable worker interrupted')
            guard();time.sleep(min(5,max(0,end/1000-time.time()-.3)))
    finally:r.ctl('stop',unit)
    state=r.state(p)
    assert state['cohort']==before['cohort'] and state['session'][-1]==1 and all(
            a['cash']==before['accounts'][k]['cash'] and not a['position'] and not a['pending_side'] for k,a in state['accounts'].items())
    (PRIVATE/('public-fixture-finished-'+pdir.name+'.json')).write_text(json.dumps(dict(clean=True,preserved=True,last=state['slot'],decisions=state['decisions']-before['decisions'])))
if __name__=='__main__':os.umask(0o077);run()
