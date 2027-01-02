"""Verify one current incarnation, the closed boundary, accounting and live decisions."""
import json,sys,time,subprocess,zlib
from pathlib import Path
from contextlib import closing
from decimal import Decimal
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D));import upgrade
sys.path.insert(0,str(upgrade.H/'operations_20270101'));import deploy as dep
from status import report,view
s=dep.s;c=dep.c
def verify(accept=False):
    plan=upgrade.sealed();gr,h=upgrade.active_production();r=report(current_policy=True)
    c.require(gr.fingerprint==plan['grant'] and gr.amendment['release_sha256']==c.sha(D/'release.json') and
              h['parameter_manifest']==plan['frozen'] and h['frames'][-1]['session']==r['session'] and not r['closed'],'live release or session mismatch')
    receiver=s.ctl.receiver(c);writer=h['worker']
    prior=upgrade.read('boundary')['cut']
    capdb=upgrade.STORE/'capture.sqlite3'
    with closing(view(s.DB)) as db:
        chain=db.execute('select id,previous_checkpoint,first_slot,final_checkpoint,clean from sessions where rowid>(select rowid from sessions where id=?) order by rowid',(prior['session'][0],)).fetchall()
        edge=prior['slot']
        for session,previous,first,end,clean in chain:
            c.require(previous==edge and first>edge,'recovery boundary')
            edge=end
        c.require(chain and chain[-1][0]==r['session'] and r['enrollment']==prior['cohort'],'cohort continuity')
        db.execute('attach database ? as capt',(capdb.as_uri()+'?mode=ro',))
        event_prices=0
        for k,a in prior['accounts'].items():
            cash=a['cash'];trades=a['trades'];open_trade=None;fills=0
            for timestamp,blob,bid,ask,x,recv in db.execute(
                    'select e.t,e.payload,q.bid,q.ask,q.exchange_ms,q.receive_ms from events e left join ticks q on e.t=q.t '
                    'where e.t>? and e.account=? order by e.t,e.ordinal',(prior['slot'],k)):
                e=json.loads(zlib.decompress(blob))
                if e['event'] in ('entry','exit','exit_signal'):
                    c.require(e['t']==timestamp and bid is not None and ask is not None and
                              x<=recv<=timestamp<=x+2000 and e['price']==float((Decimal(bid)+Decimal(ask))/2),
                              'economic event differs from its causal committed midpoint')
                    frame=db.execute('select quote from capt.frame where t=?',(timestamp,)).fetchone()
                    book=json.loads(frame[0]) if frame and frame[0] else None
                    c.require(book and str(book['bid'])==bid and str(book['ask'])==ask and
                              (e['event']!='entry' or not book.get('capture_entry_veto')),'economic event differs from authenticated public recorder')
                    event_prices+=1
                if e['event']=='entry':
                    c.require(open_trade is None and abs(e['equity']-cash)<1e-8,'entry balance')
                    open_trade=e;fills+=1
                if e['event']=='exit':
                    c.require(open_trade is not None,'unmatched exit')
                    change=open_trade['qty']*(e['price']-open_trade['price'])
                    cash+=change;trades+=1;open_trade=None
                    c.require(abs(change-e['pnl'])<1e-8 and abs(cash-e['equity'])<1e-8,'exit reconciliation')
            cp=json.loads(zlib.decompress(db.execute("select v from meta where k='checkpoint'").fetchone()[0]))
            live=cp['accounts'][k]
            c.require(abs(live['cash']-cash)<1e-8 and live['trades']==trades and live['turnover']==a['turnover']+fills+trades-a['trades'] and
                      live['position']==(0 if open_trade is None else open_trade['side']),'position or cash changed without event')
        c.require(not set(k[0] for k in db.execute('select distinct account from events where t>?',(prior['slot'],)))-set(prior['accounts']),
                  'unexpected portfolio in event ledger')
        batches=r['decisions']['last_three']
        if accept:
            c.require(len(batches)>=3 and min(batch['t'] for batch in batches)>upgrade.read('effective-release')['capture_slot'],'all acceptance decisions must follow this switch')
            c.require(r['decisions']['consecutive_timely'] and 0<=time.time()*1000-batches[-1]['t']<70000,'three recent timely consecutive batches')
            c.require(min(b['t'] for b in batches)>=chain[-1][2], 'acceptance batches span different worker sessions')
            for batch in batches:
                raw=db.execute('select payload from decisions where t=?',(batch['t'],)).fetchone()[0]
                action=json.loads(zlib.decompress(raw))
                c.require(action['on_time'] and action['timestamp_ms']==action['features']['timestamp_ms']==batch['t'] and
                          action['continuity_policy']==plan['version'] and not action['enrolled'],'decision binding')
    ck=subprocess.check_output([str(dep.BASE/'dashboard/vqr-five'),'--check'],text=True,timeout=20)
    c.require('ADVANCING' in ck and 'Accounts 5' in ck and c.show(c.UNIT)['InvocationID']==h['invocation'],'dashboard or incarnation')
    capture=c.show('gate-five-capture.service')
    c.require(capture['ActiveState']=='active' and int(capture['MainPID'])>0,'recorder unavailable')
    captured_slot,capture_pid,capture_invocation=upgrade.capture_ready(D)
    c.require(capture_pid==int(capture['MainPID']) and capture_invocation==capture['InvocationID'] and
              c.show(c.UNIT)['InvocationID']==h['invocation'],'recorder or paper incarnation changed during independent ownership proof')
    receipt=upgrade.read('effective-release')
    c.require(receipt['recorder_version']=='4' and upgrade.c.show(upgrade.UNIT)['Restart']=='no','candidate recorder required')
    c.require(receipt['version']==r['version']==plan['version'],'effective policy')
    hook=upgrade.E/'recover_capture.py'
    subprocess.run([str(c.PY),'-IB','-c',"import sys;sys.path.insert(0,sys.argv[1]);import recover_capture as h;h.authority()",str(upgrade.E)],check=True)
    aux=upgrade.c.show(upgrade.AUX);c.require(aux['ActiveState']=='active' and int(aux['MainPID'])>0 and
                Path(aux['FragmentPath'])==upgrade.INST/upgrade.AUX and c.sha(upgrade.INST/upgrade.AUX)==plan['aux_unit'],
                'forecast service binding')
    import auxiliary
    with closing(view(auxiliary.STORE/'forecast.sqlite3')) as adb:
        recs=auxiliary.recent(adb)
        c.require(recs and recs[-1]['t']>receipt['capture_slot'] and time.time_ns()//1000000-recs[-1]['t']<70000,
                  'no fresh independent evidence')
        if accept:
            recent=recs[-3:]
            c.require(len(recent)==3 and len(set(r['session'] for r in recent))==1 and
                all(r['t']==recent[0]['t']+60000*i and r['scope']=='forecast-only' and
                    all(set(r['outputs'][n]['predictions'])=={'VOL','NET','FIX','GATE','REG'}
                        and 0<=r['outputs'][n]['finished_ns']-r['t']*10**6<100_000_000 for n in ('E','F10'))
                    for i,r in enumerate(recent)),'three consecutive independent E and F10 forecasts required')
    return dict(auxiliary_pid=int(aux['MainPID']),observed_utc_ns=time.time_ns(),release=c.sha(D/'release.json'),paper_parent=h['parent'],paper_writer=writer,invocation=h['invocation'],recorder_pid=int(capture['MainPID']),
                receiver_pid=receiver['pid'],capture_writer_lock_and_descriptor_verified=True,capture_verified_slot=captured_slot,enrollment_and_accounting_reconciled=True,verified_event_prices=event_prices,report=r,dashboard=ck)
if __name__=='__main__':
    accept=sys.argv[1:]==['accept'];v=verify(accept)
    if accept:upgrade.save('accepted',v)
    print(json.dumps(v))
