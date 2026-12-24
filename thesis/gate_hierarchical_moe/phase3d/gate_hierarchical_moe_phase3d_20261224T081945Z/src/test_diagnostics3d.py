"""Small strictly artificial post-replay checks. No external market or ledger reads."""
import contextlib
import csv
import io
from pathlib import Path
import tempfile
import unittest

import numpy as np
import diagnostics3d as d


def fixture(quiet=False,off=False):
    lo = 1704067200000
    n = 20
    t = lo+np.arange(n,dtype='i8')*60000
    b = np.full(n,.4)
    b[:2] = [.15,.3]
    b[5] = .05
    p = np.full(n,.57)
    p[::3]=.4
    p[15]=.5
    if quiet:
        p[:]=.5
    ps = dict(F=p.copy(),N=p.copy(),A=p.copy())
    if not quiet:
        ps["A"][1]=.42
    c = dict(lo=lo, end=lo+d.DAY, B=b, t=t, ps=ps, native=.1)
    model = dict(year=2024,seed=42,cutoff=None if off else .25,
                 y_mean=.5,xmin=[.1,.1,.1],xmax=[.5,.4,.3])
    v = np.ones(n)
    v[0]=0
    v[4]=-2
    v[10]=-8
    v[8]=5
    scores = {a:v.copy() for a in ps}
    entry = t+100
    ex = t+300
    reason = np.full(n,'hit',dtype='U9')
    ret = np.full(n,.0051)
    first = np.ones(n,dtype='i1')
    reason[0],ret[0],first[0],ex[0] = "timeout",.0002,0,t[0]+600200
    reason[2],ret[2],first[2],ex[2] = "gap",-.001,-2,t[3]
    reason[6],ret[6],first[6],ex[6],entry[6] = 'cancel',0.,-2,-1,-1
    reason[11],ret[11],first[11],ex[11] = "gap",-.002,-1,t[11]+400
    gap = np.where(reason=="gap",100,0)
    settled = np.where(reason=="cancel",t+100,ex)
    hypo = dict(reason=reason,first_hit=first,entry_ms=entry,exit_ms=ex,
                ret_long=ret,settled_ms=settled,gap_ms=gap)
    dtype=[("index","i8"),("entry","i8"),("exit","i8"),("side","i1"),
           ("reason","U7"),("ret","f8"),("gap_ms","i8")]
    accounts = {}
    for key in d.KEYS:
        arm,rule=key.split("@")
        call=np.where(ps[arm]>=.55,1,np.where(ps[arm]<=.45,-1,0)).astype("i1")
        call[b<(.2 if rule=="p20" else .1)] = 0
        if rule=="value":
            call[v<=0]=0
        if rule=="matched":
            call[(b<.25) | off]=0
        available=np.ones(n,dtype=bool)
        trades=[]
        for i,k in enumerate(call):
            if k and available[i] and entry[i]>=0:
                trades.append((i,entry[i],ex[i],k,reason[i],k*ret[i],gap[i]))
                available[(t>t[i]) & (t<=ex[i])] = False
        tr = np.array(trades,dtype=dtype)
        terminal = float(np.prod(1+tr["ret"]))
        accounts[key]=dict(calls=call,available=available,trades=tr,orders=(call!=0)&available,
                           terminal=terminal,daily=np.array([terminal-1]),
                           extrema=[1.,1.,terminal,0.,2*len(tr)])
    return c, accounts, hypo, model, scores


class TestDiagnostics3D(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.dest=self.root/"cells"/"fold2_seed42"/"diagnostics"

    def rows(self,name):
        with (self.dest/(name+'.csv')).open() as f:
            return list(csv.DictReader(f))

    def test_population_and_bin_edges(self):
        c,accounts,h,model,scores=fixture()
        rows=d.analyze(self.dest,c,accounts,h,model,scores)
        self.assertEqual(rows["policy_exposure"],12)
        self.assertEqual(rows["entry_matching"],4)
        self.assertEqual(rows["value_bins"],24)
        zero=self.rows("value_bins")[4]
        self.assertEqual((zero["bin"],zero["zero"],zero["accepted"]),("b4","1","0"))
        groups=self.rows("value_groups")
        self.assertEqual(groups[0]["canceled"],"1")
        self.assertEqual(groups[0]["censored"],"1")
        self.assertEqual(groups[0]["gap"],"2")
        self.assertEqual(groups[0]["accepted"],groups[1]["n"])
        self.assertGreater(int(groups[0]["n"]),len(accounts["F@native"]["trades"]))
        dr=self.rows("episode_summary")[1]
        self.assertGreater(int(dr["left_later_fills"]),0)
        self.assertEqual(dr["unclosed"],"0")
        self.assertGreater(int(self.rows("entry_matching")[3]["opposite"]),0)

    def test_no_trades_and_off(self):
        for quiet in (False,True):
            d.analyze(self.dest,*fixture(quiet=quiet,off=True))
            self.assertTrue(all(x["fills"]=="0" for x in self.rows("policy_exposure")
                                if x["policy"].endswith("@matched")))
        self.assertEqual(self.rows("value_groups")[0]["rmse_bp"],"NA")

    def test_missing_support_and_unsettled(self):
        c,accounts,h,model,scores=fixture()
        h["reason"][4]="unsettled"
        h["settled_ms"][4]=-1
        h["ret_long"][4]=np.nan
        # F, A and N all skip this candidate or are already occupied in
        # some but not necessarily all controls, so exercise support only.
        r=d.support(c,h,c["ps"]["N"],np.ones(len(c["t"]),bool),scores["N"])
        self.assertEqual(r[0]["unresolved"],1)
        self.assertEqual(r[0]["below_native"],1)
        self.assertEqual(r[0]["settled"],r[0]["total"]-1)
        h["reason"][4]="skip"
        with self.assertRaises(ValueError):
            d.support(c,h,c["ps"]["N"],np.ones(len(c["t"]),bool))

    def test_corruption(self):
        data=fixture()
        d.analyze(self.dest,*data)
        f=self.dest/"entry_matching.csv"
        f.write_text(f.read_text()+f.read_text().splitlines()[1]+"\n")
        with self.assertRaises(ValueError):
            d.verify(self.dest)
        data[1]["F@native"]["daily"][0]=.3
        with self.assertRaises(ValueError):
            d.analyze(self.dest,*data)

    def test_inspection(self):
        d.analyze(self.dest,*fixture())
        buf=io.StringIO()
        with contextlib.redirect_stdout(buf):
            base=["--year","2024","--seed","42","--arm","N","--screen","value"]
            for args in [["--event","entry"],["--event","veto"],["--event","cancel"],
                         ["--at","2024-01-01T00:03:00Z"],["--at","2024-01-01T00:01:00.300Z"]]:
                d.inspect(self.root,base+args)
        for msg in ("EXIT-SLOT LOCK","NONPOSITIVE VALUE","Entry canceled",
                    "Later actual outcome","linked decision","Adjacent available"):
            self.assertIn(msg,buf.getvalue())


if __name__=="__main__":
    unittest.main()
