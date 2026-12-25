"""Synthetic-only tests. No production paths or measurements."""
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
import tempfile
import unittest
import numpy as np
from cross_keys import *
import linked4b as link
import stageplan as sp
import paired4b as stat
import kernels4b as kernels
from epoch_store import EpochStore

def paths():
    for k in KEYS:
        dates=link.DATES[link.PARTS[k.fold-1]]
        daily=np.zeros(len(dates))
        ext=np.array([1.,1.,1.,0.,0.])
        yield link.Annual(k,dates,daily,ext,'4a' if k.inherited else '4b')

class Crossed(unittest.TestCase):
    def test_inventory(self):
        self.assertEqual(len(KEYS),108)
        self.assertEqual(len(NEW),72)
        self.assertEqual(len(INHERITED),36)
        self.assertEqual(PILOT[0],Key(1,42,43,'X1','A'))
        self.assertEqual(PILOT[-1].upstream,'fold1_seed42')
        self.assertEqual(PILOT[-1].parent_key,PILOT_CONTROLS[-1])
        for bad in [(0,42,43,'X1','N'),(1,42,44,'X3','A'),(True,42,43,'X1','A')]:
            with self.assertRaises(ValueError):
                Key(*bad)

    def test_stage_order(self):
        names=[s.op for s in sp.PLAN]
        self.assertEqual(names.count('gate'),72)
        self.assertEqual(names.count('annual'),72)
        self.assertEqual(names.count('inherit'),36)
        self.assertEqual(names.count('score'),108)
        self.assertLess(names.index('config'),names.index('annual'))
        self.assertLess(max(i for i,v in enumerate(names) if v=='annual'),names.index('score'))
        self.assertLess(names.index('rehearsal'),names.index('gate'))
        self.assertEqual([s.key for s in sp.PLAN[:names.index('pilot')] if s.op=='gate'],list(PILOT))
        for s in sp.PLAN:
            if s.op in ('annual','forecast','gate'):
                self.assertFalse(s.key.inherited)

    def test_graph_interrupted_and_resumed(self):
        # Graph unit test only. These callbacks cannot be a rehearsal.
        saved={}
        def fake(step,prior):
            if step.op=='annual' and step.key==PILOT[2] and not saved.get('_crash'):
                saved['_crash']=True
                raise InterruptedError()
            self.assertNotIn(step.name,saved)
            saved[step.name]=sha256(step.name.encode()).hexdigest()
        opts=dict(handlers=dict.fromkeys(sp.OPS,fake),
                  check=lambda s,p:saved.get(s.name),guard=lambda:True,event=lambda s,x:None)
        with self.assertRaises(InterruptedError):
            sp.execute(**opts)
        self.assertEqual(sum(name.startswith('annual/') for name in saved),2)
        digests=sp.execute(**opts)
        self.assertEqual(set(digests),set(s.name for s in sp.PLAN))
        self.assertEqual(sp.execute(**opts),digests)
        saved['pilot']='bad'
        with self.assertRaises(ValueError):
            sp.execute(**opts)
        opts['guard']=lambda:False
        with self.assertRaises(RuntimeError):
            sp.execute(**opts)

    def test_reject_silent_noop(self):
        with self.assertRaises(ValueError):
            sp.execute(handlers=dict.fromkeys(sp.OPS,lambda s,p:None),
                       check=lambda s,p:None,guard=lambda:True,event=lambda s,x:None)

    def test_assembly(self):
        x,ex=link.assemble(list(paths())[::-1])
        self.assertEqual(x.shape,(1096,3,3,2,2))
        self.assertEqual(x.size,39456)
        self.assertTrue(np.isnan(link.economics(x,ex)['sharpe']).all())
        records=list(paths())
        for wrong in (records[1:],records+[records[0]],
                      [replace(records[0],origin='4b')]+records[1:],
                      [replace(records[0],dates=records[0].dates[::-1])]+records[1:]):
            with self.assertRaises(ValueError):
                link.assemble(wrong)

    def test_cross_year_peak(self):
        rows=list(paths())
        for i,row in enumerate(rows):
            if row.key.coord==(0,1,1,1):
                if row.key.fold==1:
                    row.daily[-1]=.5
                    row.extrema[:]=[1,2,1.5,.25,2]
                elif row.key.fold==2:
                    row.daily[-1]=-.1
                    row.extrema[:]=[.8,1,.9,.2,2]
        r=link.economics(*link.assemble(rows))
        self.assertAlmostEqual(r['max_drawdown'][0,1,1,1],.4)
        self.assertAlmostEqual(r['gross_return'][0,1,1,1],.35)
        self.assertEqual(r['turnover'][0,1,1,1],4.)

    def test_signs(self):
        for i,j,z,h in np.ndindex(3,3,2,2):
            s=np.zeros((3,3,2,2))
            s[i,j,z,h]=1.
            v=stat.contrast(s)
            sign=1 if z==h else -1
            self.assertEqual(len(v),20)
            self.assertAlmostEqual(v[0],0 if i==j else sign/6)
            self.assertAlmostEqual(v[1],sign/3 if i==j else 0)
            self.assertAlmostEqual(v[11+3*i+j],sign)
            self.assertAlmostEqual(v[6],sign*(1 if i==j==0 else -.5 if min(i,j)==0 else .25))

    def test_epoch_persistence(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t).resolve()
            d=root/'private'
            d.mkdir()
            store=EpochStore(root,d,PILOT[0],'a'*64)
            self.assertIsNone(store.scan())
            store.append(1,b'epoch one')
            store.append(2,b'epoch two')
            with self.assertRaises(ValueError):
                store.append(2,b'wrong')
            with self.assertRaises(ValueError):
                EpochStore(root,d,PILOT[1],'a'*64).scan()
            self.assertEqual(store.scan(),b'epoch two')
            (d/(sha256(b'epoch one').hexdigest()+'.pt')).write_bytes(b'changed')
            with self.assertRaises(ValueError):
                store.scan()

    def test_mismatch(self):
        x=np.ones((10,4))
        with self.assertRaises(ValueError):
            kernels.exact(x,x.astype(np.float32),'precision')
        with self.assertRaises(ValueError):
            kernels.exact(x,x*0.,'weights')




