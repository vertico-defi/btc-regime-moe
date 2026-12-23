"""Synthetic integration through the aggregate tables and report."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import shutil

import numpy as np

import diagnostics3c
import episodes3c
import report3c
import stats3c
from test_diagnostics3c import fixture
from test_episodes3c import TRADE


def make_study(root):
    """Space synthetic signals twenty minutes apart so every instruction can fill."""
    out = root/"review"
    for fold, year in enumerate(stats3c.YEARS,1):
        for seed in stats3c.SEEDS:
            case = fixture()
            target = root/"cells"/f"fold{fold}_seed{seed}"/"diagnostics"
            start = int(np.datetime64(f"{year}-01-01","ms").astype(int))
            end = start + stats3c.DAYS[fold-1] * 86400000
            t = start + np.arange(len(case["t"]))*1200000
            case["t"] = t
            accounts, daily, extrema = {}, [], []
            for key in stats3c.policies():
                arm, code = key.split("@")
                rate = case["native"] if code == "native" else diagnostics3c.FIXED[code]
                calls = (diagnostics3c._call(case["ps"][arm]) * case["calendar"]
                         * (case["B"] >= rate))
                fills = (calls != 0) & (case["labels"] != -1)
                timeouts = fills & (case["labels"] == 0)
                ret = np.where(fills, calls * np.select(
                    [case["labels"]==1,case["labels"]==2], [.005,-.005],
                    default=(seed-41)*.0001),np.nan)
                case["availability"][key] = np.ones(len(t),bool)
                case["filled"][key], case["trade_returns"][key], case["timeouts"][key] = fills, ret, timeouts
                trades = [(i,calls[i],t[i]+100,t[i]+(600200 if timeouts[i] else 2000),
                           "timeout" if timeouts[i] else "hit",ret[i],0) for i in np.flatnonzero(fills)]
                values = np.cumprod(np.r_[1.,1+ret[fills]])
                accounts[key] = dict(calls=calls,available=case["availability"][key],
                                     trades=np.array(trades,dtype=TRADE),terminal=values[-1])
                path = np.zeros(stats3c.DAYS[fold-1])
                path[0] = values[-1]-1
                daily.append(path)
                extrema.append([values.min(),values.max(),values[-1],
                                (1-values/np.maximum.accumulate(values)).max(),2*len(trades)])
            diagnostics3c.analyze(target, **case)
            episodes3c.analyze(target,t,case["B"],case["native"],case["calendar"],
                               case["labels"],accounts,start,end)
            stats3c.write_cell(root,fold,seed,daily,extrema)
    stats3c.summarize(root,out/"tables")
    return out


class ReportTest(unittest.TestCase):
    def test_missing_source(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(FileNotFoundError):
                report3c.build(d,Path(d)/"out")

    def test_all_panels(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            out = make_study(root)
            if shutil.which("pdflatex"):
                result = report3c.build(root,out)
                self.assertTrue((out/"standalone.pdf").read_bytes().startswith(b"%PDF-"))
            else:
                with patch.object(report3c,"compile_tex"):
                    result = report3c.build(root,out)
            self.assertIn("20%",(out/"REPORT.md").read_text())
            self.assertIn("N-A interaction",(out/"results_section.tex").read_text())
            self.assertEqual(len(list((out/"figures").glob("*.pdf"))),result["figures"])
            self.assertTrue(report3c.verify_text(root,out))
            (out/"REPORT.md").write_text("corrupt")
            with self.assertRaises(ValueError):
                report3c.verify_text(root,out)
            (root/"cells"/"fold1_seed42"/"diagnostics"/"pairs.csv").unlink()
            with self.assertRaises(FileNotFoundError):
                report3c.build(root,out)


if __name__ == "__main__":
    unittest.main()

