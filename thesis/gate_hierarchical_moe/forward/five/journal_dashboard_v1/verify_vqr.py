"""Verify the VQR reader and all three rendered pages against one production commit."""
import argparse
from contextlib import closing
from datetime import datetime, timezone
from decimal import Decimal
import json
from pathlib import Path
import sys
import time
import zlib

sys.path.insert(0, str(Path(__file__).resolve().parent))
import vqr_five as vqr


def require(test, label):
    if not test:
        raise ValueError(f"VQR verification failed: {label}")


def unpack(blob):
    return json.loads(zlib.decompress(blob))


def midpoint(bid, ask):
    return None if bid is None or ask is None else (Decimal(bid) + Decimal(ask)) / 2


def oracle(db, account):
    t, ex, rx, b, bs, a, az = db.execute(
        "SELECT t,exchange_ms,receive_ms,bid,bid_size,ask,ask_size FROM ticks WHERE t=(SELECT MAX(t) FROM ticks)"
    ).fetchone()
    cp = unpack(db.execute("SELECT v FROM meta WHERE k='checkpoint'").fetchone()[0])
    require(cp["timestamp_ms"] == t, "checkpoint clock")
    mid = midpoint(b, a)
    cohort = cp["cohort_index"].get("five")
    accounts = {json.loads(k)[1]: account.from_dict(values).snapshot(mid) for k, values in cp["accounts"].items()}
    decisions = [unpack(r[0]) for r in db.execute("SELECT payload FROM decisions WHERE t<=? ORDER BY t DESC LIMIT 2", (t,))]
    minute = t // 60000 * 60000
    marks = {k: midpoint(bid, ask) for k, bid, ask in db.execute(
        "SELECT t,bid,ask FROM ticks WHERE t BETWEEN ? AND ? AND t%60000=0", (minute-29*60000, minute))}
    def maybe_float(value):
        return None if value is None else float(value)
    history = [maybe_float(marks.get(k)) for k in range(minute-29*60000, minute+1, 60000)]
    streak = 0
    for slot, valid in db.execute(
            "SELECT t,(bid IS NOT NULL AND ask IS NOT NULL) FROM ticks WHERE t<=? ORDER BY t DESC LIMIT 18001", (t,)):
        if not valid or slot != t - 100 * streak:
            break
        streak += 1
    first, end = db.execute("SELECT first_slot,ended_ms FROM sessions ORDER BY rowid DESC LIMIT 1").fetchone()
    return dict(timestamp_ms=t, exchange_ms=ex, receive_ms=rx, bid=maybe_float(b), ask=maybe_float(a),
                mid=maybe_float(mid), bid_size=maybe_float(bs), ask_size=maybe_float(az),
                t0_ms=cohort["t0"] if cohort else None, accounts=accounts, missed=cp["missed"],
                faulted=cp["faulted"], decision=next(iter(decisions), None),
                previous=decisions[1] if len(decisions)>1 else None, history=history, streak=streak,
                session_start=first, session_end=end)


def number(v, places=2, sign=False):
    if v is None:
        return "--"
    return format(v, ("+" if sign else "") + ",." + str(places) + "f")


def percent(v, places=2, sign=False):
    return "--" if v is None else number(v*100, places, sign) + "%"


