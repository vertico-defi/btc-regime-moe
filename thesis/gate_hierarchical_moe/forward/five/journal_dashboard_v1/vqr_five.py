#!/usr/bin/env python3
"""Vertico Quant Research | Five · local, read-only paper portfolio monitor.

Run with Python 3.11+ and -I -B. Works from Downloads. No third-party libraries,
model imports, connections to exchanges, export, service actions or data writes.
SQLite reader transactions are short-lived. The monitor cannot prove service
health. Three seconds is a display warning only. Eligibility, fills, alerts,
and forecasts all come from the writer. Demo is explicitly opt-in.
"""
import hashlib
import json
import math
import os
import re
import sqlite3
import stat
import zlib
from decimal import Decimal
from pathlib import Path

ROSTER = ("VOL", "NET", "FIX", "GATE", "REG")
_TICK_QUERY = "SELECT t,exchange_ms,receive_ms,book_id,bid,bid_size,ask,ask_size FROM ticks "
_WARM_SLOTS = 18001
_RECORD_LIMIT = 2 * 1024 * 1024


def _check_data(ok, description):
    if not ok:
        raise ValueError(description)


def _finite_number(x):
    return type(x) in (int, float) and math.isfinite(x)


def _json_doc(raw, packed=False):
    """Bound even the expanded size; reject duplicate keys and nonfinite numbers."""
    _check_data(isinstance(raw, bytes) and 0 < len(raw) <= _RECORD_LIMIT, "Invalid record size")
    if packed:
        stream = zlib.decompressobj()
        raw = stream.decompress(raw, _RECORD_LIMIT + 1)
        _check_data(len(raw) <= _RECORD_LIMIT and stream.eof and not stream.unused_data,
                    "Invalid compressed record")

    def mapping(items):
        result = dict(items)
        _check_data(len(result) == len(items), "Duplicate JSON key")
        return result

    def number(x):
        n = float(x)
        _check_data(math.isfinite(n), "Nonfinite value")
        return n

    result = json.loads(raw.decode("utf8"), object_pairs_hook=mapping,
                        parse_float=number, parse_constant=number)
    _check_data(type(result) is dict, "Expected journal object")
    return result


def _safe_file(path):
    info = path.lstat()
    _check_data(stat.S_ISREG(info.st_mode) and info.st_uid == os.getuid() and info.st_nlink == 1, "Unsafe journal path")
    return info


def _locate_journal(base):
    _check_data(base.resolve(strict=True) == base, "Unsafe production folder")
    marker = base / "generation.json"
    _check_data(_safe_file(marker).st_size <= 16384, "Oversized marker")
    with marker.open("rb") as f:
        generation = _json_doc(f.read(16385))
    name, digest = generation["folder"], generation["signature_sha256"]
    _check_data(isinstance(name, str) and re.fullmatch(r"[a-zA-Z0-9_-][a-zA-Z0-9_.-]{0,254}", name)
                and isinstance(digest, str) and re.fullmatch(r"[0-9a-f]{64}", digest),
                "Unsafe production marker")
    folder = base / name
    _check_data(folder.resolve(strict=True) == folder, "Unsafe generation path")
    path = folder / "paper.sqlite3"
    info = _safe_file(path)
    for item in (base, folder, marker, path):
        st = item.lstat()
        _check_data(st.st_uid == os.getuid() and not (st.st_mode & 0o077), "Unsafe journal permissions")
    sides = set()
    for suffix in ("-wal", "-shm", "-journal"):
        side = path.with_name(path.name + suffix)
        if os.path.lexists(side):
            _safe_file(side)
            sides.add(suffix)
    # A read-only WAL connection can still initialize missing SQLite sidecars.
    # Do not use immutable=1 on a live file; it could ignore committed WAL data.
    with path.open("rb") as f:
        header = f.read(20)
    _check_data(header.startswith(b"SQLite format 3\x00") and len(header) == 20,
                "Invalid journal header")
    if 2 in header[18:20] or "-wal" in sides or "-shm" in sides:
        _check_data({"-wal", "-shm"} <= sides, "WAL sidecars unavailable; waiting for writer")
    return path, (digest, info.st_dev, info.st_ino)


