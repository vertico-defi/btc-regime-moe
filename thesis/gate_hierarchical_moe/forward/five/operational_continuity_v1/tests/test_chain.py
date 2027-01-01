"""Synthetic journal records reproduce drain, start failures and a separate manager denial."""
import json
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'source'))
from chain import classify, UNIT, PREFIX


def history():
    rows=[]
    def add(inv, msg, manager=False):
        r=dict(_BOOT_ID='boot',__MONOTONIC_TIMESTAMP=str(len(rows)+1),MESSAGE=msg)
        if manager:r.update(_COMM='systemd',USER_UNIT=UNIT,USER_INVOCATION_ID=inv)
        else:r.update(_SYSTEMD_USER_UNIT=UNIT,_SYSTEMD_INVOCATION_ID=inv)
        rows.append(r)
    inv='first'
    add(inv,'Started '+UNIT, True)
    add(inv,json.dumps(dict(status='active_paper_clean_drain',last_timestamp_ms=1000)))
    add(inv,PREFIX+repr(['paper_process_unconfirmed','missing_or_stale_panel_stat','handover_authorization_unverified']))
    for inv in ('second','third'):
        add(inv,'Started '+UNIT,True)
        add(inv,' self.frozen()')
        add(inv,' matching_writers(PUBLISHER')
        add(inv,"PermissionError: [Errno 13] Permission denied: '/proc/123/cwd'")
    for _ in range(2):add(inv,UNIT+': Start request repeated too quickly.',True)
    return rows

class Chain(unittest.TestCase):
    def test_grouping_and_earliest_denial(self):
        rows=history()
        found=classify(rows,'third',100)
        self.assertEqual((found['origin'],found['checkpoint'],found['denial']),('first',1000,len(rows)-1))
    def test_ownership_or_checkpoint_uncertain(self):
        rows=history()
        self.assertIsNone(classify(rows[0:1]+rows[2:],'third',100))
        rows[-3]=dict(rows[-3],MESSAGE='ValueError: unexpected fault')
        self.assertIsNone(classify(rows,'third',100))
    def test_chronology(self):
        rows=history()
        self.assertIsNone(classify(rows[::-1],'third',100))
        self.assertIsNone(classify(rows[:-1]+[dict(rows[-1],_BOOT_ID='previous')],'third',100))
        self.assertIsNone(classify(rows,'second',100))

if __name__=='__main__':unittest.main()
