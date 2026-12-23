"""Packaging, protocol, replay identities and safety tests. No network or original accounts."""
from pathlib import Path
import io, json, os, re, sys, tempfile, unittest, zipfile
from unittest.mock import patch
import numpy as np
from archives3c import BOUNDS, PROTOCOL, check_zip, sha
import inputs3c, pipeline3c, publish3c, replays3c, stats3c

class PipelineCheck(unittest.TestCase):
    def test_exact_protocol(self):
        path=inputs3c.KIT/'Gate_MoE_Phase3C_Codex.md'
        self.assertEqual(sha(path),PROTOCOL)
        reg=json.loads(re.search('```json\n(.*?)\n```',path.read_text(),re.S).group(1))
        self.assertEqual(reg['num_training_tasks'],0)
        self.assertEqual(reg['threshold_ids'],list(stats3c.CUTS))
        self.assertEqual(reg['seeds'],list(stats3c.SEEDS))
        self.assertEqual(reg['years'],list(stats3c.YEARS))
        self.assertEqual(reg['block_days'],list(stats3c.BLOCK_DAYS))
        self.assertEqual(reg['rng_seed'],stats3c.RNG_SEED)
        self.assertEqual(reg['draws_per_width'],stats3c.DRAWS)
        self.assertEqual(sum(map(replays3c.native,stats3c.policies()))*9,54)
        for pol in stats3c.policies():
            a,k=pol.split('@')
            self.assertEqual(replays3c.terms({'native':.134},pol),(a,reg['fixed_thresholds'].get(k,.134)))
    def test_physical_guard_with_sentinel(self):
        t=np.array([BOUNDS[-1]-660000,BOUNDS[-1]-600000],dtype='i8')
        class Bounded:
            def __init__(self):self.stops=[]
            def __getitem__(self,s):
                self.stops.append(s.stop)
                if s.stop>1:raise AssertionError('sentinel')
                return np.array([.56])
        bounded=Bounded()
        c=dict(t=t,B=bounded,ps={'N':bounded},group=bounded,lo=BOUNDS[-2],end=BOUNDS[-1])
        q=replays3c.kwargs(c,'N',.1,None,None,int(t[1]),True)
        np.testing.assert_array_equal(q['t'],t[:1])
        self.assertEqual(bounded.stops,[1,1,1])
        np.testing.assert_array_equal(inputs3c.call(np.array([.45,.45001,.55,.54999])),[-1,0,1,0])
    def test_rejects_bad_archive(self):
        for bad in ['../bad','/abs','normal']:
            data=io.BytesIO()
            with zipfile.ZipFile(data,'w') as z:
                z.writestr(bad,b'x')
                z.writestr('MANIFEST.json',json.dumps([{'path':bad,'bytes':1,'sha256':'0'*64}]))
            with zipfile.ZipFile(data) as z, self.assertRaises(ValueError):check_zip(z)
    def test_unprotected_run_fails(self):
        with patch.dict(os.environ,{'PHASE3C_GUARD_PID':'none'}),self.assertRaises(ValueError):pipeline3c.main()
    def test_git_pending_independent(self):
        with tempfile.TemporaryDirectory() as d,patch.object(publish3c,'ROOT',Path(d)),patch.object(publish3c.time,'sleep'),patch.object(publish3c,'publish',side_effect=RuntimeError('test outage')),patch.object(pipeline3c,'pilot_and_production') as run:
            self.assertFalse(publish3c.attempt('final_results',lambda *a,**k:None))
            self.assertEqual(inputs3c.obj(Path(d)/'github_status.json')['status'],'pending')
            run.assert_not_called()
    def test_unchanged_completion_does_not_invoke_replay(self):
        self.assertNotIn('pilot_and_production',publish3c.__dict__)
        with self.assertRaises(ValueError):replays3c.terms({'native':.15},'N@p25')
    def test_synthetic_mask_preserves_entries_under_future_label_changes(self):
        t=np.array([BOUNDS[0]+i*60000 for i in range(4)],dtype='i8')
        c={'native':.10,'B':np.array([.15,.22,.21,.23]),'ps':{'N':np.array([.89,.2,.1,.9])},'end':BOUNDS[1],'t':t}
        tr={'flat_opportunity':np.ones(4,bool)}
        r={'trades':[],'equity':1.}
        a=replays3c.compact(c,'N@p20',r,tr)
        c['labels']=np.array([1,0,2,-1])
        b=replays3c.compact(c,'N@p20',r,tr)
        np.testing.assert_array_equal(a['calls'],[0,-1,-1,1])
        np.testing.assert_array_equal(a['calls'],b['calls'])
if __name__=='__main__':unittest.main()
