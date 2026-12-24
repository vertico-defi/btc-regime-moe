"""Private, synthetic-only report tests. Set PHASE3D_TEX_TEST=1 for PDF smoke test."""
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest import mock
import stats3d as s
import report3d as rpt
import test_stats3d as synthetic


def fixture(root):
    """Fabricate nonfinancial rows for the report writer, never for production use."""
    synthetic.write_panels(root)
    original=s._bootstrap
    def short(r,width,offline):
        return original(r,width,offline,batches=1)
    with mock.patch.object(s,"_bootstrap",short), mock.patch.object(s,"DRAWS",100):
        s.summarize(root)
    (root/"models").mkdir()
    for year in s.YEARS:
        for seed in s.SEEDS:
            key=f"fold{year-2022}_seed{seed}"
            d=root/"cells"/key/"diagnostics"
            model=dict(year=year,seed=seed,n=400000,cutoff=None if seed==43 else 0.125,
                       target=500,attained=501)
            (root/"models"/(key+".json")).write_text(json.dumps(model))
            _,ex=synthetic.panel(year,seed)
            p,groups,bins,m,exits=[],[],[],[],[]
            for pol,vec in zip(s.policies(),ex,strict=True):
                count=int(vec[4]/2)
                p.append(dict(policy=pol,fills=count,terminal=vec[2],approved=2*count,exposure=.25))
                for k in ("hit","timeout","gap"):
                    exits.append(dict(policy=pol,category=k,count=count if k=="hit" else 0,
                                      side="all",log_growth=-.125 if k=="hit" else 0))
            fills={r["policy"]:r["fills"] for r in p}
            for comp in rpt.PAIRS:
                m.append(dict(left="N@value",right=comp,matched=0,left_only=fills["N@value"],
                         right_only=fills[comp],left_blocked_other=0))
            for arm in s.ARMS:
                for k in range(8):
                    bins.append(dict(arm=arm,bin=f"b{k}",n=0 if k==0 else 10,
                                     pred_bp=k-3 if k else "NA",actual_bp=k-4 if k else "NA"))
                for h,n in (("all",70),("accepted",30),("vetoed",40)):
                    groups.append(dict(arm=arm,side="all",group=h,n=n,pred_bp=0,actual_bp=-1.333))
            for k,rows in dict(policy_exposure=p,entry_matching=m,value_bins=bins,
                               value_groups=groups,exit_classes=exits).items():
                s._save_csv(d/(k+".csv"),rows)


class Report3DTest(unittest.TestCase):
    def test_text_reproducibility_and_corruption(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            fixture(root)
            tables=rpt._texts(rpt._input(root))
            for name,text in tables.items():
                (root/"review"/name).write_text(text)
            self.assertTrue(rpt.verify_text(root))
            self.assertIn("OFF",tables["REPORT.md"])
            self.assertIn("NA",tables["results_section.tex"])
            (root/"review"/"REPORT.md").write_text("truncated")
            with self.assertRaises(ValueError):
                rpt.verify_text(root)
            path=root/"cells"/"fold2_seed42"/"diagnostics"/"policy_exposure.csv"
            rows=rpt._rows(path)
            rows[0]["fills"]="9999"
            s._save_csv(path,rows)
            with self.assertRaises(ValueError):
                rpt._input(root)

    def test_undefined_contrast(self):
        self.assertIn("undefined",rpt._describe({"estimate":"nan"}))
        self.assertIn("condition",rpt._describe({"estimate":"0","undefined":"1"}))

    @unittest.skipUnless(os.environ.get("PHASE3D_TEX_TEST")=="1","TeX integration opt-in")
    def test_build(self):
        with tempfile.TemporaryDirectory() as td,mock.patch.dict(os.environ,{}):
            root=Path(td)
            fixture(root)
            self.assertEqual(rpt.build(root)["figures"],4)
            self.assertTrue((root/"review"/"standalone.pdf").read_bytes().startswith(b"%PDF-"))


if __name__=="__main__":
    unittest.main()
