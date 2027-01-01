import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'source'))
import recover_capture as r


def record(at, message, manager=False):
    data = {"_BOOT_ID":"fixture","__MONOTONIC_TIMESTAMP":str(at),"MESSAGE":message}
    if manager:
        data.update(_COMM="systemd",USER_UNIT=r.UNIT,USER_INVOCATION_ID="last")
    else:
        data.update(_SYSTEMD_USER_UNIT=r.UNIT,_SYSTEMD_INVOCATION_ID="last")
    return data


class CaptureRecovery(unittest.TestCase):
    def setUp(self):
        self.rows = [record(12,"Started "+r.UNIT+" - recorder",True),record(15,"RuntimeError: capture headroom"),
                     record(20,r.UNIT+": Start request repeated too quickly.",True)]
    def test_native_cooldown_and_duplicate_notices(self):
        self.assertIsNone(r.denial_for_health_exit(self.rows,"last",24,cooldown=5))
        self.assertEqual(r.denial_for_health_exit(self.rows+[record(24,self.rows[-1]["MESSAGE"],True)],"last",25,cooldown=5),20)
    def test_uncertain_evidence_holds(self):
        for rows in (self.rows[:2],self.rows[1:],self.rows[::-1],self.rows+[record(27,"ValueError: sqlite journal")],
                     [self.rows[0],record(15,"RuntimeError: capture clock regression"),self.rows[-1]],
                     [*self.rows,dict(self.rows[-1],_BOOT_ID="different")]):
            self.assertIsNone(r.denial_for_health_exit(rows,"last",1000,cooldown=5))
        self.assertIsNone(r.denial_for_health_exit(self.rows,"other",1000,cooldown=5))
    def test_rate_budget(self):
        self.assertTrue(r.budget([],100000))
        self.assertFalse(r.budget([99000,99900],100000))
        self.assertFalse(r.budget([20000,30000,50000,70000],100000))
        self.assertFalse(r.budget([100001],100000))
    def test_manual_stop_never_rearmed(self):
        s=dict(Id=r.UNIT,ActiveState="inactive",SubState="dead")
        self.assertFalse(r.failed(s))


if __name__=="__main__":
    unittest.main()
