"""Restart a warmed frozen filter and compare every durable economic and model record to its twin."""
import hashlib,json,shutil,sys
from contextlib import closing
from pathlib import Path
out=Path(__file__).resolve().parent
sys.path.insert(0,str(out))
import qualification as q
from reconcile import db_read,unpack
arm=q.arm
def main():
    models=arm.bind(q.BASE.parents[1]).load()
    from book import parse_book
    f=out/'private/warm-recovery-monotonic'
    f.mkdir()
    t=[0];root=f/'seed/fixture'
    def open_writer(root):
        models.hmm.q=models.hmm.t=None
        return arm.Writer(root,root/'tmp/synthetic/twin',q.GEN,q.START,models,lambda:t[0])
    def frame(i):
        slot=q.START+i*100;t[0]=max(t[0],(slot+3)*arm.MS)
        return (q.GEN,i,slot,slot*arm.MS,parse_book(arm.message(i,slot-55),slot-54))
    w=open_writer(root)
    for i in range(18601):w.accept(frame(i),True)
    bound=models.hmm.t;posterior=models.hmm.q.tolist()
    assert bound==q.START+18600*100
    w.close(True)
    dbrel=Path('tmp/synthetic/twin/paper.sqlite3')
    files=[]
    for n in ('reference','interrupted'):
        twin=f/n/'fixture'
        db=twin/dbrel;db.parent.mkdir(parents=True)
        shutil.copyfile(root/dbrel,db)
        assert hashlib.sha256(db.read_bytes()).digest()==hashlib.sha256((root/dbrel).read_bytes()).digest()
        t[0]=(bound+3)*arm.MS
        resume_time=(q.START+18608*100+10)*arm.MS
        w=open_writer(twin)
        assert models.hmm.t==bound and models.hmm.q.tolist()==posterior
        if n=='interrupted':
            # Already durable minute delivered again after acknowledgement loss.
            assert w.accept(frame(18600),True)=='already_committed'
        for i in range(18601,20401):
            if n=='reference' and i==18606:t[0]=resume_time
            w.accept(frame(i),True)
            if n=='interrupted' and i==18607:
                assert w.j.db.in_transaction and w.ack<frame(18607)[2]
                last=w.ack
                w.close(False);w=open_writer(twin)
                assert w.ack==last and models.hmm.t==bound and models.hmm.q.tolist()==posterior
                assert (last-q.START)//100==18605
                t[0]=resume_time
                for j in range(18606,i+1):
                    payload=frame(j)
                    r=w.accept(payload,True)
                    assert r[2]>=(payload[2]+100)*arm.MS and min(r[6])>=resume_time

        w.close(True);files.append(db)
    counts={}
    with closing(db_read(files[0])) as a,closing(db_read(files[1])) as b:
        for table in ('ticks','events','decisions','captures','daily_marks','meta'):
            left=a.execute('select * from '+table+' order by rowid');right=b.execute('select * from '+table+' order by rowid')
            size=0
            while True:
                x,y=left.fetchmany(512),right.fetchmany(512)
                assert x==y,table
                if not x:break
                size+=len(x)
            counts[table]=size
        assert all(db.execute('pragma integrity_check').fetchone()==('ok',) for db in (a,b))
        assert a.execute('select count(*) from decisions where t>?',(bound,)).fetchone()==(3,)
    arm.dump(out/'recovery.json',dict(identical_rows=counts,matching_filter_at_restart=True,lost_ack_duplicate_ignored=True,stale_redeliveries=2,monotonic_resume=True,reconciled_post_restart_batches=3))
if __name__=='__main__':main()