def _verify_generation(raw, digest):
    doc = _json_doc(raw)
    sig = doc["signature"]
    encoded = json.dumps(sig, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    _check_data(doc["scope"] == "production" and sig["schema"] == "five_production_v1"
                and sig["roster"] == list(ROSTER) and hashlib.sha256(encoded).hexdigest() == digest,
                "Production signature mismatch")


def _slot_ok(t):
    return type(t) is int and 0 <= t < 253402300800000 and t % 100 == 0


def _quote(row):
    """A missing quote is encoded as seven NULL fields; never forward-fill."""
    t, ex, rx, identity, *book = row
    _check_data(_slot_ok(t), "Invalid grid time")
    if row[1:] == (None,) * 7:
        return (None,) * 5
    _check_data(type(ex) is int and type(rx) is int and 0 <= ex <= rx <= t and t - ex <= 2000
                and isinstance(identity, str) and 0 < len(identity) <= 128
                and all(isinstance(v, str) and 0 < len(v) <= 64 for v in book),
                "Corrupt or noncausal grid row")
    b, bs, a, az = (float(v) for v in book)
    _check_data(0 < b < a < 1e15 and 0 < bs < 1e15 and 0 < az < 1e15, "Invalid book")
    return b, bs, a, az, float((Decimal(book[0]) + Decimal(book[2])) / 2)


def _snapshot_account(state, mid, t):
    """Mirror the journal writer's gross midpoint Account.snapshot semantics."""
    position, cash, entry, qty = (state[k] for k in ("position", "cash", "entry", "qty"))
    side, reason, gap = (state[k] for k in ("pending_side", "pending_reason", "gap_ms"))
    entry_ms, last = state["entry_ms"], state["last_ms"]
    _check_data(state["version"] == 1 and type(state["halted"]) is bool
                and _slot_ok(last) and last <= t and (state["halted"] or last == t)
                and isinstance(state["last_action"], str) and len(state["last_action"]) <= 64
                and all(_finite_number(state[k]) for k in ("cash", "peak", "start", "qty", "max_drawdown"))
                and state["start"] == 10000 <= state["peak"] and 0 < cash <= state["peak"]
                and state["max_drawdown"] >= 0 and reason in (None, "hit", "timeout")
                and all(type(state[k]) is int for k in ("position", "pending_side", "trades", "turnover"))
                and position in (-1, 0, 1) and side in (-1, 0, 1) and state["trades"] >= 0
                and state["turnover"] == 2 * state["trades"] + abs(position), "Invalid account state")
    if position:
        _check_data(not side and _finite_number(entry) and entry > 0 and entry == float(state["entry_text"])
                    and qty == position * cash / entry and _slot_ok(entry_ms) and entry_ms <= last
                    and (gap is None or (_slot_ok(gap) and entry_ms < gap <= last and reason is None)),
                    "Invalid open account")
        pnl = None if mid is None else qty * (mid - entry)
    else:
        _check_data(not qty and not state["halted"] and
                    all(x is None for x in (entry, state["entry_text"], entry_ms, gap, reason)),
                    "Invalid flat account")
        pnl = 0.0
    equity = None if pnl is None else cash + pnl
    _check_data(equity is None or _finite_number(equity), "Invalid equity")
    pending = ("HALTED" if state["halted"] else "RECOVERY EXIT" if gap is not None
               else "EXIT " + reason.upper() if reason else "OPEN LONG" if side > 0
               else "OPEN SHORT" if side < 0 else "")
    return dict(position=position, cash=cash, equity=equity, unrealized=pnl, entry=entry,
                trades=state["trades"], pending=pending, last_action=state["last_action"],
                qty=qty, turnover=state["turnover"], entry_ms=entry_ms,
                expiry_ms=entry_ms + 600000 if position else None, halted=state["halted"],
                max_drawdown=state["max_drawdown"],
                gross_return=None if equity is None else equity / state["start"] - 1)


def _cohort(cp, mid, t):
    index, pending, accounts = cp["cohort_index"], cp["pending_cohorts"], cp["accounts"]
    if index == {}:
        _check_data(accounts == {} and pending in ({}, {"five": list(ROSTER)}), "Invalid pending cohort")
        return None, {}
    ids = {policy: json.dumps(["five", policy], separators=(",", ":")) for policy in ROSTER}
    _check_data(set(index) == {"five"} and pending == {} and index["five"]["roster"] == list(ROSTER)
                and set(accounts) == set(ids.values()), "Incorrect portfolio identities")
    t0 = index["five"]["t0"]
    _check_data(_slot_ok(t0) and t0 <= t and t0 % 60000 == 0, "Invalid enrollment time")
    return t0, {k: _snapshot_account(accounts[key], mid, t) for k, key in ids.items()}


def _action(t, raw, checkpoint):
    item = _json_doc(raw, True)
    p = item["predictions"]
    _check_data(_slot_ok(t) and t % 60000 == 0 and t <= checkpoint and item["timestamp_ms"] == t
                and type(p) is dict and type(item["on_time"]) is bool and type(item["risk_allowed"]) is bool,
                "Invalid decision record")
    if "error_type" in item:
        _check_data(not p and not item["on_time"], "Invalid inference error")
        return item
    features = item["features"]
    _check_data(features["timestamp_ms"] == t and type(item["finished_ms"]) is int,
                "Decision and feature clocks differ")
    for group, width in (("X0", 9), ("L1", 8), ("price_extra", 8), ("signals", 6), ("hmm_emission", 2)):
        values = features[group]
        _check_data(isinstance(values, list) and len(values) == width and all(map(_finite_number, values)),
                    "Invalid feature group: " + group)
    _check_data(all(_finite_number(features["original"][k]) for k in ("T","Z","J","R","log_v","vol","I","D")),
                "Invalid original features")
    _check_data(isinstance(item["state"], list) and len(item["state"]) == 6
                and all(_finite_number(v) and 0 <= v <= 1 for v in item["state"])
                and abs(sum(item["state"]) - 1) <= 1e-12, "Invalid HMM state")
    _check_data(set(p) == set(ROSTER) or (not p and not item["prepared_entry_intents"]),
                "Decision roster mismatch")
    for policy, pred in p.items():
        _check_data(type(pred["call"]) is int and pred["call"] in (-1, 0, 1)
                    and pred["reason"] in ("BREAKOUT", "DIRECTION", "LONG", "SHORT"), "Invalid prediction call")
        vectors = [([pred[k] for k in ("breakout", "direction", "threshold")], 3), (pred["joint"], 3)]
        if policy in ("FIX", "GATE"):
            vectors.extend([(pred["experts"], 4), (pred["weights"], 4)])
        for values, width in vectors:
            _check_data(isinstance(values, list) and len(values) == width and
                        all(_finite_number(v) and 0 <= v <= 1 for v in values), "Invalid prediction vector")
    return item


class Reader:
    """One bounded committed snapshot per call. No imports from the service.

    Cache only the continuous slot count in this append-only generation. The first
    read costs at most 18,001 slots. Later reads fetch only new slots plus the
    prior anchor. History uses 30 indexed UTC-minute lookups, including gaps.
    """
    def __init__(self, base):
        self.base = Path(base).expanduser().absolute()
        _check_data(".." not in self.base.parts, "Unsafe base path")
        self._cache = None

    def read(self):
        path, identity = _locate_journal(self.base)
        db = sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, timeout=0.2, isolation_level=None)
        try:
            db.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, _RECORD_LIMIT + 8192)
            db.execute("PRAGMA query_only=ON")
            db.execute("PRAGMA trusted_schema=OFF")
            db.execute("PRAGMA temp_store=MEMORY")
            db.execute("BEGIN")
            meta = dict(db.execute("SELECT k,v FROM meta WHERE k IN ('signature','checkpoint')"))
            _verify_generation(meta["signature"], identity[0])
            _check_data("checkpoint" in meta, "Waiting for first committed checkpoint")
            cp = _json_doc(meta["checkpoint"], True)
            t = cp["timestamp_ms"]
            latest = db.execute(_TICK_QUERY + "ORDER BY t DESC LIMIT 1").fetchone()
            _check_data(cp["kind"] == "cohort_v1" and _slot_ok(t) and latest and latest[0] == t
                        and type(cp["faulted"]) is bool
                        and all(type(cp[k]) is int and cp[k] >= 0 for k in ("missed", "decisions")),
                        "Invalid checkpoint or grid mismatch")
            session = db.execute("SELECT first_slot,ended_ms FROM sessions ORDER BY rowid DESC LIMIT 1").fetchone()
            actions = db.execute("SELECT t,payload FROM decisions ORDER BY t DESC LIMIT 2").fetchall()
            # Bound the subsequent batch by slot record size as well as row count.
            db.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, 1024)
            history = [db.execute(_TICK_QUERY + "WHERE t=?", (t - t % 60000 - i * 60000,)).fetchone()
                       for i in range(29, -1, -1)]
            start, streak = t - (_WARM_SLOTS - 1) * 100, 0
            if self._cache and self._cache[0] == identity:
                _, anchor, old = self._cache
                _check_data(t >= anchor[0], "Committed journal clock regressed")
                if anchor[0] >= start:
                    _check_data(db.execute(_TICK_QUERY + "WHERE t=?", (anchor[0],)).fetchone() == anchor,
                                "Committed tick changed")
                    start, streak = anchor[0] + 100, old
            rows = db.execute(_TICK_QUERY + "WHERE t BETWEEN ? AND ? ORDER BY t LIMIT 18001",
                              (start, t)).fetchall()
        finally:
            db.close()  # Release the WAL snapshot before parsing the bounded history.
        _check_data(_locate_journal(self.base) == (path, identity), "Generation changed while reading")
        b, bs, a, az, mid = _quote(latest)
        t0, accounts = _cohort(cp, mid, t)
        decisions = [_action(ts, raw, t) for ts, raw in actions] + [None, None]
        prices = [_quote(r)[-1] if r else None for r in history]
        expected = start
        for row in rows:
            if row[0] != expected:
                streak = 0
            streak = min(_WARM_SLOTS, streak + 1) if _quote(row)[-1] is not None else 0
            expected = row[0] + 100
        _check_data(expected == t + 100, "Incomplete grid read")
        self._cache = (identity, latest, streak)
        return dict(timestamp_ms=t, exchange_ms=latest[1], receive_ms=latest[2], bid=b, ask=a,
                    mid=mid, bid_size=bs, ask_size=az, t0_ms=t0, accounts=accounts,
                    missed=cp["missed"], faulted=cp["faulted"], decision=decisions[0],
                    previous=decisions[1], history=prices, streak=streak,
                    session_start=session[0] if session else None, session_end=session[1] if session else None)

