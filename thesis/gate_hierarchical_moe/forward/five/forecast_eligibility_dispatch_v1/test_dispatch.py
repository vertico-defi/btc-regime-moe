"""Existing closed evidence and temporary scheduler fixtures. No network or public launch."""
import hashlib
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import sys
HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import dispatch_once as dispatch
import review
import statistics_report as reporting

class DispatchTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        home = Path(tmp.name)
        private = home/"private"
        private.mkdir()
        (private/"live-approval.json").write_text("test")
        (private/"live-approval.json").chmod(0o600)
        (home/"proposal.json").write_text(json.dumps({"public_start_ms":100000,"sources":{}}))
        self.private = private
        scope = patch.multiple(dispatch, PLAN=home, HERE=home, DIGEST=dispatch.digest(home/"proposal.json"),
                               RECEIPT=dispatch.digest(private/"live-approval.json"))
        scope.start()
        self.addCleanup(scope.stop)
    def attempt(self, ms):
        with patch.object(dispatch.time,"time_ns",return_value=ms*1000000), patch.dict(os.environ,INVOCATION_ID="synthetic"):
            dispatch.dispatch()
    def test_one_dispatch(self):
        self.attempt(15000)
        with self.assertRaises(FileExistsError): self.attempt(15001)
    def test_early_and_late(self):
        for ms in (14999,70001):
            with self.assertRaises(ValueError): self.attempt(ms)
        self.assertFalse((self.private/"dispatch-once.json").exists())
    def test_changed_receipt(self):
        (self.private/"live-approval.json").write_text("other")
        with self.assertRaises(ValueError): self.attempt(15000)
    def test_exposed_receipt(self):
        (self.private/"live-approval.json").chmod(0o644)
        with self.assertRaises(ValueError): self.attempt(15000)

class ClosedFixtureTests(unittest.TestCase):
    root = reporting.PLAN/"private/qualification-1798730525637994934"
    @classmethod
    def setUpClass(cls):
        cls.qualified=json.loads((cls.root/"qualification.json").read_bytes())
    def test_complete_recount(self):
        for name in ("accelerated","fixture"):
            result=reporting.summarize(self.root/name,self.qualified[name],True)
            self.assertEqual(sum(result["all"].values()), self.qualified[name]["scheduled"])
            self.assertEqual(result["all"]["unverified"],0)
            for k,v in result["minutes_by_cause"].items():
                self.assertEqual(sum(row["minutes"] for row in result["missed_and_unverified_intervals"][k]),sum(v.values())-v["timely"])
    def test_prefix_recount(self):
        result=reporting.summarize(self.root/"interrupted",self.qualified["interrupted"],False)
        self.assertIsNone(result["gain_pp_full_interval"])
        self.assertGreater(result["all"]["unverified"],0)
    def test_armed_is_not_evidence(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(review,"PRIVATE",Path(tmp)), patch.object(review,"DATA",Path(tmp)), patch.object(review,"RUN",Path(tmp)/"absent"):
            self.assertEqual(review.prefix(),(None,"no auditable closed journal"))

if __name__=="__main__":unittest.main()
