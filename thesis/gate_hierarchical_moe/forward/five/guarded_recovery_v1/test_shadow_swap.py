"""Synthetic resource policy rehearsal only."""
from dataclasses import replace
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parent))
from shadow_swap import Observation, ShadowGuard

QUIET = Observation(0,0,0,6*1024**2,(0,0),(0,0),(),(),True,False)
PULSE = replace(QUIET,seconds=2,swap_in_bytes=4096, alerts=("swap_activity",),matching_child_veto=True)


class Shadow(unittest.TestCase):
    def start(self):
        guard = ShadowGuard()
        self.assertEqual(guard.observe(QUIET),"existing admission checks")
        return guard

    def test_isolated_pulse_requires_three_clean_observations(self):
        guard = self.start()
        self.assertEqual(guard.observe(PULSE),"collect with entries blocked")
        for t in (4,6,8,9.999):
            self.assertEqual(guard.observe(replace(QUIET,seconds=t)),"collect with entries blocked")
        self.assertEqual(guard.observe(replace(QUIET,seconds=10)),"existing admission checks")
        self.assertEqual(guard.observe(replace(PULSE,seconds=12)),"drain")
        self.assertEqual(guard.observe(replace(QUIET,seconds=14)),"drain")

    def test_untolerated_conditions_drain_on_first_observation(self):
        for changes in (dict(matching_child_veto=False),dict(swap_in_bytes=32769),
                        dict(swap_out_bytes=4096),dict(swap_in_bytes=-1),dict(io_psi=(0,5)),
                        dict(memory_psi=(5,0)),dict(memory_psi=(0,1)),dict(available_kib=4194303),
                        dict(seconds=5),dict(seconds=0),dict(lifecycle_and_feed_verified=False),
                        dict(alerts=("swap_activity","disk_headroom")),dict(warnings=("memory",)),
                        dict(io_psi=(float("nan"),0)),dict(alerts=())):
            with self.subTest(changes=changes):
                self.assertEqual(self.start().observe(replace(PULSE,**changes)),"drain")
        self.assertEqual(ShadowGuard().observe(PULSE),"drain")

    def test_three_fast_polls_cannot_reopen_admission(self):
        guard=self.start()
        self.assertEqual(guard.observe(PULSE),"collect with entries blocked")
        for t in (2.1,2.2,2.3):
            self.assertEqual(guard.observe(replace(QUIET,seconds=t)),"collect with entries blocked")

    def test_spacing_and_upper_bound(self):
        guard=self.start()
        self.assertEqual(guard.observe(replace(PULSE,swap_in_bytes=32768)),"collect with entries blocked")
        for t in (4,6,8,10,12):
            guard.observe(replace(QUIET,seconds=t))
        self.assertEqual(guard.observe(replace(PULSE,seconds=14)),"collect with entries blocked")

if __name__=="__main__":
    unittest.main()
