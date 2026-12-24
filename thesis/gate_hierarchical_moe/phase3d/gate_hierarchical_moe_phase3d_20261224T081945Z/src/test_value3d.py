import os,tempfile,subprocess,unittest
from pathlib import Path
import numpy as np
from unittest.mock import patch
import value3d as v, store3d as store, execution3d as ex, publish3d as pub
from replay3d import scan
from test_diagnostics3d import fixture

class Value(unittest.TestCase):
    def test_equal_side_signals(self):
        p=np.array([.45,.55,.5,.44,.56])
        self.assertEqual(list(v.side(p)),[-1,1,0,-1,1])
        a=v.features(np.ones(5)*.123,p)
        np.testing.assert_allclose(a[0],a[1])
        np.testing.assert_allclose(a[3],a[4])
        np.testing.assert_allclose(a[:,0]*a[:,1],a[:,2])
    def test_ridge(self):
        rng=np.random.default_rng(42)
        x=rng.random((1000,3));x[:,1]=.9
        y=x[:,0]*3-2*x[:,2]+1
        m=v.fit(x,y)
        self.assertEqual(m['active'],[True,False,True])
        self.assertAlmostEqual(m['beta'][1],0.)
        self.assertAlmostEqual(m['alpha'],np.mean(y))
        m['xtx'][1][1]+=1
        with self.assertRaises(AssertionError):v.verify_fit(m)
    def test_date_bands(self):
        self.assertEqual([ex.october(f) for f in (2,3)],[1696118400000,1727740800000])
    def test_pass_veto_and_off(self):
        c,_,h,m,s=fixture()
        self.assertEqual(v.screen(c,'N','native',s['N'])[0],-1)
        self.assertEqual(v.screen(c,'N','p20',s['N'])[0],0)
        self.assertEqual(v.screen(c,'N','value',s['N'])[0],0)
        self.assertFalse(v.screen(c,'N','matched',s['N'],None).any())
        self.assertEqual(v.screen(c,'N','matched',s['N'],.15)[0],-1)
    def test_temporal_and_cancel(self):
        c,_,h,m,s=fixture()
        stop=int(c['t'][8]+600200)
        x,y,last,discard=v.training(c,h,stop)
        self.assertEqual(len(y),8)
        self.assertEqual(y[6],0)
        self.assertLess(last,stop)
        m1=v.fit(x,y)
        h['ret_long'][8:]=123
        c['B'][8:]=1.
        m2=v.fit(*v.training(c,h,stop)[:2])
        self.assertEqual(m1,m2)
    def test_match(self):
        c,_,h,m,s=fixture()
        d=v.match(c,h,s['N'],scan)
        v.validate_match(d)
        self.assertEqual(len(d['counts']),201)
        self.assertEqual(v.choose([7,3,7]+[1]*198,5), (0.,7,[0,1,2]))
        self.assertEqual(v.choose([0]*201,0),(None,0,[]))
    def test_atomic(self):
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp)
            self.assertTrue(store.recovery_test(d,'state.npz',dict(x=np.arange(75))))
            self.assertTrue(store.recovery_test(d,'fit.json',dict(x=9)))
            f=d/'x.json'
            store.task(f,1,lambda:dict(flag=True))
            with self.assertRaises(ValueError):store.valid(f,2)
            f.write_bytes(b'{')
            with self.assertRaises(ValueError):store.valid(f,1)
    def test_blob_different_lengths_and_noop(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)
            def git(*args):
                return subprocess.run(['git',*args],cwd=path,capture_output=True,check=True).stdout.strip()
            git('init','-q')
            data={'a.md':b'abc','x.md':b'new length \n\n','b.md':'ümlaut'.encode()}
            folder=path/pub.DEST
            folder.mkdir(parents=True)
            for k,b in data.items():
                (folder/k).write_bytes(b)
                self.assertEqual(pub.git_oid(b),git('hash-object',pub.DEST+k).decode())
            git('add','--',*[pub.DEST+k for k in data])
            git('-c','user.name=Synthetic','-c','user.email=test@example.invalid','-c','commit.gpgsign=false','-c','core.hooksPath=/dev/null','commit','-qm','fixture')
            pub.verify_bytes(path,'HEAD',data)
            with self.assertRaises(ValueError):pub.verify_bytes(path,'HEAD',dict(data,**{'a.md':b'changed'}))
            self.assertEqual(git('status','--porcelain'),b'')
            with patch.object(pub,'ROOT',path),patch.object(pub,'publish',side_effect=AssertionError):
                store.write(path/'github_status.json',dict(verified={k:{} for k in pub.STAGES}))
                self.assertTrue(pub.attempt('final_results',print))

if __name__=='__main__':unittest.main()
