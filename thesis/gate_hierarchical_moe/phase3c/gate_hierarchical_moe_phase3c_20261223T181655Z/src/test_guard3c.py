"""Isolated synthetic OS metadata and controlled subprocess tests only."""
import fcntl
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch, Mock

import guard3c as g


class GuardTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.proc = self.root / "fake_proc"
        self.proc.mkdir()
        (self.root / "logs").mkdir()

    def stub(self, ticks=123):
        p = self.proc/"123"
        p.mkdir(exist_ok=True)
        fields = ["S", "1", "123", "123"]+["0"]*15+[str(ticks)]
        (p/"stat").write_text("123 (paper x) " + " ".join(fields))

    def test_metadata_only_and_pressure(self):
        self.stub()
        live = self.root / "gate_moe_forward"
        (live / "paper_state").mkdir(parents=True)
        panel = live/"paper_state/panel.json"
        panel.write_bytes(b"synthetic panel should never be read")
        (self.proc/"123/cmdline").write_bytes(b"python\0monitor.py\0paper\0")
        (self.proc/"123/cwd").symlink_to(live)
        (self.proc/"meminfo").write_text("MemAvailable: 10000000 kB\n")
        swap = self.proc/"vmstat"
        swap.write_text("pswpin 1\npswpout 2\n")
        pressure = self.proc/"pressure"
        pressure.mkdir()
        for name in ("io","memory"):
            (pressure/name).write_text("some avg10=0.1\nfull avg10=0.1\n")
        probe = g.Probe(self.root, self.root, self.proc)
        oldopen = Path.open
        def checked(p, *a, **k):
            self.assertNotEqual(p, panel)
            return oldopen(p,*a,**k)
        with patch.object(g,"service",return_value=("active",123)), \
             patch.object(g.shutil,"disk_usage",return_value=Mock(free=20*g.GIB)), \
             patch.object(Path,"open",checked):
            self.assertEqual(probe.read()["alerts"], [])
            self.stub(ticks=456)
            self.assertIn("paper_identity_changed",probe.read()["alerts"])
            swap.write_text("pswpin 2\npswpout 2\n")
            self.assertIn("swap_activity",probe.read()["alerts"])
            (pressure/"io").write_text("some avg10=50\nfull avg10=6\n")
            self.assertIn("io_pressure",probe.read()["alerts"])
            os.utime(panel, (1,1))
            self.assertIn("missing_or_stale_panel_stat",probe.read()["alerts"])
            panel.unlink()
            self.assertIn("missing_or_stale_panel_stat",probe.read()["alerts"])
            (self.proc/"123/cmdline").write_bytes(b"python\0monitor.py\0view\0")
            self.assertIn("paper_process_unconfirmed",probe.read()["alerts"])

    def test_wait_pause_resume_then_exit(self):
        probe, journal, launch = Mock(), Mock(), Mock()
        probe.read.side_effect = ({"alerts":["pressure"] if skip else []}
                                  for skip in [1,0,0,0,1,1,0,0,0,0])
        launch.return_value.poll.side_effect = [None]*6+[0,0]
        with patch.object(g, "_signal_owned",return_value=True) as owned, patch.object(g.time, "sleep"):
            self.assertEqual(g.monitor(probe, journal, launch, lambda:False),0)
        self.assertEqual([x.args[1] for x in owned.call_args_list],[signal.SIGSTOP,signal.SIGCONT])
        self.assertEqual(launch.call_count,1)
        states = [x.args[0] for x in journal.save.call_args_list]
        self.assertEqual(states, ["waiting","checking","checking","prelaunch","running",
                                  "paused","paused","paused","paused","running","exited"])

    def test_unrelated_or_reused_pid_refused(self):
        p = Mock(pid=99999,birth=1)
        p.poll.return_value=None
        i = dict(parent=os.getpid(),ticks=2,session=p.pid,group=p.pid)
        with patch.object(g,"identity",return_value=i), patch.object(os,"killpg") as send:
            with self.assertRaises(RuntimeError):
                g._signal_owned(p,signal.SIGSTOP)
            i.update(parent=1,ticks=1)
            with self.assertRaises(RuntimeError):
                g._signal_owned(p,signal.SIGSTOP)
            send.assert_not_called()

    @unittest.skipUnless(sys.platform=="linux", "Linux worker lifecycle")
    def test_exclusive_lock_and_real_private_child(self):
        with g._open(self.root/"guard.lock") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            with g._open(self.root/"guard.lock") as second:
                with self.assertRaises(BlockingIOError):
                    fcntl.flock(second,fcntl.LOCK_EX | fcntl.LOCK_NB)
            code = ("import os,time;from pathlib import Path;"
                    "Path('mark').write_text(os.environ['PHASE3C_GUARD_PID']);time.sleep(30)")
            p = g._launch([sys.executable, "-B", "-c", code], self.root, lock.fileno(), [])
            try:
                for _ in range(150):
                    if (self.root/"mark").exists() and (self.root/"mark").stat().st_size:
                        break
                    time.sleep(.01)
                self.assertEqual((self.root/"mark").read_text(), str(os.getpid()))
                self.assertEqual(os.getsid(p.pid),p.pid)
                self.assertGreaterEqual(os.getpriority(os.PRIO_PROCESS,p.pid),15)
                self.assertTrue(g._signal_owned(p,signal.SIGSTOP))
                for _ in range(100):
                    if g.identity(p.pid)["state"] == "T":
                        break
                    time.sleep(.01)
                self.assertEqual(g.identity(p.pid)["state"],"T")
                self.assertTrue(g._signal_owned(p,signal.SIGCONT))
            finally:
                g._finish(p)
            self.assertIsNotNone(p.poll())

    def test_launch_location_and_symlinks(self):
        kit = self.root / "kit"
        kit.mkdir()
        (kit/"src").mkdir()
        (kit/"src"/g.PROGRAM).symlink_to(Path(__file__).resolve())
        with self.assertRaisesRegex(ValueError, "unsafe program path"):
            g.start(self.root, self.root.parent, kit, "run")
        with self.assertRaisesRegex(ValueError, "unsafe historical"):
            g.start(self.root, self.root.parent, self.root.parent, "run")
        self.assertEqual(g.TASKS["report"], "report")

    def test_status_is_passive_and_trace_is_separate(self):
        self.assertEqual(g.current(self.root)["state"],"not_started")
        with patch("builtins.print"):
            j=g.Journal(self.root,"run",True)
            j.save("checking",{"alerts":[]},None)
            j.save("waiting",{"alerts":["disk_headroom"]},None)
            g.Journal(self.root,"trace",True).save("exited",{"alerts":[]},None,0)
        self.assertTrue(g.current(self.root)["supervisor_present"])
        self.assertEqual(g.current(self.root)["state"],"waiting")
        self.assertEqual(json.loads((self.root/"trace_operational.json").read_text())["state"],"exited")
        self.assertEqual(len((self.root/"logs/health.jsonl").read_text().splitlines()),2)


if __name__ == "__main__":
    unittest.main()
