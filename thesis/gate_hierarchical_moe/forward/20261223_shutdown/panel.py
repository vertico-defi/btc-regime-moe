"""Pure, bounded-width renderer for terminal snapshots of the paper monitor."""
from datetime import datetime, timezone
import math
import re


# Deliberately use one-column printable characters. Text from a feed, event,
# log or snapshot must never inject terminal control sequences.
def _safe(v):
    return "".join(c if " " <= c <= "~" else "?" for c in str(v))


def _fmt(number, spec=",.2f"):
    try:
        n = float(number)
        if math.isfinite(n):
            return format(0.0 if n == 0 else n, spec)
    except (ValueError, TypeError, OverflowError):
        pass
    return "--"


def _clock(t, full=False):
    if t is None:
        return "--"
    stamp = datetime.fromtimestamp(t // 1000, tz=timezone.utc)
    if full:
        return stamp.strftime("%Y-%m-%d %H:%M:%S") + f".{t % 1000:03d} UTC"
    return stamp.strftime("%H:%M:%S") + " UTC"


def _delta(later, earlier):
    if later is None or earlier is None:
        return "--"
    ms = later - earlier
    return f"{ms}ms" if abs(ms) < 1000 else f"{ms / 1000:.2f}s"


def render(state, seed=42, focus="N", width=112, color=True):
    """Return one frame, without clearing the terminal or moving its cursor.

    Signals describe the most recent decision. Only the account columns
    describe current exposure and actual simulated fills. Lag is signed
    receiver minus exchange time, affected by clock error and transport.
    """
    width = max(1, int(width))
    lines = []
    head = "1;96"
    label = "1;36"
    muted = "90"
    warning = "1;93"

    def line(s, tint=""):
        s = _safe(s).rstrip()
        if len(s) > width:
            s = (s[:width-3]+"...") if width >= 4 else s[:width]
        lines.append(f"\x1b[{tint}m{s}\x1b[0m" if tint and color else s)

    def bar(caption, right=""):
        caption = "-- " + caption + " "
        end = " " + right if right else ""
        line(caption + "-" * max(1, width - len(caption) - len(end)) + end, label)

    def group(parts, tint=""):
        # Keep whole fields together on smaller terminals.
        current = ""
        for part in parts:
            if current and len(current)+len(part)+3 > width:
                line(current, tint)
                current = ""
            current += ("   " if current else "") + part
        if current:
            line(current, tint)

    now = state.get("t")
    mode = state.get("mode") or "OFFLINE"
    status = state.get("status") or "WAITING"
    left = f"GATE  BTC/USDT   {mode}  /  NO ORDERS"
    right = f"seed {seed}    {_clock(now, True)}"
    if len(left) + len(right) + 2 <= width:
        line(left + right.rjust(width-len(left)), head)
    else:
        group([f"{mode} / NO ORDERS", "GATE  BTC/USDT"], head)
        group([f"seed {seed}", _clock(now, True)], label)

    valid = min(18001, max(0, state.get("streak", 0)))
    cells = 12 * valid // 18001
    progress = "[" + "#" * cells + "." * (12-cells) + "]"
    group([f"{status}", f"window {progress} {valid:,}/18,001",
           f"messages {state.get('received', 0):,}", f"reconnects {state.get('reconnects', 0)}",
           f"missed {state.get('missed', 0):,}"], warning if valid < 18001 else "")
    quote = state.get("quote")
    if quote:
        bid, ask = quote.get("bid"), quote.get("ask")
        spread = float(ask)-float(bid) if ask is not None and bid is not None else None
        group(["Bid " + _fmt(bid), "Ask " + _fmt(ask), "Mid " + _fmt(quote.get("mid"), ",.3f"),
               "Spread " + _fmt(spread), "Lag " + _delta(quote.get("recv"), quote.get("t")),
               "Age " + _delta(now, quote.get("t"))])
    else:
        line("No usable quote  /  unavailable marks shown as --", warning)

    bar("LAST MODEL INPUTS", _clock(state.get("decision_ms")))
    features = state.get("features") or {}
    if features:
        group([k + " " + _fmt(features.get(k), ".0f" if k in ("I","D") else "+.5f")
               for k in ("log_v","T","Z","J","R","I","D")])
    else:
        line("Waiting for a complete 30-minute input window at a minute boundary.", muted)

    accounts = state.get("accounts") or {}
    forecasts = state.get("forecasts") or {}
    arms = state.get("arms") or []
    if not arms or not any(f"{arm}.{seed}" in accounts for arm in arms):
        if mode == "FEED ONLY":
            line("Feed only  /  no models or simulated positions active.", warning)
        else:
            line(f"No paper accounts available for seed {seed}.", warning)
    else:
        # Never silently substitute a different model for a requested one.
        name = f"{focus}.{seed}"
        current = accounts.get(name)
        pred = forecasts.get(name) or {}
        bar("PAPER ACCOUNTS  /  USDT", "gross midpoint, no costs" if width >= 58 else "")
        # name, minimum width, column width, alignment
        columns = [("ID", 0, 4, "<"), ("State", 0, 5, "<"),
                   ("Last act.", 72, 10, "<"), ("Call", 78, 5, "<"),
                   ("P(up|hit)", 88, 9, ">"), ("Cash", 43, 11, ">"),
                   ("Equity", 0, 11, ">"), ("Open P&L", 54, 10, ">"),
                   ("Return", 33, 8, ">"), ("Trades", 61, 6, ">"),
                   ("Pending", 102, 13, "<")]
        shown = [(i, n, align) for i, (_, minimum, n, align) in enumerate(columns)
                 if width >= minimum]

        def row(values, tint=""):
            text = " ".join(f"{values[i]:{align}{length}}" for i, length, align in shown)
            line(text, tint)

        row([v[0] for v in columns], muted)
        for arm in arms:
            key = f"{arm}.{seed}"
            account = accounts.get(key)
            if not account:
                continue
            forecast = forecasts.get(key) or {}
            side = account.get("position")
            is_focus = key == name
            position = {1:"LONG", 0:"FLAT", -1:"SHORT"}.get(side, "--")
            tint = {1:"32", -1:"35"}.get(side, "")
            if account.get("halted") or account.get("equity") is None:
                tint = warning
            elif is_focus:
                tint = "1;" + tint if tint else head
            action = account.get("last_action") or "--"
            signal = {1:"LONG", 0:"SKIP", -1:"SHORT"}.get(forecast.get("call"), "--")
            row([(">" if is_focus else " ") + arm, position, action, signal,
                 _fmt(forecast.get("p"), ".2%"), _fmt(account.get("cash")),
                 _fmt(account.get("equity")), _fmt(account.get("unrealized"), "+,.2f"),
                 _fmt(account.get("gross_return"), "+.2%"), str(account.get("trades", 0)),
                 account.get("pending") or "--"], tint)
        if current:
            description = {"F":"equal weights", "A":"affine gate", "N":"neural gate",
                           "S":"single network", "Nj":"joint neural gate", "Aj":"joint affine gate",
                           "Nf":"frozen neural gate", "Af":"frozen affine gate"}.get(focus, "")
            bar(f"{focus}  /  {description}", "last forecast" if width >= 48 else "")
            if pred:
                call = {1:"LONG", 0:"SKIP", -1:"SHORT"}.get(pred.get("call"), "--")
                reason = pred.get("reason") or ""
                group(["Breakout " + _fmt(pred.get("b"), ".2%"),
                       "Cutoff " + _fmt(pred.get("cut"), ".2%"),
                       "P(up|hit) " + _fmt(pred.get("p"), ".2%"),
                       "Call " + call, "" if reason == call else str(reason)])
                group(["Up first " + _fmt(pred.get("up"), ".2%"),
                       "Down first " + _fmt(pred.get("down"), ".2%"),
                       "Neither " + _fmt(pred.get("neither"), ".2%")])
                if pred.get("weights") is not None and pred.get("experts") is not None:
                    group(["Expert  P(up|hit) / weight"] +
                          [f"E{i} {_fmt(p, '.1%')} / {_fmt(w, '.1%')}"
                           for i,(p,w) in enumerate(zip(pred["experts"],pred["weights"]),1)])
                if pred.get("h") is not None:
                    group(["Gate inputs"] + [f"{k} {_fmt(v, '+.4f')}"
                           for k,v in zip(("c0","c1","c2","I","D"),pred["h"])], muted)
            else:
                line("No decision available yet.", muted)
            if width < 102 or current.get("pending"):
                group(["Last action " + str(current.get("last_action") or "--"),
                       "Pending " + str(current.get("pending") or "none"),
                       "Cash " + _fmt(current.get("cash")),
                       "Open P&L " + _fmt(current.get("unrealized"), "+,.2f")])
            if current.get("position") and current.get("entry") is not None:
                price = float(current["entry"])
                group(["Entry " + _fmt(price, ",.3f"), "BTC " + _fmt(current.get("qty"), "+.6f"),
                       "Low " + _fmt(price*.995, ",.3f"), "High " + _fmt(price*1.005, ",.3f"),
                       "Expiry " + _clock(current.get("expiry_ms"))])
            else:
                group(["Flat", "Barriers +/-0.50%", "Max hold 10 min",
                       "Peak drawdown " + _fmt(current.get("max_drawdown"), ".2%")], muted)
        else:
            line(f"Model {focus} is unavailable for seed {seed}.", warning)
    events = []
    for item in state.get("events") or []:
        # A combined worker can append events for several model seeds.
        found = re.search(r"(?:^|\s)[A-Za-z][A-Za-z0-9_]*\.([0-9]+)(?:$|\s)", str(item))
        if not found or found[1] == str(seed):
            events.append(item)
    if events:
        bar("RECENT EVENTS")
        for event in events[-2:]:
            line(event)
    return "\n".join(lines)