def clock(stamp, full=False, fraction=False):
    if stamp is None:
        return "--"
    fmt = "%d %b %Y %H:%M:%S" if full else "%H:%M:%S"
    return datetime.fromtimestamp(stamp//1000, timezone.utc).strftime(fmt) + (f".{stamp%1000:03d}" if fraction else "")


def elapsed(ms):
    if ms is None:
        return "--"
    if ms < 0:
        return "clock skew"
    if ms < 1000:
        return f"{ms} ms"
    if ms < 60000:
        return f"{ms/1000:.1f}s"
    h, seconds = divmod(ms//1000, 3600)
    return (f"{h}h " if h else "") + f"{seconds//60:02d}m {seconds%60:02d}s"


def age(now, timestamp):
    return elapsed(None if timestamp is None else now-timestamp)


def bars(n, value):
    if value is None:
        return "--"
    count = round(n*value)
    return "━"*count + "─"*(n-count)


def history_chart(values):
    valid = [v for v in values if v is not None]
    if not valid:
        return "no minute quotes"
    lo, hi = min(valid), max(valid)
    return "".join("·" if v is None else "▄" if lo==hi else "▁▂▃▄▅▆▇█"[round((v-lo)/(hi-lo)*7)] for v in values)


def verify_pages(snapshot, now):
    """Use a full-sized terminal and compare the rendered fields at their actual precision."""
    s = snapshot
    d, previous = s["decision"] or {}, s["previous"] or {}
    t = d.get("timestamp_ms")
    old = t is None or now-t>75000 or t>now or (s["session_start"] is not None and t<s["session_start"])
    flag = ("ERROR" if d.get("error_type") else "BLOCKED" if not d.get("risk_allowed") else
            "HISTORICAL" if old and d.get("on_time") else "ON TIME" if d.get("on_time") else "LATE")
    status = ("ENGINE FAULT" if s["faulted"] else "CLOCK SKEW" if now<s["timestamp_ms"] else
              "STALE" if now-s["timestamp_ms"]>3000 or (s["exchange_ms"] is not None and now-s["exchange_ms"]>3000)
              else "NO QUOTE" if s["exchange_ms"] is None else "RECENT")
    width, height = 136, 34
    def screen(key, page):
        return vqr.display(s,width,height,key,page,now).string(False).splitlines()
    def match(line, *parts):
        words = " ".join(line.split())
        start = 0
        for part in parts:
            i = words.find(str(part), start)
            require(i>=0, f"field {part!r} in {words!r}")
            start = i+len(str(part))
    def header(rows):
        match(rows[0], "PAPER ONLY", clock(now,True)+" UTC")
        match(rows[1],status,"Quote age "+age(now,s["exchange_ms"]),"Saved "+clock(s["timestamp_ms"],fraction=True))
    def decision(line):
        match(line,"LAST DECISION",clock(t)+" UTC")
        if t is not None:
            match(line,"Age "+age(now,t),flag,elapsed(d["finished_ms"]-t))
    policy_rows = {}
    reasons = {"BREAKOUT":"Low hit","DIRECTION":"Weak side","LONG":"Long","SHORT":"Short"}
    for i, key in enumerate(vqr.ROSTER,1):
        a = s["accounts"].get(key,{})
        p = d.get("predictions",{}).get(key,{})
        policy_rows[key] = [str(i),key, {0:"FLAT",1:"LONG",-1:"SHORT"}.get(a.get("position"),"--"),
                            reasons.get(p.get("reason"),"--"), percent(p.get("breakout"),1),percent(p.get("threshold"),0),
                            percent(p.get("direction"),1),number(a.get("equity")),percent(a.get("gross_return"),2,True),
                            percent(a.get("max_drawdown")),number(a.get("turnover"),0),number(a.get("trades"),0),
                            a.get("pending") or "--"]
    def value(seq, i):
        return seq[i] if isinstance(seq,list) and len(seq)>i else None
    f = d.get("features",{})
    for key in vqr.ROSTER:
        rows = screen(key,"desk")
        header(rows)
        spread = None if s["mid"] is None else s["ask"]-s["bid"]
        match(rows[3],"MID",number(s["mid"]),"Bid",number(s["bid"]),"Ask",number(s["ask"]),
              "Spread",number(spread,3),"30 x 1m",history_chart(s["history"]))
        decision(rows[5])
        for i,k in enumerate(vqr.ROSTER):
            match(rows[7+i],*policy_rows[k])
        p = d.get("predictions",{}).get(key,{})
        a = s["accounts"].get(key,{})
        match(rows[14],key)
        if p.get("reason")=="BREAKOUT":
            match(rows[14],"P(hit) "+percent(p["breakout"])+" < "+percent(p["threshold"],0))
        joint = p.get("joint",[])
        match(rows[15],"Up first",percent(value(joint,0)),"Down first",percent(value(joint,1)),
              "Neither",percent(value(joint,2)),"Conditional up",percent(p.get("direction")))
        match(rows[16],"Cash",number(a.get("cash")),"Open P&L",number(a.get("unrealized"),2,True),
              "Entry",number(a.get("entry")),"Closed",number(a.get("trades"),0),"Expiry",clock(a.get("expiry_ms")))
        intent = d.get("prepared_entry_intents",{}).get("five",{}).get(key)
        match(rows[17],"Prepared",{1:"LONG",0:"None",-1:"SHORT"}.get(intent,"--"),"Pending",a.get("pending") or "None",
              "Last action",a.get("last_action") or "--")
        if key in ("FIX","GATE"):
            old_weights = previous.get("predictions",{}).get(key,{}).get("weights")
            for j in range(4):
                e,w,old_w = value(p.get("experts"),j),value(p.get("weights"),j),value(old_weights,j)
                diff = "--" if w is None or old_w is None else number((w-old_w)*100,2,True)+" pp"
                match(rows[20+j],"E"+str(j+1),percent(e),percent(w),bars(width-65,w),"Δ "+diff)
        elif key=="REG":
            for j in range(6):
                q = value(d.get("state"),j)
                match(rows[20+j%3],"q"+str(j+1),percent(q),bars(width//2-21,q))
        else:
            for j, code in enumerate(("T","Z","J","log_v")):
                match(rows[20+j],code,number(f.get("original",{}).get(code),6,True))
            if key=="VOL":
                match(rows[20],"Burst "+number(value(f.get("signals"),3),5,True))
        match(rows[27],"Valid slots",number(s["streak"],0),bars(18,s["streak"]/18001),
              "Missed",number(s["missed"],0),"Enrolled",clock(s["t0_ms"],True))
    rows = screen("GATE","inputs")
    header(rows)
    decision(rows[2])
    if previous:
        match(rows[4],clock(previous["timestamp_ms"]))
    pf = previous.get("features",{})
    for j,k in enumerate(("log_v","vol","T","Z","J","R","I","D")):
        for idx,(v,old_v) in enumerate(((f.get("original",{}).get(k),pf.get("original",{}).get(k)),
                                         (value(f.get("L1"),j),value(pf.get("L1"),j)))):
            delta = None if v is None or old_v is None else v-old_v
            val, diff = number(v,6), number(delta,6,True)
            match(rows[6+j][idx*width//2:(idx+1)*width//2], val if len(val)<=11 else "#"*11,
                  diff if len(diff)<=10 else "#"*10)
    for j in range(6):
        match(rows[16+j//2][(j%2)*width//2:], "E"+str(j+1),number(value(f.get("signals"),j),6,True))
        match(rows[26][j*(width//6):],percent(value(d.get("state"),j)))
    for j in range(5):
        match(rows[22][j*(width//5):],number(value(f.get("X0"),j+4),5,True))
    rows = screen("GATE","health")
    header(rows)
    for j,v in enumerate((s["timestamp_ms"],s["exchange_ms"],s["receive_ms"],t,s["t0_ms"])):
        match(rows[4+j],clock(v,True,True),age(now,v))
    match(rows[11],number(s["streak"],0),"18,001",bars(width-36,s["streak"]/18001))
    match(rows[12],"Missed slots",number(s["missed"],0))
    match(rows[13],"YES" if s["faulted"] else "No")
    match(rows[14],"First observation")
    match(rows[24],clock(s["session_start"],True,True))
    match(rows[25],clock(s["session_end"],True,True))


def main(root):
    sys.path.insert(0, str(root/"src"))
    from production_views import Account, open_database
    base = root/"production"
    folder = base/json.loads((base/"generation.json").read_text())["folder"]
    reader = vqr.Reader(base)
    for _ in range(10):
        with closing(open_database(folder)) as db:
            db.execute("BEGIN")
            first = db.execute("SELECT MAX(t) FROM ticks").fetchone()[0]
            actual = reader.read()
            if actual["timestamp_ms"] != first:
                continue
            expected = oracle(db, Account)
        require(set(expected)==set(actual),"snapshot keys")
        for k in expected:
            require(expected[k]==actual[k],k)
        verify_pages(actual,time.time_ns()//1000000)
        print("Verified five desk selections, inputs, health, two decision records, account marks and continuity.")
        return
    raise RuntimeError("Could not pin a common commit; retry verification.")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--experiment",required=True,type=Path)
    main(p.parse_args().experiment.resolve())
