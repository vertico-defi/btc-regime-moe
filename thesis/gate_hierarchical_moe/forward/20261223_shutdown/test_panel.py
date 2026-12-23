"""Portable terminal layout and account-state tests."""
import copy
import re
import unittest

if __package__:
    from .panel import render
    from .account import Account
else:
    from panel import render
    from account import Account


def snapshot():
    t = 1735689600000
    quote = dict(t=t + 187, recv=t + 193, bid="100.00", ask="100.20", mid="100.10")
    f = dict(log_v=-6., T=1.2, Z=1., J=-.5, R=-1., I=1., D=1.)
    forecast = dict(p=.6, b=.2, cut=.076489, call=1, reason="ENTER",
                    h=[.1,.2,.3,1.,1.], weights=[.25]*4, experts=[.6]*4,
                    up=.12, down=.08, neither=.8)
    arms = ["F","A","N","S","Nj","Aj"]
    states = {}
    forecasts = {}
    for arm, side in zip(arms, [0,-1,1,1,-1,0]):
        acct = Account()
        acct.step(t, "100", side)
        acct.step(t+100, "100")
        states[f"{arm}.42"] = acct.snapshot(quote["mid"])
        forecasts[f"{arm}.42"] = forecast
    return dict(mode="PAPER", t=t+200, status="READY", decision_ms=t, quote=quote,
                arms=arms, seeds=[42], forecasts=forecasts, accounts=states, streak=18001,
                received=9999, missed=2, reconnects=1, features=f,
                events=["00:00:00.1 N.42 BUY OPEN", "00:00:00.1 A.44 SELL SHORT"])


class PanelTests(unittest.TestCase):
    def test_account_and_forecast(self):
        s = snapshot()
        before = copy.deepcopy(s)
        screen = render(s, color=False)
        self.assertEqual(s, before)
        for word in ("PAPER", "NO ORDERS", "2025-01-01 00:00:00.200 UTC", "Lag 6ms", "Age 13ms",
                     "10,010.00", "9,990.00", "FLAT", "LONG", "SHORT", "BUY OPEN", "SELL SHORT",
                     "Entry 100.000", "Low 99.500", "High 100.500", "Expiry 00:10:00 UTC",
                     "Down first 8.00%", "Neither 80.00%", "N.42 BUY OPEN", "E4 60.0% / 25.0%"):
            self.assertIn(word, screen)
        self.assertNotIn("A.44 SELL SHORT", screen)
        self.assertLessEqual(len(screen.splitlines()), 24)

    def test_missing_marks_and_pending(self):
        s = snapshot()
        s.update(quote=None, forecasts={}, status="DATA GAP", features=None, streak=0)
        s["accounts"]["N.42"].update(equity=None, unrealized=None, pending="RECOVERY EXIT", gross_return=None)
        text = render(s, color=False)
        row = next(r for r in text.splitlines() if r.startswith(">N "))
        self.assertIn("RECOVERY EXIT", row)
        self.assertNotIn("10,010.00", row)
        self.assertIn("No usable quote", text)
        self.assertIn("No decision available", text)

    def test_width_and_terminal_safety(self):
        s = snapshot()
        s["events"].append("event\x1b[2J\n\r\x07")
        for width in (20, 45, 54, 60, 72, 80, 90, 106, 112, 120, 144):
            simple = render(s, width=width, color=False)
            with_color = render(s, width=width)
            self.assertNotIn("\x1b", simple)
            self.assertNotIn("\x07", simple)
            self.assertEqual(simple, re.sub(r"\x1b\[[0-9;]*m", "", with_color))
            self.assertTrue(all(len(line) <= width for line in simple.splitlines()))

    def test_feed_and_warmup(self):
        feed = render(dict(mode="FEED ONLY", status="WARMUP", streak=22), color=False)
        self.assertIn("FEED ONLY", feed)
        self.assertIn("22/18,001", feed)
        self.assertNotIn("PAPER ACCOUNTS", feed)
        self.assertIn("No paper accounts", render(snapshot(), seed=44))
        self.assertIn("unavailable", render(snapshot(), focus="foo"))


if __name__ == "__main__":
    unittest.main()
