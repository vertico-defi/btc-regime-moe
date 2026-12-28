"""Exercise the unmodified legacy engine and final-checkpoint guard on synthetic quotes.

No live service, journal, feed, account record or model checkpoint is accessed.
This test demonstrates a race; it does not authorize or implement retirement.
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT.parent / 'gate_moe_forward'))
sys.path.insert(1, str(ROOT / 'src'))
from stream import Engine, WARM
from legacy_boundary_check import assess
from retirement_window import assess as window


class SyntheticModel:
    arms = ('F', 'A', 'N', 'S', 'Aj', 'Nj')
    seeds = (42, 43, 44)

    def predict(self, features, seed):
        return .8, .2, None, {arm: {'p': .8} for arm in self.arms}


class BoundaryTest(unittest.TestCase):
    def make_engine(self):
        model = SyntheticModel()
        engine = Engine(model)
        engine.last = 59900
        engine.streak = WARM - 1
        engine.minutes.extend([100.0] * 30)
        for account in engine.accounts.values():
            account.step(59900, '100')
        signature = {'schema': 1, 'mode': 'PAPER', 'fees': 0,
                     'arms': list(model.arms), 'seeds': list(model.seeds)}
        return engine, signature

    def test_inflight_decision_invalidates_prior_flat_checkpoint(self):
        engine, signature = self.make_engine()
        before = assess(signature, engine.persist(), 59900, 59900)
        self.assertTrue(before['flat_no_pending'])
        quote = {'t': 60000, 'recv': 60000, 'mid': '100'}
        action, events = engine.tick(60000, quote, wall=lambda: 60001)
        after = assess(signature, engine.persist(), 60000, 60001)
        self.assertTrue(action['on_time'])
        self.assertEqual(len(events), 18)
        self.assertEqual(after['pending_accounts'], 18)
        self.assertFalse(after['flat_no_pending'])
        self.assertFalse(window(before, 59900)['safe_window'])

    def test_late_decision_does_not_create_new_pending_entries(self):
        engine, signature = self.make_engine()
        action, _ = engine.tick(60000, {'t': 60000, 'recv': 60000, 'mid': '100'}, wall=lambda: 60100)
        after = assess(signature, engine.persist(), 60000, 60100)
        self.assertFalse(action['on_time'])
        self.assertTrue(after['flat_no_pending'])


if __name__ == '__main__':
    unittest.main()