import argparse
import datetime as dt
import select
import shutil
import signal
import sys
import termios
import time
import tty

BASE = Path.home() / "TradingUni/experiments/gate_moe_forward_five/production"
PAGES = ("desk", "inputs", "health")
POLICY_NAMES = {"VOL":"Volatility burst", "NET":"Single network",
                "FIX":"Fixed mixture", "GATE":"Neural gate", "REG":"Phase 6A H"}
BG = "0b121d"
PANEL = "101d2c"
HEADER = "182a3e"
SELECTED = "173641"
TEXT = "ecf3fa"
MUTED = "9cafc6"
CYAN = "65deea"
GREEN = "65edb6"
AMBER = "ffcb79"
RED = "ff8990"
BLUE = "97bfff"
FAINT = "43617c"
STALE_BG = "461f30"
OK_BG = "0d302e"
WARN_BG = "3b301f"
NIL = "--"

def valid_num(v):
    return type(v) in (float, int) and math.isfinite(v)

def num(v, places=2, sign=False):
    if not valid_num(v):
        return NIL
    return format(v, ("+" if sign else "") + ",." + str(places) + "f")

def pct(v, places=2, sign=False):
    return num(v*100, places, sign) + "%" if valid_num(v) else NIL

def positive(v):
    return GREEN if valid_num(v) and v > 0 else RED if valid_num(v) and v < 0 else TEXT

def utc(t, full=False, ms=False):
    if t is None:
        return NIL
    val = dt.datetime.fromtimestamp(t/1000, dt.timezone.utc)
    return val.strftime("%d %b %Y %H:%M:%S" if full else "%H:%M:%S") + (f".{t%1000:03d}" if ms else "")

