"""Integration tests for the supplied terminal viewer using a disposable WAL journal."""
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest
from unittest.mock import patch
import zlib

sys.path.insert(0,str(Path(__file__).resolve().parent))
import verify_vqr
import vqr_five as v
sys.path.insert(0,str(Path(os.environ["FIVE_EXPERIMENT"]).resolve()/"src"))
from account import Account


def encode(obj):
    return json.dumps(obj,sort_keys=True,separators=(",",":")).encode()


class Viewer(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base=Path(temp.name)
        folder=self.base/"fixture"
        folder.mkdir(mode=0o700)
        self.file=folder/"paper.sqlite3"
        self.writer=sqlite3.connect(self.file)
        self.addCleanup(self.writer.close)
        self.file.chmod(0o600)
        self.writer.execute("PRAGMA journal_mode=WAL")
        self.writer.executescript("""
            CREATE TABLE ticks(t INTEGER PRIMARY KEY,exchange_ms,receive_ms,book_id,bid,bid_size,ask,ask_size);
            CREATE TABLE meta(k TEXT PRIMARY KEY,v);
            CREATE TABLE sessions(first_slot,ended_ms);
            CREATE TABLE decisions(t INTEGER PRIMARY KEY,payload);
            INSERT INTO sessions VALUES(120000,NULL);
        """)
        sig={"schema":"five_production_v1","roster":list(v.ROSTER)}
        mark=self.base/"generation.json"
        mark.write_bytes(encode({"folder":"fixture","signature_sha256":hashlib.sha256(encode(sig)).hexdigest()}))
        mark.chmod(0o600)
        self.writer.execute("INSERT INTO meta VALUES('signature',?)",(encode({"scope":"production","signature":sig}),))
        self.accounts={key:Account() for key in v.ROSTER}
        self.t=120000
        self.add_tick(self.t)
        self.reader=v.Reader(self.base)

    def add_tick(self,t,valid=True):
        book=(t-70,t-20,"42","100","3","102","4") if valid else (None,)*7
        self.writer.execute("INSERT INTO ticks VALUES(?,?,?,?,?,?,?,?)",(t,*book))
        for key,a in self.accounts.items():
            call=1 if t==120000 and key=="NET" else -1 if t==120000 and key=="FIX" else None
            a.step(t,"101" if valid else None,call)
        self.cp={"kind":"cohort_v1","timestamp_ms":t,"missed":int(not valid),"faulted":False,"decisions":0,
                 "cohort_index":{"five":{"roster":list(v.ROSTER),"t0":60000}},"pending_cohorts":{},
                 "accounts":{json.dumps(["five",k],separators=(",",":")):a.to_dict() for k,a in self.accounts.items()}}
        self.writer.execute("INSERT OR REPLACE INTO meta VALUES('checkpoint',?)",(zlib.compress(encode(self.cp)),))
        self.writer.commit()

    def add_batch(self,at):
        d=v.example(at+200)["decision"]
        d["features"].update(hmm_emission=[0.,0.],price_extra=[0.]*8,timestamp_ms=at)
        self.writer.execute("INSERT INTO decisions VALUES(?,?)",(at,zlib.compress(encode(d))))
        self.writer.commit()
        return d

    def test_wal_reopen_and_all_pages(self):
        self.add_batch(60000)
        self.add_batch(120000)
        first=self.reader.read()
        self.assertEqual(first,verify_vqr.oracle(self.writer,Account))
        for t in (120100,120200):
            self.add_tick(t)
        second=self.reader.read()
        self.assertEqual(second,verify_vqr.oracle(self.writer,Account))
        self.assertEqual(second["streak"],3)
        self.assertEqual(second["accounts"]["NET"]["position"],1)
        self.assertEqual(second["accounts"]["FIX"]["position"],-1)
        verify_vqr.verify_pages(second,120230)
        self.assertEqual(v.snapshot_status(second,120230,(first["timestamp_ms"],first["exchange_ms"]))[0],"ADVANCING")
        self.assertEqual(v.snapshot_status(second,200000,None)[0],"STALE")
        self.assertEqual(v.snapshot_status(second,120199,None)[0],"CLOCK SKEW")

    def test_missing_book_and_no_inference(self):
        self.add_tick(120100)
        self.add_tick(120400,False)
        s=self.reader.read()
        self.assertEqual(s,verify_vqr.oracle(self.writer,Account))
        self.assertIsNone(s["accounts"]["NET"]["equity"])
        self.assertEqual(s["streak"],0)
        self.assertEqual(v.snapshot_status(s,120450,None)[0],"NO QUOTE")
        verify_vqr.verify_pages(s,120450)
        self.add_tick(120500)
        self.assertEqual(self.reader.read()["streak"],1)

    def test_inference_error_and_session_boundary(self):
        self.add_batch(60000)
        self.writer.execute("INSERT INTO decisions VALUES(120000,?)",(zlib.compress(encode(dict(
            timestamp_ms=120000,finished_ms=120002,error_type="ValueError",predictions={},
            on_time=False,risk_allowed=False,enrolled=[]))),))
        self.writer.commit()
        s=self.reader.read()
        verify_vqr.verify_pages(s,120050)
        self.writer.execute("DELETE FROM decisions WHERE t=120000")
        self.writer.commit()
        s=self.reader.read()
        screen=v.display(s,124,32,"REG","desk",120005).string(False)
        self.assertIn("HISTORICAL",screen)
        self.assertIn("weights the state-specific responses",screen)

    def test_outage_reason_is_bound_to_failed_invocation(self):
        inv="1"*32
        from types import SimpleNamespace
        def completed(text):
            return SimpleNamespace(returncode=0,stdout=text)
        with patch("subprocess.run", side_effect=[completed("ActiveState=active"),completed("Five recovery ["+inv+"] cooldown")]) as run:
            self.assertEqual(v.recovery_status({"ActiveState":"active","InvocationID":inv}),[])
            self.assertEqual(v.recovery_status({"ActiveState":"failed","InvocationID":"?"}),[])
            result=v.recovery_status({"ActiveState":"failed","InvocationID":inv})
            self.assertIn("cooldown",result[1])
            self.assertIn(inv,run.call_args.args[0][-1])
            self.assertIn("-b",run.call_args.args[0])
            self.assertEqual(run.call_count,2)

    def test_feature_clock_and_schema(self):
        d=self.add_batch(120000)
        for key,value in (("X0",[0.]*8),("L1",[]),("timestamp_ms",60000)):
            mutated={**d,"features":{**d["features"],key:value}}
            with self.assertRaises(ValueError):
                v._action(120000,zlib.compress(encode(mutated)),120000)
        self.assertEqual(v._action(120000,zlib.compress(encode(d)),120000),d)

    def test_no_read_through_changed_generation(self):
        self.reader.read()
        mark=self.base/"generation.json"
        mark.write_bytes(encode({"folder":"fixture","signature_sha256":"0"*64}))
        with self.assertRaisesRegex(ValueError,"signature mismatch"):
            self.reader.read()
        mark.unlink()
        mark.symlink_to(self.file)
        with self.assertRaisesRegex(ValueError,"Unsafe journal path"):
            self.reader.read()

    def test_missing_wal_sidecars_cannot_be_created(self):
        self.writer.close()
        for suffix in ("-shm","-wal"):
            self.assertFalse(Path(str(self.file)+suffix).exists())
        with self.assertRaisesRegex(ValueError,"WAL sidecars unavailable"):
            self.reader.read()
        for suffix in ("-shm","-wal"):
            self.assertFalse(Path(str(self.file)+suffix).exists())

    def test_page_verifier_detects_wrong_values(self):
        self.add_batch(120000)
        s=self.reader.read()
        render=v.display
        def wrong(*args,**kwargs):
            screen=render(*args,**kwargs)
            if args[4]=="inputs":
                screen.put(22,2,"CORRUPTED")
            return screen
        with patch.object(v,"display",wrong),self.assertRaisesRegex(ValueError,"field"):
            verify_vqr.verify_pages(s,120050)


if __name__=="__main__":
    unittest.main()
