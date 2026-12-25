"""Small fake predecessor for the array adapter only. No private inputs."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import numpy as np
from cross_keys import Key
import input_bridge as ib


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, **data):
    path.parent.mkdir(parents=True,exist_ok=True)
    if path.suffix=='.json':
        path.write_text(json.dumps(data))
    else:
        np.savez_compressed(path,**data)
    return sha(path)


class InputBridgeTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = self.root = Path(tmp.name).resolve()
        self.key = Key(1,42,44,'X2','N')
        months = {}
        for year in (2022,2023):
            for m in range(8 if year==2022 else 1,13):
                month = f'{year}-{m:02}'
                times = ib._ms(year,m) + np.arange(2)*60000
                if m==10 and year==2022:
                    times += 25*86400000
                months[month] = write(root/'features'/(month+'.npz'),selected_timestamp=times,
                    X_fold1=np.ones((2,9)),h_fold1=np.ones((2,5)),
                    U=np.ones((2,8))*3,L=np.ones((2,8))*5)
        design = write(root/'DESIGN_FROZEN.json',feature_months=months)
        sc = {k:dict(mean=[1.]*n,sd=[2.]*n,constant=[False]*n)
              for k,n in [('base',9),('price',8),('l1',8)]}
        sc_pin = write(root/'models/fold1_scalers.json',fold=1,design=design,scalers=sc)
        base = root/'models/fold1_seed42'
        stream = base/'streams/B1'
        arrays = {}
        ids = {}
        for split, m in [('B_fit',8), ('B_validation',10), ('C',11)]:
            times = ib._ms(2022,m) + np.arange(2)*60000
            if m==10:
                times += 25*86400000
            arrays['t_'+split] = times
            arrays['p_'+split] = np.full((2,4),.5)
            arrays['z_'+split] = np.zeros((2,4))
            H = np.column_stack((np.ones((2,13)), np.full((2,8),2.)))
            ids[split] = ib._data_hash(H,np.array([1.,0.]),np.zeros((2,4)),times)
        self.bc_path = stream/'BC.npz'
        bc_pin = write(self.bc_path,**arrays)
        refs = {f'E{i}':str(i)*64 for i in range(1,5)}
        spec = dict(design_sha256=design,fold=1,seed=42,scaler_sha256=sc_pin)
        commit = write(stream/'COMMIT.json',sha256=bc_pin,status='pass',
                       spec=dict(spec,condition='X1',bank='B1',expert_commits=refs))
        model_pins = {'X1|'+k:v for k,v in refs.items()}
        model_pins['X2|N'] = write(base/'X2/N/COMMIT.json',status='selected',
            ident=dict(design=design,scaler=sc_pin,fold=1,seed=42,condition='X2',model='N',
                       training_sha256=ids['B_fit'],validation_sha256=ids['B_validation']))
        t = np.concatenate([ib._ms(2023,m)+np.arange(2)*60000 for m in range(1,13)])
        e = dict(timestamp=t,B=np.full(24,.3))
        self.root3a = root/'synthetic_3a'
        path = 'data/fold1_seed42_E.npz'
        src = write(self.root3a/path,**e,h=np.ones((24,5)))
        config = write(self.root3a/'CONFIG_FROZEN.json',artifact_sha256={path:src})
        folder = root/'forecasts/fold1_seed42'
        e_pin = write(folder/'E.npz',**e,P_B1=np.full((24,4),.5),z_B1=np.zeros((24,4)),
                      w_X2_N=np.full((24,4),.25),p_X2_N=np.full(24,.5))
        spec.update(expert_stream_commits={'B1':commit},model_commits=model_pins,
                    baseline_stream_sha256=src,
                    feature_months={k:v for k,v in months.items() if k.startswith('2023')})
        fp = hashlib.sha256(json.dumps(spec,sort_keys=True,separators=(',',':')).encode()).hexdigest()
        self.pin = write(folder/'COMMIT.json',spec=spec,status='pass',rows=24,
                          E_labels_accessed=False,fingerprint=fp,E_sha256=e_pin)
        fake = patch.multiple(ib, DESIGN=design, P3A=config,E_ROWS={1:24},COUNTS={1:((1,1),)*3})
        fake.start()
        self.addCleanup(fake.stop)

    def labels(self,t,lo,hi,e_start):
        self.assertEqual((ib._ms(2022,8),ib._ms(2023),ib._ms(2023)),(lo,hi,e_start))
        self.assertTrue(t.max()<e_start)
        return dict(timestamp=t,observed=np.ones(len(t),bool),outcome=np.array([1,2,0,0,1,2,1,2,0,0]))

    def training(self,reader=None):
        return ib.load_training(self.root,self.key,forecast_commit_sha256=self.pin,
                                labels_reader=reader or self.labels)

    def test_loader_and_diagonal_are_independent_of_gate_seed(self):
        training = self.training()
        self.assertEqual(set(training),{'B_fit','B_validation','C'})
        np.testing.assert_array_equal(training['C'].y,[1.,0.])
        for k in (self.key,self.key.parent_key):
            out = ib.load_evaluation(self.root,k,forecast_commit_sha256=self.pin,root3a=self.root3a)
            self.assertEqual((out.X.shape,out.H.shape),((24,17),(24,21)))
            self.assertTrue(np.all(out.b==.3) and np.all(out.p_ref==.5))

    def test_wrong_commit_or_stream(self):
        with self.assertRaisesRegex(ValueError,'SHA-256'):
            ib.load_training(self.root,self.key,forecast_commit_sha256='0'*64,labels_reader=self.labels)
        self.bc_path.write_bytes(b'changed')
        with self.assertRaisesRegex(ValueError,'SHA-256'):
            self.training()

    def test_gate_digest_catches_a_class_swap(self):
        def flip(*args):
            data = self.labels(*args)
            data['outcome'][:2]=[2,1]
            return data
        with self.assertRaisesRegex(ValueError,'input digest'):
            self.training(flip)

    def test_labels_must_cover_clock_in_order(self):
        def truncate(*args):
            data = self.labels(*args)
            return {k:v[:-1] for k,v in data.items()}
        with self.assertRaisesRegex(ValueError,'label clock'):
            self.training(truncate)

    def test_training_does_not_open_e_arrays(self):
        (self.root/'forecasts/fold1_seed42/E.npz').unlink()
        (self.root/'features/2023-01.npz').unlink()
        self.assertEqual(self.training()['B_fit'].H.shape,(2,21))

    def test_invalid_probs_and_clock(self):
        with self.assertRaisesRegex(ValueError,'logit'):
            ib._bank(np.zeros((2,4)), np.ones((2,4)), 2)
        with self.assertRaisesRegex(ValueError,'minute'):
            ib._time(np.array([60000,60000]),0,120000)

if __name__ == '__main__':
    unittest.main()