def duration(t):
    if t is None:
        return NIL
    if t < 0:
        return "clock skew"
    if t < 1000:
        return str(t) + " ms"
    if t < 60000:
        return f"{t/1000:.1f}s"
    m, s = divmod(t//1000, 60)
    h, m = divmod(m, 60)
    return (f"{h}h " if h else "") + f"{m:02d}m {s:02d}s"

def lag(now, t):
    return duration(now-t) if t is not None else NIL

def clean(v):
    # All untrusted data is limited to printable ASCII. Never echo terminal escapes.
    return "".join(c if " " <= c <= "~" else "?" for c in str(v))

def part(a, k):
    return a[k] if isinstance(a, (tuple,list)) and 0 <= k < len(a) else None

def pred_for(d, key):
    return (d or {}).get("predictions", {}).get(key, {})

def screen_name(p):
    return {"LONG":"Long", "SHORT":"Short", "DIRECTION":"Weak side",
            "BREAKOUT":"Low hit"}.get(p.get("reason"), NIL)

def sign_color(p):
    return GREEN if p.get("call")==1 else RED if p.get("call")==-1 else MUTED

def side(p):
    return {0:"FLAT",1:"LONG",-1:"SHORT"}.get(p, NIL)

def snapshot_status(s, now, prior):
    t, ex = s["timestamp_ms"], s["exchange_ms"]
    if s["faulted"]:
        return "ENGINE FAULT", RED, "Inspect service log"
    if now < t:
        return "CLOCK SKEW", RED, "Check UTC clock"
    if now-t > 3000 or (ex is not None and now-ex > 3000):
        return "STALE", RED, "Saved values only"
    if ex is None:
        return "NO QUOTE", AMBER, "Latest slot missing"
    if prior is not None and prior[0] == t:
        return "UNCHANGED", AMBER, "Waiting for commit"
    if prior is not None and prior[1] is not None and ex > prior[1] and t > prior[0]:
        return "ADVANCING", GREEN, "Journal + quote"
    return "RECENT", CYAN, "Checking progress"

def spark(history):
    z = [v for v in history if valid_num(v)]
    if not z:
        return "no minute quotes"
    lo, hi = min(z), max(z)
    return "".join("·" if not valid_num(v) else "▄" if hi==lo else
                   "▁▂▃▄▅▆▇█"[int(round(7*(v-lo)/(hi-lo)))] for v in history)

class Screen:
    def __init__(self, width, height):
        self.w, self.h = width, height
        self.rows = [[(" ",TEXT,BG,False)]*width for _ in range(height)]

    def put(self, y, x, text, fg=TEXT, bg=None, bold=False, limit=None):
        if not 0 <= y < self.h:
            return
        text = str(text)
        if limit is not None:
            text = text[:max(0,limit)]
        for col, c in enumerate(text, x):
            if 0 <= col < self.w:
                self.rows[y][col] = (c,fg,bg or self.rows[y][col][2],bold)

    def stripe(self,y,bg=PANEL):
        self.put(y,0," "*self.w, TEXT,bg)

    def right(self,y,x,text,fg=TEXT,bold=False,width=None):
        text = str(text)
        if width and len(text)>width:
            text = "#"*width
        self.put(y,x-len(text),text,fg,bold=bold)

    def bar(self,y,x,n,val,color=CYAN):
        if not valid_num(val):
            self.put(y,x,NIL,MUTED)
            return
        self.put(y,x,"─"*n,FAINT)
        self.put(y,x,"━"*round(n*max(0,min(val,1))),color)

    def string(self,color):
        out = []
        for line in self.rows:
            cur = None
            for c,fg,bg,bold in line:
                if color and cur != (fg,bg,bold):
                    cur = (fg,bg,bold)
                    rgb = lambda s: ";".join(str(v) for v in bytes.fromhex(s))
                    out.append("\033[0;" + ("1;" if bold else "") + "38;2;" + rgb(fg) + ";48;2;" + rgb(bg) + "m")
                out.append(c)
            out.append(("\033[0m" if color else "")+"\r\n")
        return "".join(out).removesuffix("\r\n")

def mast(c,now,demo):
    c.stripe(0, HEADER)
    c.put(0,0," VQR ", BG,CYAN, True)
    c.put(0,7,"VERTICO QUANT RESEARCH" if c.w>=103 else "FIVE",TEXT,bold=True)
    tag = "SYNTHETIC DEMO" if demo else "PAPER ONLY"
    x = 33 if c.w>=103 else 18
    c.put(0,x,"GATE  /  BTC-USDT",MUTED)
    c.put(0,x+20,tag,AMBER,bold=True)
    c.right(0,c.w-2,utc(now,c.w>=86)+" UTC",TEXT,True)

def status_row(c,s,now,prior):
    label, color, msg = snapshot_status(s,now,prior)
    c.stripe(1, STALE_BG if color == RED else WARN_BG if color == AMBER else OK_BG)
    c.put(1,2,"● "+label,color,bold=True)
    c.put(1,18,"Quote age "+lag(now,s["exchange_ms"]),color,bold=True)
    c.put(1,43,"Saved "+utc(s["timestamp_ms"],ms=True)+" UTC",TEXT)
    if c.w>=93:
        c.right(1,c.w-2,msg,color,True)
    elif label=="STALE":
        c.right(1,c.w-2,"HISTORY",RED,True)

def book_row(c,s,y):
    spread = s["ask"] - s["bid"] if s["mid"] is not None else None
    c.put(y,2,"MID",MUTED)
    c.put(y,6,num(s["mid"]),TEXT,bold=True)
    c.put(y,19,"Bid",MUTED)
    c.put(y,23,num(s["bid"]),GREEN)
    c.put(y,36,"Ask",MUTED)
    c.put(y,40,num(s["ask"]),RED)
    c.put(y,53,"Spread",MUTED)
    c.put(y,60,num(spread,3),TEXT)
    if c.w>=108:
        c.right(y,c.w-2,spark(s["history"]),CYAN)
        if c.w>=118:
            c.right(y,c.w-33,"30 x 1m",MUTED)

def decision_bar(c,s,y,now):
    d=s["decision"] or {}
    t=d.get("timestamp_ms")
    age=lag(now,t)
    old=t is None or now-t>75000 or now<t or (s.get("session_start") is not None and t<s["session_start"])
    c.stripe(y,HEADER)
    c.put(y,2,"LAST DECISION",MUTED,bold=True)
    c.put(y,17,utc(t)+" UTC",TEXT,bold=True)
    c.put(y,31,("Age "+age) if t is not None else "Waiting",AMBER if old else CYAN)
    if t is not None:
        ok=d.get("on_time")
        label="ON TIME" if ok else "LATE"
        if d.get("error_type"):
            label="ERROR"
        elif not d.get("risk_allowed"):
            label="BLOCKED"
        elif old and ok:
            label="HISTORICAL"
        c.put(y,52,label,GREEN if label=="ON TIME" and not old else AMBER if label in ("HISTORICAL","BLOCKED","ON TIME") else RED)
        if c.w>=90 and d.get("finished_ms") is not None:
            c.put(y,72,duration(d["finished_ms"]-t),MUTED)
    if c.w>=106:
        c.right(y,c.w-2,"Gross  /  USDT",MUTED)

def accounts_table(c,s,y,key):
    # Variable-width columns share their pixel grid with the data rows.
    cols=[("Model",7),("State",6),("Signal",9),("P(hit)",7),("Min",4),("Up|hit",7),
          ("Equity",10),("Return",8),("Max DD",7),("Turn",5)]
    if c.w>=91:
        cols.append(("Closed",6))
    if c.w>=106:
        cols.append(("Pending",13))
    spare=c.w-4-sum(size for name,size in cols)
    gaps=len(cols)-1
    x=2
    for i,(name,size) in enumerate(cols):
        if i<3 or name=="Pending":
            c.put(y,x,name,MUTED)
        else:
            c.right(y,x+size,name,MUTED)
        for j,k in enumerate(ROSTER):
            line=y+1+j
            a=s["accounts"].get(k,{})
            p=pred_for(s["decision"],k)
            if i==0:
                c.stripe(line,SELECTED if key==k else PANEL if j%2==0 else BG)
                if key==k:
                    c.put(line,0,"▌",CYAN,bold=True)
            selected= k==key
            vals=[(f"{j+1} {k}", CYAN if selected else TEXT),
                  (side(a.get("position")), positive(a.get("position")) if a.get("position") else MUTED),
                  (screen_name(p),sign_color(p)), (pct(p.get("breakout"),1),TEXT),
                  (pct(p.get("threshold"),0),MUTED), (pct(p.get("direction"),1),BLUE),
                  (num(a.get("equity")),TEXT), (pct(a.get("gross_return"),2,True),positive(a.get("gross_return"))),
                  (pct(a.get("max_drawdown")),MUTED),(num(a.get("turnover"),0),MUTED),
                  (num(a.get("trades"),0),MUTED),(clean(a.get("pending") or NIL), AMBER if a.get("pending") else MUTED)]
            value,color=vals[i]
            if i<3 or name=="Pending":
                c.put(line,x,value,color,bold=(i==0 or (i==1 and bool(a.get("position")))),limit=size)
            else:
                c.right(line,x+size,value,color,selected and i in (6,7),width=size)
        x+=size+spare//gaps+int(i<spare%gaps)

def section(c,y,name,right=""):
    c.stripe(y,HEADER)
    c.put(y,2,name,CYAN,bold=True)
    if len(name)+len(right)+6<=c.w:
        c.right(y,c.w-2,right,MUTED)

def account_detail(c,s,key,y):
    d=s["decision"] or {}
    p=pred_for(d,key)
    a=s["accounts"].get(key,{})
    b,threshold=p.get("breakout"),p.get("threshold")
    reason=p.get("reason")
    if reason=="BREAKOUT":
        why="No call: P(hit) "+pct(b)+" < "+pct(threshold,0)
    elif reason=="DIRECTION":
        why="No call: direction inside 45-55%"
    else:
        why="Model call: "+screen_name(p)
    if d.get("error_type"):
        why="Decision error"
    section(c,y,key+"   /   "+POLICY_NAMES[key],why)
    joint=p.get("joint",[])
    c.put(y+1,2,"Up first",MUTED)
    c.put(y+1,11,pct(part(joint,0)),GREEN,bold=True)
    c.put(y+1,21,"Down first",MUTED)
    c.put(y+1,32,pct(part(joint,1)),RED,bold=True)
    c.put(y+1,42,"Neither",MUTED)
    c.put(y+1,50,pct(part(joint,2)),TEXT,bold=True)
    if c.w>=98:
        c.right(y+1,c.w-2,"Conditional up "+pct(p.get("direction")),BLUE)
    c.put(y+2,2,"Cash "+num(a.get("cash")),TEXT)
    c.put(y+2,22,"Open P&L "+num(a.get("unrealized"),2,True),positive(a.get("unrealized")))
    c.put(y+2,44,"Entry "+num(a.get("entry")),TEXT)
    c.put(y+2,63,"Closed "+num(a.get("trades"),0),MUTED)
    if c.w>=105:
        c.right(y+2,c.w-2,"Expiry "+utc(a.get("expiry_ms"))+" UTC",MUTED)
    pend=clean(a.get("pending") or "None")
    intent=d.get("prepared_entry_intents",{}).get("five",{}).get(key)
    intent={1:"LONG",-1:"SHORT",0:"None"}.get(intent,NIL)
    c.put(y+3,2,"Prepared "+intent,MUTED)
    c.put(y+3,23,"Pending "+pend,AMBER if a.get("pending") else MUTED)
    c.put(y+3,47,"Last action "+clean(a.get("last_action") or NIL),TEXT,limit=c.w-49)

def explain(c,s,key,y):
    d=s["decision"] or {}
    p=pred_for(d,key)
    prior=pred_for(s["previous"],key)
    if key in ("FIX","GATE"):
        section(c,y,"DIRECTIONAL EXPERTS", "P(up | hit)   /   Weight at last decision")
        ex,w=p.get("experts"),p.get("weights")
        for i in range(4):
            t=y+1+i
            e,weight=part(ex,i),part(w,i)
            c.put(t,2,"E"+str(i+1),TEXT,bold=True)
            c.put(t,8,"Up|hit",MUTED)
            c.right(t,23,pct(e),BLUE,True)
            c.put(t,27,"Weight",MUTED)
            c.right(t,42,pct(weight),CYAN,True)
            old=part(prior.get("weights"),i)
            diff=num(100*(weight-old),2,True)+" pp" if valid_num(old) and valid_num(weight) else NIL
            c.bar(t,45,c.w-65,weight,CYAN)
            c.right(t,c.w-2,"Δ "+diff,MUTED)
    elif key=="REG":
        section(c,y,"FILTERED HMM STATE PROBABILITIES","State labels follow stored array order")
        states=d.get("state")
        for i in range(6):
            col=2+(i//3)*(c.w//2)
            line=y+1+i%3
            val=part(states,i)
            c.put(line,col,"q"+str(i+1),TEXT, bold=True)
            c.right(line,col+13,pct(val),CYAN)
            c.bar(line,col+16,c.w//2-21,val)
        c.put(y+4,2,"REG weights the state-specific responses by all six filtered probabilities.",MUTED)
    else:
        section(c,y,"DECISION INPUTS","Last saved values   /   [i] more")
        fields=[("T","5m trend"),("Z","Price deviation"),("J","1m jump"),("log_v","Log volatility")]
        for i,(code,name) in enumerate(fields):
            c.put(y+i+1,2,code,CYAN)
            c.put(y+i+1,10,name,MUTED)
            c.right(y+i+1,42,num(d.get("features",{}).get("original",{}).get(code),6,True))
            if key=="VOL" and i==0:
                c.put(y+1,46,"Burst "+num(part(d.get("features",{}).get("signals"),3),5,True),BLUE)

def desk(c,s,key,now):
    tall=c.h>=29
    book_row(c,s,3 if tall else 2)
    y=5 if tall else 3
    decision_bar(c,s,y,now)
    accounts_table(c,s,y+1,key)
    y+=9 if tall else 8
    account_detail(c,s,key,y)
    y+=5 if tall else 4
    explain(c,s,key,y)
    if c.h>=29:
        c.put(y+6,2,"Low hit = below minimum    Weak side = inside 45-55%    Signal ≠ fill",MUTED)
    if c.h>=30:
        c.put(y+8,2,"Valid slots "+num(s["streak"],0)+" / 18,001",MUTED)
        c.bar(y+8,31,18,s["streak"]/_WARM_SLOTS,GREEN if s["streak"]==_WARM_SLOTS else AMBER)
        c.put(y+8,53,"Missed "+num(s["missed"],0),MUTED)
        if c.w>=106:
            c.right(y+8,c.w-2,"Enrolled "+utc(s["t0_ms"],True),MUTED)

def inputs(c,s,now):
    d,old=s["decision"] or {},s["previous"] or {}
    decision_bar(c,s,2,now)
    section(c,4,"AT INFERENCE","Change from "+utc(old.get("timestamp_ms"))+" UTC" if old else "No preceding batch")
    originals=(("log_v","Log volatility"),("vol","Volatility"),("T","5m trend"),("Z","Price deviation"),
               ("J","1m jump"),("R","Reversion"),("I","Reversion flag"),("D","Trend alignment"))
    book=("Imbalance","Abs imbalance","Log depth","Spread bps","Micro bps","Imb change","Depth change","Spread change")
    for j in range(2):
        x=j*(c.w//2)
        edge=x+c.w//2-2
        c.put(5,x+2,"Price" if j==0 else "L1 book",MUTED)
        c.right(5,edge-11,"Value",MUTED)
        c.right(5,edge,"Change",MUTED)
        for i in range(8):
            row=6+i
            if j==0 and i%2==0:
                c.stripe(row,PANEL)
            name=originals[i][1] if j==0 else book[i]
            def get(r):
                f=r.get("features") or {}
                return (f.get("original") or {}).get(originals[i][0]) if j==0 else part(f.get("L1"),i)
            a,b=get(d),get(old)
            delta=a-b if valid_num(a) and valid_num(b) else None
            c.put(row,x+2,name,TEXT,limit=c.w//2-25)
            c.right(row,edge-11,num(a,6 if c.w>=94 else 5),BLUE,width=11)
            c.right(row,edge,num(delta,6 if c.w>=94 else 5,True),positive(delta),width=10)
    section(c,15,"ECONOMIC SIGNALS","Stored values by expert")
    for i,name in enumerate(("Trend","Reversion","Exhaustion","Burst","Imbalance","Recovery")):
        x=(i%2)*(c.w//2)+2
        line=16+i//2
        val=part((d.get("features") or {}).get("signals"),i)
        c.put(line,x,"E"+str(i+1),CYAN)
        c.put(line,x+4,name,MUTED)
        c.right(line,x+c.w//2-4,num(val,6,True),TEXT)
    if c.h>=27:
        section(c,20,"GATE CONTEXT","Standardized log volatility, |T|, |Z| and two flags")
        for i,tag in enumerate(("log v","|T|","|Z|","I","D")):
            x=i*(c.w//5)+2
            c.put(21,x,tag,MUTED)
            c.put(22,x,num(part((d.get("features") or {}).get("X0"),i+4),5,True),BLUE)
    if c.h>=31:
        section(c,24,"FILTERED STATES","Stored array order")
        for i in range(6):
            x=i*(c.w//6)+2
            c.put(25,x,"q"+str(i+1),MUTED)
            c.put(26,x,pct(part(d.get("state"),i)),CYAN)

def health(c,s,now,prior):
    d=s["decision"] or {}
    section(c,3,"CLOCKS   /   UTC","Timestamp and age at refresh")
    clocks=(("Last committed slot",s["timestamp_ms"]),("Exchange quote",s["exchange_ms"]),
            ("Local receipt",s["receive_ms"]),("Last decision",d.get("timestamp_ms")),
            ("Enrollment",s["t0_ms"]))
    for i,(name,t) in enumerate(clocks):
        y=i+4
        c.put(y,2,name,MUTED)
        c.put(y,25,utc(t,True,True),TEXT)
        c.right(y,c.w-2,lag(now,t),RED if i<2 and (t is None or now-t>3000) else MUTED)
    section(c,10,"QUOTE CONTINUITY","Latest committed window")
    streak=s["streak"]
    c.put(11,2,f"{streak:,} / 18,001 valid slots",TEXT)
    c.bar(11,32,c.w-36,streak/18001,GREEN if streak==18001 else AMBER)
    c.put(12,2,"Missed slots   "+num(s["missed"],0)+"   /   cumulative, including gaps",MUTED)
    c.put(13,2,"Engine fault   "+("YES" if s["faulted"] else "No")+"   /   saved checkpoint flag only",RED if s["faulted"] else MUTED)
    c.put(14,2,"Since last poll   "+(num(s["timestamp_ms"]-prior[0],0)+" ms of journal progress" if prior else "First observation"),MUTED)
    section(c,16,"LOCAL SERVICE CHECKS","Read-only commands")
    c.put(17,2,"systemctl --user status gate-five-local.service --no-pager",TEXT)
    c.put(18,2,"journalctl --user -u gate-five-local.service -n 60 --no-pager",TEXT)
    c.put(20,2,"STALE after 3s in this viewer. Service state requires a host check.",AMBER)
    if c.h>=29:
        c.put(24,2,"Latest session first slot   "+utc(s.get("session_start"),True,True)+" UTC",MUTED)
        c.put(25,2,"Latest session ended        "+utc(s.get("session_end"),True,True)+" UTC",MUTED)
    if c.h>=26:
        c.put(22,2,"The valid streak is inferred from stored slots. It does not certify readiness.",MUTED)

def display(s,w,h,key,page,now,prior=None,demo=False,error=None):
    c=Screen(min(w,150),min(h,34))
    if w<80 or h<23:
        c.put(0,0,"SYNTHETIC DEMO" if demo else "VQR PAPER",CYAN)
        c.put(1,0,"Resize to 80 x 23 or larger.  q quits",AMBER)
        if s:
            label,col,msg=snapshot_status(s,now,prior)
            c.put(2,0,label+"   "+lag(now,s["exchange_ms"]),col,bold=True)
        return c
    mast(c,now,demo)
    if s is None:
        c.stripe(1,STALE_BG)
        c.put(1,2,"● JOURNAL UNAVAILABLE   /   No values displayed",RED,bold=True)
        c.put(3,2,clean(error or "No snapshot"),AMBER)
        c.put(5,2,"Check the service, production folder, journal version and WAL availability.",TEXT)
        c.put(6,2,"systemctl --user status gate-five-local.service --no-pager",CYAN)
        c.put(7,2,"journalctl --user -u gate-five-local.service -n 60 --no-pager",CYAN)
        c.put(9,2,"Run vqr-five --check for the writer and its latest recovery decision.",MUTED)
    else:
        status_row(c,s,now,prior)
        if page=="desk":
            desk(c,s,key,now)
        elif page=="inputs":
            inputs(c,s,now)
        else:
            health(c,s,now,prior)
    if s and page!="health" and c.h>=23:
        old=s["decision"] or {}
        msg=None
        if s["streak"]<_WARM_SLOTS:
            msg="Valid streak "+num(s["streak"],0)+" / 18,001   ·   Check warm-up and gaps"
        elif not old or now-old["timestamp_ms"]>75000:
            msg="No recent decision   ·   Check last decision time"
        if msg:
            c.put(c.h-2,0,"  "+msg.ljust(c.w),AMBER,WARN_BG)
    c.stripe(c.h-1,HEADER)
    c.put(c.h-1,2,"[1-5] Select   [d] Desk   [i] Inputs   [h] Health   [q] Quit",TEXT)
    if c.w>=96:
        c.right(c.h-1,c.w-2,"SYNTHETIC DEMO" if demo else "READ ONLY  /  2s",AMBER if demo else CYAN,True)
    return c

def example(now,stale=False):
    """Explicit synthetic sample only. Never used when reading a journal."""
    t=(now-(3600000 if stale else 200))//100*100
    m=t//60000*60000
    accounts={}
    positions=[0,-1,0,1,0]
    for i,k in enumerate(ROSTER):
        pos=0 if stale else positions[i]
        profit=[0.,-4.25,0.,12.43,0.][i] if pos else 0.
        equity=[10037.51,9950.29,10058.20,10085.63,10022.32][i] if not stale else 10000.
        cash=equity-profit
        count=[8,11,7,10,6][i] if not stale else 0
        accounts[k]=dict(position=pos,entry=48214.25/(1+profit/cash/pos) if pos else None,
            cash=cash,equity=equity,unrealized=profit,trades=count,pending="",turnover=2*count+abs(pos),
            max_drawdown=[.011,.0164,.0082,.0096,.0059][i] if not stale else 0,
            gross_return=equity/10000-1,expiry_ms=m+360000 if pos else None,last_action="HOLD")
    def decision(prev):
        ex=[.67,.43,.58,.49]
        weights=[.41,.12,.31,.16] if not prev else [.34,.19,.28,.19]
        b=.113 if stale else .1874
        prob=[.514,.421,sum(ex)/4,sum(e*w for e,w in zip(ex,weights)),.572]
        preds={}
        for i,k in enumerate(ROSTER):
            p=prob[i]
            low=.2 if i in (0,4) else .15
            call=0 if b<low else 1 if p>=.55 else -1 if p<=.45 else 0
            preds[k]=dict(direction=p,threshold=low,breakout=b,joint=[b*p,b*(1-p),1-b],call=call,
                          reason="BREAKOUT" if b<low else {1:"LONG",-1:"SHORT",0:"DIRECTION"}[call])
        preds["GATE"].update(experts=ex,weights=weights)
        preds["FIX"].update(experts=ex,weights=[.25]*4)
        stamp=m-60000*int(prev)
        raw=dict(log_v=-6.84234,vol=.001067,T=.647-.04*prev,Z=1.204+.24*prev,J=.87,R=0,I=0,D=1)
        return dict(timestamp_ms=stamp,finished_ms=stamp+4,on_time=True,risk_allowed=True,
                    state=[.08,.12,.53,.18,.07,.02],features=dict(original=raw,
                    X0=[raw["T"],raw["Z"],.87,0,.49,-.41,.38,0,1],
                    L1=[.251-.035*prev,.251-.035*prev,9.43,.0207,.0026,.035,.041,0],
                    signals=[.345,0,0,0,.251,0]),predictions=preds,
                    prepared_entry_intents={"five":{k:0 for k in ROSTER}})
    curve=[0,1,2,4,3,7,9,10,6,4,3,6,8,7,3,4,8,6,6,9,13,16,14,9,10,15,16,14,18,19]
    return dict(timestamp_ms=t,exchange_ms=t-68,receive_ms=t-21,bid=48214.2,ask=48214.3,
                mid=48214.25,bid_size=1.,ask_size=.6,t0_ms=m-86400000,accounts=accounts,
                missed=24680 if stale else 12,streak=18001,faulted=False,decision=decision(False),
                previous=decision(True),history=[48160+v*2.7 for v in curve])

def error_hint(exc):
    if isinstance(exc,FileNotFoundError):
        return "Production journal missing. Check generation.json and --base."
    if isinstance(exc,PermissionError):
        return "Access denied. Run as the journal owner."
    if isinstance(exc,sqlite3.Error):
        return "SQLite read failed: "+str(getattr(exc,"sqlite_errorname","check journal format or availability"))
    if isinstance(exc,ValueError) and str(exc).startswith(("WAL sidecars","Waiting for first")):
        return str(exc)
    return "Snapshot validation failed ("+type(exc).__name__+"). Check schema or generation."

def service_status():
    # Query only the named user unit and only non-secret properties. No mutations.
    import subprocess
    fields=("LoadState","ActiveState","SubState","MainPID","NRestarts","Result","ExecMainStatus","InvocationID")
    try:
        proc=subprocess.run(["/usr/bin/systemctl","--user","show","gate-five-local.service",
            "--no-pager","--property="+",".join(fields)], capture_output=True,timeout=3,
            encoding="utf-8",errors="replace",stdin=subprocess.DEVNULL)
        result={key:clean(v)[:45] for line in proc.stdout.splitlines()
                for key,sep,v in [line.partition("=")] if key in fields and sep}
        if result:
            return result
    except (OSError,subprocess.TimeoutExpired):
        pass
    return {}

def recovery_status(service):
    """Report the bound failed invocation and timer from the local user manager."""
    import subprocess
    invocation=service.get("InvocationID","")
    if service.get("ActiveState")!="failed" or not re.fullmatch(r"[a-f0-9]{32}",invocation):
        return []
    def query(args):
        try:
            result=subprocess.run(args,capture_output=True,timeout=3,text=True,errors="replace",
                                  stdin=subprocess.DEVNULL)
            return clean(result.stdout.strip().replace("\n","  "))[:512] if result.returncode==0 else ""
        except (OSError,subprocess.TimeoutExpired):
            return ""
    timer=query(["/usr/bin/systemctl","--user","show","gate-five-recovery.timer","--no-pager",
                 "--property=ActiveState,SubState,UnitFileState,NextElapseUSecRealtime"])
    report=query(["/usr/bin/journalctl","--user","-b","-u","gate-five-recovery.service","--no-pager",
                  "-n","1","-o","cat","--grep",r"^Five recovery \["+invocation+r"\] "])
    return ["Recovery timer  "+(timer or "unavailable"),
            report or "No recovery decision recorded for this failed invocation."]


def check_host(reader):
    print("VQR  /  gate-five-local.service  /  read-only check")
    service=service_status()
    print("  ".join(k+"="+v for k,v in service.items()) if service else "User service manager unavailable")
    for line in recovery_status(service):
        print(line)
    first=None
    for i in range(2):
        if i:
            time.sleep(2)
        try:
            s=reader.read()
        except Exception as exc:
            print("No snapshot:",clean(error_hint(exc)))
            print("Read the service log with journalctl --user -u gate-five-local.service -n 60 --no-pager")
            return 2
        now=time.time_ns()//1000000
        prev=(first["timestamp_ms"],first["exchange_ms"]) if first else None
        label,_,msg=snapshot_status(s,now,prev)
        print(utc(now,True,True)+" UTC  |  "+label+"  |  "+msg)
        print("  Saved",utc(s["timestamp_ms"],True,True),"UTC   Quote age",lag(now,s["exchange_ms"]))
        dtm=(s["decision"] or {}).get("timestamp_ms")
        print("  Last decision",utc(dtm,True),"UTC   Valid slots",s["streak"],"of 18001   Missed",s["missed"])
        print("  Saved fault",s["faulted"],"   Accounts",len(s["accounts"]))
        if not i:
            first=s
    print("Change over two polls:",s["timestamp_ms"]-first["timestamp_ms"],"ms on the journal clock.")
    if label!="ADVANCING" or service.get("ActiveState")!="active":
        print("Verify host, clock and resource guard logs before treating the displayed data as current.")
        return 1
    print("Two advancing samples. This does not certify continuous operation or decision eligibility.")
    return 0


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base",type=Path,default=BASE,help="Production folder containing generation.json")
    parser.add_argument("--policy",default="GATE",choices=ROSTER)
    parser.add_argument("--page",default="desk",choices=PAGES)
    parser.add_argument("--demo",choices=("active","stale"),help="Synthetic only. Never opens a database.")
    parser.add_argument("--check",action="store_true",help="Read local user service metadata and sample the journal twice.")
    parser.add_argument("--once",action="store_true",help="Print a single snapshot, then exit.")
    parser.add_argument("--plain",action="store_true",help="Disable colors.")
    opt=parser.parse_args()
    if sys.version_info<(3,11):
        parser.error("Use Python 3.11 or newer.")
    reader=Reader(opt.base) if not opt.demo else None
    if opt.check:
        if opt.demo or opt.base != BASE:
            parser.error("--check uses the default production folder only, without --demo.")
        return check_host(reader)
    interactive=sys.stdin.isatty() and sys.stdout.isatty() and not opt.once and os.environ.get("TERM")!="dumb"
    color=interactive and not opt.plain and "NO_COLOR" not in os.environ
    key,page=opt.policy,opt.page
    def now_ms():
        return time.time_ns()//1000000
    before=now_ms()
    def sample():
        return reader.read() if reader else example(before if opt.demo=="stale" else now_ms(),opt.demo=="stale")
    def paint(s,err,w,h,prev):
        try:
            frame=display(s,w,h,key,page,now_ms(),prev,bool(opt.demo),err)
        except Exception as e:
            frame=display(None,w,h,key,page,now_ms(),None,bool(opt.demo),error_hint(e))
            err=True
        return frame.string(color),err
    def read():
        try:
            return sample(),None
        except Exception as exc:
            return None,error_hint(exc)
    if not interactive:
        s,err=read()
        output,err=paint(s,err,124,32,None)
        print("\n".join(l.rstrip() for l in output.splitlines()))
        return 2 if err else 0
    fd=sys.stdin.fileno()
    settings=termios.tcgetattr(fd)
    def end(*args):
        raise KeyboardInterrupt
    for sig in (signal.SIGTERM,signal.SIGHUP):
        signal.signal(sig,end)
    try:
        tty.setcbreak(fd)
        sys.stdout.write("\033[?1049h\033[?25l\033[2J")
        prior=s=err=size=None
        deadline=0
        while True:
            if time.monotonic()>=deadline:
                prior=(s["timestamp_ms"],s["exchange_ms"]) if s else None
                s,err=read()
                deadline=time.monotonic()+2
            w,h=shutil.get_terminal_size((100,25))
            dims=(max(1,w),max(1,h))
            out,_=paint(s,err,*dims,prior)
            sys.stdout.write(("\033[2J" if dims!=size else "")+"\033[H"+out)
            sys.stdout.flush()
            size=dims
            if select.select([fd],[],[],max(0,deadline-time.monotonic()))[0]:
                data=os.read(fd,32).lower()
                if not data or data in (b"q",b"\x03",b"\x04"):
                    break
                if data in (b"d",b"i",b"h"):
                    page={b"d":"desk",b"i":"inputs",b"h":"health"}[data]
                elif data==b"\t" or data in (b"1",b"2",b"3",b"4",b"5"):
                    key=ROSTER[(ROSTER.index(key)+1)%5] if data==b"\t" else ROSTER[int(data)-1]
                    page="desk"
    except KeyboardInterrupt:
        pass
    finally:
        termios.tcsetattr(fd,termios.TCSADRAIN,settings)
        sys.stdout.write("\033[0m\033[?25h\033[?1049l")
        sys.stdout.flush()
    return 0

if __name__=="__main__":
    sys.exit(main())
