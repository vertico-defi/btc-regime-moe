"""One independent gross midpoint paper account, with no network or order API.

The caller supplies 100 ms UTC slots and an optional already-screened signal
after applying the decision clock, data eligibility and any calendar guard.
The balance is realized wealth. While holding, the quantity is fixed and only
marked equity moves. Synthetic shorts, no fees, funding, spread or slippage.
"""

from decimal import Decimal, InvalidOperation, localcontext
import math
import operator


TICK = 100
HORIZON = 600_000


def _price(value):
    """Keep written decimals for barrier checks, floats for account arithmetic."""
    if value is None or isinstance(value, bool):
        return None
    try:
        p = Decimal(str(value))
        if p.is_finite() and p > 0 and math.isfinite(float(p)) and float(p) > 0:
            return p
    except (InvalidOperation, TypeError, ValueError, OverflowError):
        pass
    return None


def _slot(t):
    if isinstance(t, bool):
        raise ValueError("invalid timestamp")
    t = operator.index(t)
    if t < 0 or t % TICK:
        raise ValueError("expected a 100 ms UTC slot")
    return t


def _crossing(p, entry):
    # Cross-multiply to avoid rounding an inclusive half-percent barrier.
    with localcontext() as ctx:
        ctx.prec = max(28, len(p.as_tuple().digits) + 4, len(entry.as_tuple().digits) + 4)
        return 1 if p * 200 >= entry * 201 else (-1 if p * 200 <= entry * 199 else 0)