class ParentTrace(unittest.TestCase):
    def test_private_schema_with_idle_path(self):
        # Entirely synthetic, no external files. Only upstream receipt retrieval
        # and already-tested stream alignment are stubbed. Shape is the real
        # Phase 4A fold-1 shape. Broadcasting avoids allocating a year of prices.
        from unittest.mock import patch
        from types import SimpleNamespace
        import hashlib, json
        import replay_bridge as rb
        import input_bridge as ib
        k=Key(1,42,42,'X1','A')
        lo=ib._ms(2023)
        end=ib._ms(2024)
        n=rb.CLOCK_LENGTH[0]
        t=np.arange(n,dtype='i8')*60000+lo
        b=np.zeros(n)
        p=np.full(n,.5)
        E=SimpleNamespace(t=t,b=b,p_ref=p)
        grid=np.broadcast_to(np.float64(100.),((end-lo)//100,))
        out=dict(available=np.ones(n,bool),calls=np.zeros(n,'i1'),orders=np.zeros(n,bool),
                 trades=np.zeros(0,dtype=rb.TRADE),daily=np.zeros(365),
                 extrema=np.array([1.,1.,1.,0.,0.]),equity=np.ones(n),position=np.zeros(n,'i1'),
                 pending=np.zeros(n,'i1'),scheduled=(t+600200<end),midnight=np.ones(366),
                 midnight_quote=np.r_[np.ones(365,bool),False],entry_price=np.zeros(0),exit_price=np.zeros(0))
        sh=lambda a:hashlib.sha256(a).hexdigest()
        prices={f'2023-{i:02}':'1'*64 for i in range(1,13)}
        spec=dict(design_sha256=PARENT_DESIGN,forecast_sha256='0'*64,
                  clock_sha256=sh(t.tobytes()),breakout_sha256=sh(b.tobytes()),
                  grid_month_hashes=prices,grid_source_identity=[1],fold=1,seed=42,
                  policy=k.policy,cutoff=.2,lo=lo,end=end)
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve()
            folder=root/'cells'/k.upstream
            path=folder/'accounts'/'X1_A_p20'
            path.mkdir(parents=True)
            data=path/'account.npz'
            np.savez_compressed(data,**out)
            meta=dict(status='pass',pilot=False,spec=spec,sha256=sh(data.read_bytes()),
                      fingerprint=sh(json.dumps(spec,sort_keys=True,separators=(',',':')).encode()))
            src=json.dumps(meta).encode()
            (path/'COMMIT.json').write_bytes(src)
            keys=[k.policy]+[f'synthetic_{i}' for i in range(21)]
            econ=folder/'economics.npz'
            np.savez(econ,keys=np.array(keys),valid=np.ones((22,365),bool),
                     returns=np.zeros((22,365)),extrema=np.tile(out['extrema'],(22,1)))
            cm=dict(status='pass',pilot=False,accounts=dict.fromkeys(keys,sh(src)),
                    design_sha256=PARENT_DESIGN,economics_sha256=sh(econ.read_bytes()))
            blob=json.dumps(cm).encode()
            (folder/'COMMIT.json').write_bytes(blob)
            opts=dict(forecast_commit_sha256='b'*64,cell_commit_sha256=sh(blob),
                      price_hashes=prices,grid_identity=[1],grid=grid,exact_direction=None)
            with patch.object(ib,'_header',return_value=(None,None,{'E_sha256':'0'*64},None)):
                checked=kernels.verify_diagonal_account(root,k,E,**opts)
                rb.compare_recovery(out,checked)
                data.write_bytes(b'changed')
                with self.assertRaises(ValueError):
                    kernels.verify_diagonal_account(root,k,E,**opts)


if __name__=='__main__':
    unittest.main()
