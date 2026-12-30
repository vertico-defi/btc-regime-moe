from contextlib import ExitStack
import json
from pathlib import Path
import sys
import sqlite3
import zlib
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import recover

INV = "a" * 32
UNIT = recover.c.UNIT


def incident(alerts):
    child = {"_SYSTEMD_USER_UNIT": UNIT, "_SYSTEMD_INVOCATION_ID": INV}
    return [
        {**child, "__MONOTONIC_TIMESTAMP": "1", "MESSAGE": json.dumps({"status": "active_paper_clean_drain", "last_timestamp_ms": 100})},
        {**child, "__MONOTONIC_TIMESTAMP": "2", "MESSAGE": recover.GUARD_PREFIX + repr(alerts)},
        {"_COMM": "systemd", "USER_UNIT": UNIT, "USER_INVOCATION_ID": INV, "__MONOTONIC_TIMESTAMP": "3", "MESSAGE": UNIT + ": Start request repeated too quickly."}
    ]


class Recovery(unittest.TestCase):
    def test_limit_and_clean_guard_exit(self):
        rows = incident(["swap_activity"])
        now = 3600000003
        self.assertEqual(recover.clean_limited_incident(rows, INV, now), 100)
        self.assertIsNone(recover.clean_limited_incident(rows, INV, now - 1))
        self.assertIsNone(recover.clean_limited_incident(rows, "b" * 32, now))
        self.assertIsNone(recover.clean_limited_incident(rows[1:], INV, now))
        self.assertIsNone(recover.clean_limited_incident(rows[:-1], INV, now))
        self.assertIsNone(recover.clean_limited_incident(incident(["lost_ownership"]), INV, now))
        self.assertIsNone(recover.clean_limited_incident(incident(["swap_activity","lost_ownership"]), INV, now))
        self.assertEqual(recover.clean_limited_incident(incident(sorted(recover.HEARTBEAT)), INV, now), 100)
        rows[-1]["_COMM"] = "python"
        self.assertIsNone(recover.clean_limited_incident(rows, INV, now))

    def test_cooldown_is_observable_and_cannot_dispatch_early(self):
        rows = incident(["swap_activity"])
        now = 3600000002
        verdict = recover.assess_incident(rows, INV, now)
        self.assertEqual((verdict.reason, verdict.checkpoint, verdict.remaining_us), ("cooldown", None, 1))
        self.assertEqual(recover.assess_incident(rows[:-1], INV, now).reason, "incident evidence unmatched")
        with patch.object(recover.c, "show", return_value={"InvocationID": INV}), \
                patch.object(recover, "eligible", return_value=True), patch.object(recover, "read_log", return_value=rows), \
                patch.object(recover.time, "monotonic_ns", return_value=now*1000), \
                patch.object(recover, "report") as report, patch.object(recover.c, "ctl") as start:
            recover.run()
            self.assertIn("1s remaining",report.call_args.args[1])
            self.assertEqual(report.call_args.args[0],INV)
            start.assert_not_called()

    def test_healthy_or_manual_stop_never_dispatch(self):
        for state in ("active", "inactive", "activating", "deactivating"):
            with patch.object(recover.c, "show", return_value={"Id": UNIT, "ActiveState": state}), patch.object(recover, "read_log") as logs, patch.object(recover.c, "ctl") as start:
                recover.run()
                logs.assert_not_called()
                start.assert_not_called()

    def test_enrollment_matches_existing_decision_and_cohort(self):
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        db.executescript("create table cohort_plans(id,digest,payload); create table decisions(t,payload)")
        roster = ["VOL", "NET", "FIX", "GATE", "REG"]
        cohort = dict(t0=60000, roster=roster)
        plan = dict(cohort_id="five", initial_wealth=10000, roster=roster)
        db.execute("insert into cohort_plans values(?,?,?)",
                   ("five", recover.c.digest(plan), json.dumps(plan)))
        state = dict(timestamp_ms=100000, cohort_index={"five":cohort},
                     accounts={json.dumps(["five",k],separators=(",",":")):{} for k in roster})
        decision = dict(timestamp_ms=60000, enrolled=["five"], predictions=dict.fromkeys(roster))
        db.execute("insert into decisions values(?,?)", (60000,zlib.compress(json.dumps(decision).encode())))
        recover.validate_cohort(db, state)
        with self.assertRaisesRegex(RuntimeError, "identity differs"):
            recover.validate_cohort(db, {**state,"accounts":{"foreign":{}}})
        with self.assertRaisesRegex(RuntimeError, "decision missing"):
            recover.validate_cohort(db, {**state,"cohort_index":{"five": {**cohort,"t0":99900}}})
        db.execute("update cohort_plans set digest='wrong'")
        with self.assertRaisesRegex(RuntimeError, "identity differs"):
            recover.validate_cohort(db, state)

    def test_dispatch_once_after_quiet_window_only(self):
        for disturbed in (True, False):
            with self.subTest(disturbed=disturbed), tempfile.TemporaryDirectory() as temp, ExitStack() as stack:
                root = Path(temp)
                unit = root / ".config/systemd/user" / UNIT
                unit.parent.mkdir(parents=True)
                unit.write_text("synthetic unit")
                grant = SimpleNamespace(plan={"supervisor_sha256":recover.c.sha(unit)}, fingerprint="fixture")
                current = dict(Id=UNIT, ActiveState="failed", SubState="failed", MainPID="0",
                               UnitFileState="enabled", LoadState="loaded", Restart="on-failure",
                               NeedDaemonReload="no", Job="", DropInPaths="", InvocationID=INV,
                               FragmentPath=str(unit))
                probe = Mock()
                quiet = dict(service_state="inactive",monitor_count=0,warnings=[],alerts=[])
                probe.read.side_effect = [quiet]*12 + [{**quiet,"alerts":["swap_activity"]}] if disturbed else [quiet]*25
                ready = SimpleNamespace(probe=probe)
                stack.enter_context(patch.dict(sys.modules, {"lifecycle_readiness":SimpleNamespace(Readiness=lambda:ready)}))
                stack.enter_context(patch.object(Path, "home", return_value=root))
                stack.enter_context(patch.object(recover, "HERE", root))
                stack.enter_context(patch.object(recover.c, "show", return_value=current))
                stack.enter_context(patch.object(recover.c, "Grant", return_value=grant))
                stack.enter_context(patch.object(recover, "read_log", return_value=incident(["swap_activity"])))
                stack.enter_context(patch.object(recover.time, "monotonic_ns", return_value=3600000003000))
                pauses = stack.enter_context(patch.object(recover.time, "sleep"))
                validate = stack.enter_context(patch.object(recover, "validate_recovery"))
                start = stack.enter_context(patch.object(recover.c, "ctl"))
                stack.enter_context(patch("builtins.print"))
                recover.run()
                receipt = root / "attempts" / INV
                if disturbed:
                    self.assertFalse(receipt.exists())
                    start.assert_not_called()
                else:
                    self.assertEqual(validate.call_count, 2)
                    self.assertEqual(pauses.call_count, 24)
                    self.assertTrue(all(call.args == (5,) for call in pauses.call_args_list))
                    self.assertEqual(json.loads(receipt.read_bytes())["checkpoint_ms"],100)
                    recover.run()
                    start.assert_called_once_with("--job-mode=fail","start",UNIT)

    def test_disabled_or_changed_unit(self):
        state = dict(Id=UNIT, ActiveState="failed", SubState="failed", MainPID="0", UnitFileState="enabled", LoadState="loaded", Restart="on-failure", NeedDaemonReload="no", Job="", DropInPaths="", InvocationID=INV)
        self.assertTrue(recover.eligible(state))
        for key, value in (("MainPID","123"),("Job","42"),("UnitFileState","disabled"),("DropInPaths","foreign.conf"),("InvocationID",""),("NeedDaemonReload","yes")):
            self.assertFalse(recover.eligible({**state,key:value}))


if __name__ == "__main__":
    unittest.main()