class Account:
    """A synthetic account. All times are integer milliseconds."""

    def __init__(self, start=10000.0):
        if isinstance(start, bool) or not math.isfinite(start) or start <= 0:
            raise ValueError("starting balance must be positive and finite")
        self.start = self.cash = self.peak = float(start)
        self.position = self.trades = self.turnover = self.pending_side = 0
        self.qty = self.max_drawdown = 0.0
        self.entry = self.entry_text = self.entry_ms = None
        self.pending_reason = self.gap_ms = self.last_ms = None
        self.halted = False
        self.last_action = "NONE"

    @property
    def expiry_ms(self):
        return self.entry_ms + HORIZON if self.position else None

    def _pnl(self, p):
        if not self.position:
            return 0.0
        return None if p is None else self.qty * (float(p) - self.entry)

    def snapshot(self, mid):
        """A missing midpoint never produces a fabricated mark while exposed."""
        pnl = self._pnl(_price(mid))
        equity = self.cash + pnl if pnl is not None else None
        if self.halted:
            pending = "HALTED"
        elif self.gap_ms is not None:
            pending = "RECOVERY EXIT"
        elif self.pending_reason:
            pending = "EXIT " + self.pending_reason.upper()
        elif self.pending_side:
            pending = "OPEN LONG" if self.pending_side > 0 else "OPEN SHORT"
        else:
            pending = ""
        return dict(position=self.position, cash=self.cash, equity=equity,
                    unrealized=pnl, entry=self.entry, trades=self.trades,
                    pending=pending, last_action=self.last_action, qty=self.qty,
                    turnover=self.turnover, entry_ms=self.entry_ms, expiry_ms=self.expiry_ms,
                    halted=self.halted, max_drawdown=self.max_drawdown,
                    gross_return=equity / self.start - 1 if equity is not None else None)

    def _missing(self, t, events):
        if self.pending_side:
            events.append(dict(t=t, event="cancel_entry", side=self.pending_side))
            self.pending_side = 0
            self.last_action = "CANCEL"
        if self.position and self.gap_ms is None:
            self.gap_ms = t
            events.append(dict(t=t, event="gap_start", side=self.position,
                               interrupted_exit=self.pending_reason))
            self.pending_reason = None

    def step(self, t, mid, signal=None):
        """Consume a grid slot. Return JSON-compatible events in time order.

        Supply mid as float or, preferably, a decimal string or Decimal from
        the original bid and ask. Missing slots count as unavailable marks.
        Signal is None on non-decisions or -1, 0, +1 (short, abstain, long).
        """
        t = _slot(t)
        if self.last_ms is not None and t <= self.last_ms:
            raise ValueError("out-of-order or duplicate account slot")
        if signal is not None:
            if isinstance(signal, bool) or signal not in (-1, 0, 1):
                raise ValueError("signal must be -1, 0, 1 or None")
            signal = int(signal)
        if self.halted:
            raise RuntimeError("paper account halted at nonpositive equity")
        events = []
        if self.last_ms is not None and t > self.last_ms + TICK:
            self._missing(self.last_ms + TICK, events)
        self.last_ms = t
        p = _price(mid)
        if p is None:
            self._missing(t, events)
            return events
        price = float(p)
        if self.position:
            pnl = self._pnl(p)
            equity = self.cash + pnl
            self.peak = max(self.peak, equity)
            self.max_drawdown = max(self.max_drawdown, 1 - equity / self.peak)
            if equity <= 0:
                self.halted = True
                self.last_action = "HALT"
                events.append(dict(t=t, event="halt", reason="nonpositive_equity",
                                   equity=equity, side=self.position, price=price))
                return events
            if self.gap_ms is not None or self.pending_reason:
                reason = "gap" if self.gap_ms is not None else self.pending_reason
                self.last_action = "SELL CLOSE" if self.position > 0 else "BUY COVER"
                events.append(dict(t=t, event="exit", action=self.last_action,
                                   side=self.position, price=price, reason=reason,
                                   entry=self.entry, entry_ms=self.entry_ms,
                                   unmarked_slots=(t - self.gap_ms) // TICK if self.gap_ms is not None else 0,
                                   pnl=pnl, gross_return=pnl / self.cash, equity=equity))
                self.cash = equity
                self.trades += 1
                self.turnover += 1
                self.qty = 0.0
                self.position = 0
                self.entry = self.entry_text = self.entry_ms = None
                self.pending_reason = self.gap_ms = None
                return events  # no re-entry on a closing tick
            crossing = _crossing(p, Decimal(self.entry_text))
            if crossing or t >= self.expiry_ms:
                self.pending_reason = "hit" if crossing else "timeout"
                events.append(dict(t=t, event="exit_signal", side=self.position,
                                   reason=self.pending_reason, crossing=crossing,
                                   price=price, due_ms=t + TICK))
            return events  # ignore new signals while exposed
        if self.pending_side:
            self.position, self.pending_side = self.pending_side, 0
            self.qty = self.position * self.cash / price
            self.entry, self.entry_text, self.entry_ms = price, str(p), t
            self.last_action = "BUY OPEN" if self.position > 0 else "SELL SHORT"
            self.turnover += 1
            events.append(dict(t=t, event="entry", action=self.last_action, side=self.position,
                               price=price, qty=self.qty, equity=self.cash, expiry_ms=self.expiry_ms))
        elif signal:
            self.pending_side = signal
            events.append(dict(t=t, event="signal", side=signal, due_ms=t + TICK))
        return events

    def to_dict(self):
        """Save alongside the last consumed market timestamp atomically."""
        return dict(version=1, **vars(self))

    @classmethod
    def from_dict(cls, state):
        """Restore a trusted local snapshot; reject inconsistent account state."""
        obj = cls()
        if set(state) != set(obj.to_dict()) or state.get("version") != 1:
            raise ValueError("incompatible account snapshot")
        for key in vars(obj):
            setattr(obj, key, state[key])
        if obj.last_ms is not None:
            _slot(obj.last_ms)
        valid = (
            type(obj.halted) is bool and isinstance(obj.last_action, str)
            and all(type(x) in (float, int) and math.isfinite(x) for x in
                    (obj.start, obj.cash, obj.peak, obj.qty, obj.max_drawdown))
            and 0 < obj.start <= obj.peak and 0 < obj.cash <= obj.peak
            and obj.max_drawdown >= 0
            and all(type(x) is int for x in (obj.position, obj.pending_side, obj.trades, obj.turnover))
            and obj.position in (-1, 0, 1) and obj.pending_side in (-1, 0, 1)
            and obj.trades >= 0 and obj.turnover == 2 * obj.trades + abs(obj.position)
            and obj.pending_reason in (None, "hit", "timeout")
            and (obj.last_ms is not None or not (obj.turnover or obj.pending_side))
        )
        if not valid:
            raise ValueError("invalid account snapshot")
        if obj.position:
            p = _price(obj.entry_text)
            if (obj.pending_side or p is None or obj.entry != float(p)
                    or obj.qty != obj.position * obj.cash / obj.entry
                    or obj.entry_ms is None or _slot(obj.entry_ms) > obj.last_ms
                    or (obj.gap_ms is not None and
                        (obj.pending_reason or not obj.entry_ms < _slot(obj.gap_ms) <= obj.last_ms))):
                raise ValueError("inconsistent open position")
        elif (obj.qty or obj.halted or any(x is not None for x in
                (obj.entry, obj.entry_text, obj.entry_ms, obj.gap_ms, obj.pending_reason))):
            raise ValueError("inconsistent flat position")
        return obj
