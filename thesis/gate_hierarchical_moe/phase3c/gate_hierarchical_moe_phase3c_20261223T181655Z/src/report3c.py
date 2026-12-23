"""Generate a historical Phase 3C report from verified statistical and diagnostic outputs.

No live or market access. The caller must check historical provenance, native
replication and completeness before using the report as research evidence.
"""
from __future__ import annotations

import csv
import math
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

import numpy as np
from stats3c import ARMS, CUTS, DAYS, SEEDS, YEARS, policies, registry


def _rows(file):
    with file.open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    if not rows or any(None in r or None in r.values() for r in rows):
        raise ValueError(f"{file.name}: missing or malformed records")
    return rows


def _idx(rows, *columns, where=None):
    rows = [r for r in rows if not where or where(r)]
    items = {tuple(r[k] for k in columns): r for r in rows}
    if not rows or len(items) != len(rows):
        raise ValueError(f"duplicate or missing rows for {columns}")
    return items


def _get(row, field):
    return float(row[field]) if row[field] else np.nan


def _frac(a, b):
    return a/b if b else np.nan


def _fmt(n, digits=3):
    if not math.isfinite(n):
        return "NA"
    return f"{0 if round(n,digits)==0 else n:,.{digits}f}"


def _input(root, out):
    tables = out/"tables"
    ci = _idx(_rows(tables/"contrasts.csv"), "contrast", "block_days")
    if set(ci) != {(c, w) for c in registry() for w in ("7", "3", "14")}:
        raise ValueError("incomplete interval registry")
    linked = _idx(_rows(tables/"seed_summary.csv"), "period", "policy")
    annual = _idx(_rows(tables/"annual.csv"), "year", "seed", "policy")
    if len(annual) != 396 or len(linked) != 308:
        raise ValueError("incomplete annual or linked economics")
    cells = {}
    for year in YEARS:
        for seed in SEEDS:
            path = root/"cells"/f"fold{year-2022}_seed{seed}"/"diagnostics"
            def get(name, *keys, where=None):
                return _idx(_rows(path/(name+".csv")), *keys, where=where)
            p = get("policy_exposure", "policy")
            f = get("funnel", "policy")
            exits = get("exit_classes", "policy", "category", where=lambda r: r["side"] == "all")
            gate = get("routing", "arm", where=lambda r: r["population"] == "breakout")
            calls = get("call_tables", "left", "right", where=lambda r: r["population"] == "both_available")
            pairs = get("pairs", "left", "right", where=lambda r:
                        r["bank"] == "P" and r["population"] == "eligible")
            bins = get("bins", "lo", where=lambda r: r["arm"] == "N" and r["population"] == "eligible")
            match = get("entry_matching", "left", "right")
            episodes = get("episode_summary", "left", "right")
            breakout = get("breakout", "threshold_id")
            contributions = get("entry_contributions", "left", "right", "account", "category")
            for pol in policies():
                row = p[pol,]
                lower = f[pol,]
                a = annual[str(year), str(seed), pol]
                if (int(lower["fills"]) != int(row["fills"])
                        or float(a["turnover"]) != 2 * int(row["fills"])
                        or abs(1 + float(a["gross_return"]) - float(row["terminal"])) > 2e-10
                        or int(row["fills"]) != sum(int(exits[pol, k]["count"])
                                                    for k in ("hit", "timeout", "gap"))):
                    raise ValueError(f"exposure and trading mismatch for {year}/{seed}/{pol}")
            if (len(p), len(f), len(gate), len(pairs), len(bins), len(match), len(episodes),
                    len(breakout), len(calls), len(contributions)) != (44,44,4,6,9,43,6,7,7,344):
                raise ValueError(f"incomplete diagnostics at {year}/{seed}")
            cells[year, seed] = dict(p=p, f=f, gate=gate, calls=calls, bins=bins, match=match,
                                     episodes=episodes, pairs=pairs, exits=exits,
                                     breakout=breakout, contrib=contributions)
    return cells, linked, ci


def _plots(out, cells, linked, ci):
    os.environ.setdefault("MPLCONFIGDIR", str(out.parent/".mpl3c"))
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    colors = ("#146b76", "#ae5228", "#334c89", "#764475", "#677337", "#39444c")
    gates = ("A", "N", "Aj", "Nj")
    target = out/"figures"
    target.mkdir(exist_ok=True)
    def finish(fig, stem):
        for ax in fig.axes:
            ax.set_axisbelow(True)
            ax.spines[["top", "right"]].set_visible(False)
            ax.grid(axis="y", alpha=.2)
            ax.tick_params(labelsize=8)
        fig.savefig(target/(stem+".pdf"), metadata={"CreationDate":None,"ModDate":None})
        plt.close(fig)

    def series(v):
        return np.asarray([[v(cells[y,s]) for s in SEEDS] for y in YEARS])

    fig, axes = plt.subplots(2, 2, figsize=(7.1, 4.2), layout="constrained")
    fields = (("Mean expert range (pp)", lambda r: _get(r, "mean_range")),
              ("Gate variation from equal weights (%)", lambda r: _get(r, "mean_tv")),
              ("Calls any weights could change (%)", lambda r: _frac(int(r["feasible"]), int(r["n"]))),
              ("Calls the gate changed (%)", lambda r: _frac(int(r["actual_change"]), int(r["n"]))))
    for a, (title, fun) in zip(axes.flat, fields):
        a.set_title(title, fontsize=9, loc="left")
        for i, g in enumerate(gates):
            v = 100 * series(lambda c: fun(c["gate"][g,]))
            x = np.arange(3) + .21 * (i-1.5)
            a.bar(x, v.mean(1), width=.18, color=colors[i], alpha=.78, label=g)
            a.scatter(np.repeat(x, 3), v.ravel(), c="#18242c", s=5)
        a.set_xticks(np.arange(3), YEARS)
        a.set_ylim(bottom=0)
    axes[0,0].legend(ncol=4, fontsize=7, frameon=False, loc="upper left",
                     bbox_to_anchor=(0, 1.36), borderaxespad=0)
    finish(fig, "routing")

    fig, axes = plt.subplots(2, 2, figsize=(7.1, 4.6), layout="constrained")
    cuts = ("N@native", "N@p20")
    stages = ("eligible", "calendar", "breakout", "directional", "orders", "fills")
    for j, pol in enumerate(cuts):
        counts = [sum(int(c["f"][pol,][k]) for c in cells.values()) for k in stages]
        axes[0,0].barh(np.arange(6)+.34*j, counts, height=.32, color=colors[j],
                       label=("Native", "20%")[j])
    axes[0,0].set_yticks(np.arange(6)+.17, ("Eligible","Guard","Breakout","Direction","Order","Fill"))
    axes[0,0].invert_yaxis()
    axes[0,0].set_xscale("symlog", linthresh=1)
    axes[0,0].legend(loc="upper left", bbox_to_anchor=(0,1.37), ncol=2, fontsize=7, frameon=False)
    axes[0,0].set_title("N decision counts (log scale)", fontsize=9, loc="left")
    axes[0,1].plot([0,1], [0,1], linestyle="--", color="#78909c", lw=1)
    for i, year in enumerate(YEARS):
        data = [c for (y, _), c in cells.items() if y == year]
        support = []
        for lo in sorted(data[0]["bins"], key=lambda k: float(k[0])):
            blocks = [c["bins"][lo] for c in data]
            count = sum(int(b["observed"]) for b in blocks)
            support.append(count)
            if count:
                pred = sum(int(b["observed"])*float(b["mean_b"]) for b in blocks if int(b["observed"]))
                rate = sum(int(b["hits"]) for b in blocks) / count
                axes[0,1].scatter(pred/count, rate, s=12, color=colors[i])
        axes[1,0].bar(np.arange(9)+.25*(i-1), support, width=.23, color=colors[i], label=str(year))
        for j,key in enumerate(("hit_delta", "timeout_delta", "gap_delta")):
            z = series(lambda c: _get(c["episodes"][cuts[1], cuts[0]], key))[i]
            xpos = j+.25*(i-1)
            axes[1,1].bar(xpos, z.mean(), width=.22, color=colors[i])
            axes[1,1].scatter([xpos]*3, z, s=6, color="#18242c")
    axes[0,1].set(xlim=(0,1), ylim=(0,1), xlabel="Mean predicted probability")
    axes[0,1].set_title("Empirical hit rate", fontsize=9, loc="left")
    axes[1,0].set_yscale("symlog", linthresh=1)
    axes[1,0].set_xticks(range(9), range(0,90,10))
    axes[1,0].set_xlabel("Lower edge (%)")
    axes[1,0].set_title("Observed minutes (log scale)", fontsize=9, loc="left")
    axes[1,0].legend(frameon=False, fontsize=7, ncol=3, loc="upper left", bbox_to_anchor=(0,1.35))
    axes[1,1].set_xticks(range(3), ("Hit", "Timeout", "Recovery"))
    axes[1,1].axhline(0,color="black",lw=.5)
    axes[1,1].set_title("N log growth change by exit", fontsize=9, loc="left")
    finish(fig,"screen")

    fig, axes = plt.subplots(3, 2, figsize=(7.1, 6), layout="constrained")
    labels = ["Base", "10", "15", "20", "30", "40", "50"]
    for a, field, title, scale in zip(axes.flat,
        ("gross_return","sharpe","max_drawdown","turnover","exposure","trades_per_day"),
        ("Gross return (%)","Annualized Sharpe","Fine drawdown (%)","Turnover","Time exposed (%)","Fills per day"),
        (100,1,100,1,100,1)):
        for i, arm in enumerate(ARMS):
            average, sigma = [], []
            for t in CUTS:
                pol = arm+"@"+t
                row = linked["linked",pol]
                if field in ("exposure","trades_per_day"):
                    v = np.average(series(lambda c:_get(c["p"][pol,],field)), axis=0, weights=DAYS)
                    mean, sd = v.mean(), v.std(ddof=1)
                else:
                    mean, sd = _get(row,field+"_mean"), _get(row,field+"_sd")
                average.append(scale*mean)
                sigma.append(scale*sd)
            a.errorbar(np.arange(7)+.13*(i-2.5), average, yerr=sigma, label=arm, fmt="o",
                       color=colors[i], elinewidth=.75, ms=3, capsize=1)
        a.axvline(.5, linestyle=":", color="#657478", lw=.9)
        a.set_xticks(range(7), labels)
        a.set_title(title, loc="left", fontsize=9)
    axes[0,0].legend(ncol=6, fontsize=7, frameon=False, handletextpad=.1, columnspacing=.7,
                     loc="upper left", bbox_to_anchor=(0, 1.45), borderaxespad=0)
    finish(fig,"cutoffs")

    fig, axes = plt.subplots(1,2,figsize=(7.1, 3),layout="constrained", sharex=True)
    for panel, ax in enumerate(axes):
        ax.axvline(0, color="gray", lw=.8)
        for j, t in enumerate(CUTS):
            if panel and t=="native":
                continue
            names = [f"N@{t}-A@{t}", f"Nj@{t}-Aj@{t}"]
            if panel:
                names = [f"N@{t}-N@native", f"(N@{t}-A@{t})-(N@native-A@native)"]
            for i, c in enumerate(names):
                row = ci[c, "7"]
                pos = j+.28*(i-.5)
                style = "--" if int(row["undefined"]) else "-"
                ax.plot([_get(row,"lo"),_get(row,"hi")],[pos,pos],color=colors[i],ls=style,lw=1)
                ax.scatter(_get(row,"estimate"),pos,s=13,color=colors[i])
        ax.set_yticks(range(7), labels)
        ax.invert_yaxis()
        lab = ("N − A","Nj − Aj") if panel==0 else ("N − baseline N","N − A interaction")
        for i, text in enumerate(lab):
            ax.plot([], [], "o-", color=colors[i], label=text, ms=3)
        ax.legend(loc="upper center", bbox_to_anchor=(.5,1.17), frameon=False,
                  fontsize=7, ncol=2, handlelength=1.2)
        ax.set_xlabel("Sharpe difference",fontsize=9)
    finish(fig,"intervals")


def _numbers(cells, linked, ci):
    def total(table, key, field):
        return sum(_get(c[table][key], field) for c in cells.values())

    def ci_text(c):
        row = ci[c, "7"]
        point, lo, hi = [_get(row,k) for k in ("estimate","lo","hi")]
        message = f"{_fmt(point,4)} with a 95% interval of [{_fmt(lo,4)}, {_fmt(hi,4)}]"
        if int(row["undefined"]):
            message += f" ({row['valid']} defined draws, conditional limits only)"
        elif lo <= 0 <= hi:
            message += " (compatible with either sign or zero)" if lo < 0 < hi else " (includes zero)"
        return message

    n, alt = "N@native", "N@p20"
    pair = ("N","A")
    k = ("N",)
    count = total("gate", k, "n")
    free = total("gate", k, "feasible")
    changed = total("gate", k, "actual_change")
    seen = total("calls", pair, "n")
    changed_pair = total("calls", pair, "changes")
    baseline = (n, "A@native")
    matches = total("match", baseline, "matched")
    union = total("match", baseline, "union")
    only = total("match", baseline,"one_sided")
    blocked = total("match", baseline,"state_blocked")
    corr = [float(p["correlation"]) for c in cells.values() for p in c["pairs"].values()
            if p["correlation"]]
    opportunity = (
        f"Of {count:,.0f} N decisions passing the calendar and native breakout screens, "
        f"{free:,.0f} ({_fmt(100*_frac(free,count),2)}%) admitted more than one directional "
        f"call under convex weighting. N changed {changed:,.0f} equal-weight calls "
        f"({_fmt(100*_frac(changed,free),2)}% of feasible cases). "
        f"The mean correlation across {len(corr)} defined original-bank expert pairs "
        f"on eligible minutes was {_fmt(np.mean(corr) if corr else np.nan,4)}."
    )
    decisions = (
        f"On {seen:,.0f} common screened minutes when both accounts could enter, N and A "
        f"issued different calls {changed_pair:,.0f} times. They shared {matches:,.0f} of "
        f"{union:,.0f} distinct entry-time and side keys. Of {only:,.0f} one-sided entry "
        f"times, {blocked:,.0f} coincided with the other account being unavailable."
    )
    gate = ("At the original cutoffs, the mean linked Sharpe difference for N minus A was "
            + ci_text("N@native-A@native") + ". For Nj minus Aj it was "
            + ci_text("Nj@native-Aj@native") + ". Only the first pair shares a fixed bank.")
    compare = ("Moving N to a 20% breakout cutoff changed linked Sharpe by "
               + ci_text("N@p20-N@native") + ". The corresponding change in the N minus A "
               "difference was " + ci_text("(N@p20-A@p20)-(N@native-A@native)") + ".")
    def exposure(p):
        return sum(_get(c["p"][p,],"holding_ms") for c in cells.values()) / (86400000 * 3 * sum(DAYS))
    def unmatched(side, field):
        return sum(total("contrib", (alt,n,side,kind), field)
                   for kind in ("opposite", "direct_only", "other_occupied"))
    before = total("p", (n,), "fills")
    after = total("p", (alt,), "fills")
    trading = (f"Time exposed moved from {_fmt(100*exposure(n),2)}% to {_fmt(100*exposure(alt),2)}%. "
               f"Entries changed from {before:,.0f} to {after:,.0f}. The alternative omitted "
               f"{unmatched('right','count'):,.0f} original entries, including "
               f"{unmatched('right','favorable'):,.0f} favorable hits and "
               f"{unmatched('right','adverse'):,.0f} adverse hits. It introduced "
               f"{unmatched('left','count'):,.0f} new entries through changed availability.")
    attribution = ("Across the three linked seeds, the mean change in log wealth from hit, "
                   "timeout and recovery exits was " + ", ".join(
                       _fmt(total("episodes",(alt,n),k+"_delta")/3,5) for k in ("hit","timeout","gap"))
                   + ", respectively. These terms describe wealth growth. They cannot be added "
                     "to obtain Sharpe differences.")
    summary = []
    for arm in (*ARMS, "Aj_eq", "Nj_eq"):
        row = linked["linked", arm+"@native"]
        summary.append([arm, _fmt(100*_get(row,"gross_return_mean"),2),
                        _fmt(_get(row,"sharpe_mean"),4), _fmt(_get(row,"sharpe_sd"),4),
                        _fmt(100*_get(row,"max_drawdown_mean"),2), _fmt(_get(row,"turnover_mean"),1)])
    sensitivity = []
    for code in CUTS:
        pol = "N@"+code
        fills = total("p",(pol,),"fills")
        scored = total("p",(pol,),"known")
        rate = _frac(sum(total("p",(pol,),x) for x in ("favorable","adverse")), scored)
        sensitivity.append([code, _fmt(fills,0), _fmt(100*exposure(pol),2), _fmt(scored,0),
                            _fmt(100*rate,2), _fmt(100*_frac(total("p",(pol,),"timeout"),fills),2),
                            _fmt(_get(linked["linked",pol],"sharpe_mean"),4)])
    contrasts = []
    for c in ("N@native-A@native", "N@native-F@native", "N@native-S@native",
              "Nj@native-Aj@native","Nj@native-Nj_eq@native","Aj@native-Aj_eq@native",
              "N@p20-N@native","N@p20-A@p20","(N@p20-A@p20)-(N@native-A@native)"):
        a = ci[c,"7"]
        def estimate(key):
            if key in policies():
                return _get(linked["linked",key],"sharpe_mean")
            return _get(ci[key,"7"],"estimate")
        left,right = c[1:-1].split(")-(") if c.startswith("(") else c.split("-")
        name = "N-A interaction" if c.startswith("(") else c.replace("@native","").replace("@p20","(20)")
        contrasts.append([name,_fmt(estimate(left),4),_fmt(estimate(right),4),
                          *[_fmt(_get(a,t),4) for t in ("estimate","lo","hi")],a["valid"]])
    intervals = ("The comparison uses 5,000 paired draws per width. The seven-day table has "
                 f"{sum(int(r['undefined'])>0 for (c,w),r in ci.items() if w=='7')} of 78 "
                 "comparisons with undefined draws. Limits use defined draws only. NA indicates "
                 "an undefined quantity. Results for three and fourteen days accompany the main table.")
    cutoff = "The original 2023, 2024 and 2025 cutoffs were " + ", ".join(
        _fmt(100*_get(cells[year,42]["breakout"]["native",],"cutoff"),4)+"%" for year in YEARS
    ) + ". The 20% screen was the lowest fixed cutoff stricter than all three."
    route_rows = []
    for arm in ("A","N","Aj","Nj"):
        key = (arm,)
        den = total("gate",key,"n")
        feasible = total("gate",key,"feasible")
        used = total("gate",key,"actual_change")
        def weighted(field, weight):
            base = total("gate",key,weight)
            product = sum(_get(c["gate"][key],field)*_get(c["gate"][key],weight)
                          for c in cells.values() if _get(c["gate"][key],weight))
            return _frac(product,base)
        route_rows.append([arm, _fmt(den,0), _fmt(100*_frac(feasible,den),2),
                           _fmt(used,0), _fmt(100*_frac(used,feasible),2),
                           _fmt(weighted("effective_experts","n"),3),
                           _fmt(weighted("gate_log_loss_gain","hit_support"),6)])
    hit_info = []
    for code in ("native","p20"):
        policy_id = ("N@"+code,)
        observed = total("p",policy_id,"known")
        freq = _frac(sum(total("p",policy_id,k) for k in ("favorable","adverse")),observed)
        prob = _frac(total("p",policy_id,"sum_b_known"),observed)
        name = "At the original rule" if code=="native" else "At 20%"
        hit_info.append(f"{name}, the mean forecast and observed hit rate were "
                        f"{_fmt(100*prob,2)}% and {_fmt(100*freq,2)}% across {observed:,.0f} known "
                        f"N entries. A further {total('p',policy_id,'censored'):,.0f} were censored.")
    attribution = " ".join(hit_info) + " " + attribution
    return [gate, opportunity, decisions, compare, trading, attribution, intervals, cutoff], [
        ("Linked gross outcomes at original cutoffs. SD is across seeds.",
         ["Arm","Return (%)","Sharpe","SD","Drawdown (%)","Turnover"], summary),
        ("N by breakout cutoff. Hits use known outcomes and timeout shares use all entries.",
         ["Rule","Entries","Exposed (%)","Known","Hits (%)","Timeout (%)","Sharpe"],sensitivity),
        ("Paired Sharpe comparisons. L and R denote the two estimates. Limits are pointwise.",
         ["Pair","L","R","L minus R","2.5%","97.5%","Valid"],contrasts),
        ("Routing on native breakout passes. Loss gain subtracts gate log loss from own-bank "
         "uniform log loss on observed hits. Effective count averages the exponential of entropy.",
         ["Arm","Passes","Feasible (%)","Changed","Used (%)","Effective","Loss gain"],route_rows)]


def _write_text(out, parts, tables):
    gate, opportunity, decisions, compare, trading, attribution, intervals, cutoff = parts
    methods = (
        "The retrospective Phase 3C analysis of Gate BTC/USDT follows three calendar folds from 2023 through 2025. "
        "Three training seeds share 1,096 UTC dates. The 396 annual accounts form 132 "
        "linked paths. Counts pool repeated seed observations, so they do not represent "
        "independent market episodes. Minute labels overlap. The original cutoffs vary by fold. "
        "F uses fixed uniform weights, A an affine gate, N a neural gate and S a single network. "
        "Aj and Nj update their experts jointly with the gate. Each eq control restores uniform "
        "weights only at inference on its own trained bank.")
    policy = (
        "The rule tests the calibrated probability of hitting either 0.5% barrier in ten "
        "minutes. Conditional upper probabilities at or above 0.55 trigger long calls, and "
        "those at or below 0.45 trigger short calls. Only flat, available accounts may enter. "
        "Orders use the next 100 ms midpoint. A hit on the final tick takes priority over expiry. "
        "Accounts retain gap exposure through recovery. The comparison replays complete paths "
        "with the same forecasts. The gross simulation excludes all costs.")
    inference = (
        "Returns compound across years. Drawdown uses the running peak on the valid fine grid, "
        "including prior years. Turnover counts absolute changes in position. The paired statistic "
        "averages within-seed linked Sharpe differences. Non-wrapping moving blocks are sampled "
        "within year with shared indices across seeds and policies. Seeds with undefined Sharpe "
        "make the whole paired draw undefined. No multiplicity adjustment was applied.")
    caution = (
        "Assess specialization using feasible calls, actual changes and realized portfolio "
        "differences together. The jointly optimized comparison combines bank and routing "
        "effects. A restricted gate has little scope when all expert probabilities lead to "
        "one call. A stricter cutoff can free later opportunities. Timeout returns may have "
        "either sign. The inspected years cannot select a confirmatory threshold. Preserve "
        "the forward rules and test any future candidate separately on unseen observations.")
    figures = [
        ("routing","Routing on native breakout passes. Bars average three seeds and dots show each seed. "
         "Variation is total variation from equal weights. Changes compare each gate with its own uniform mixture."),
        ("screen","N screening and reliability. Upper left pools nine cells. The other panels use year colors. "
         "Calibration uses observed calendar minutes. The final bin includes 80 to 100 percent. "
         "Log growth differences compare 20 percent with original thresholds. Dots denote seeds."),
        ("cutoffs","Linked seed means with one sample standard deviation. Base uses the original fold-dependent "
         "cutoffs. Other labels give percentages. The exposure and fill measures weight years by calendar days."),
        ("intervals","Seven-day paired intervals. The right panel measures changes from the corresponding "
         "baseline. Dashed limits condition on defined draws. Missing points or limits are undefined.")]
    md = ["# Gate BTC/USDT | Phase 3C", "## Findings", gate, opportunity, decisions, compare,
          trading, attribution, "## Interpretation", caution, "## Design", methods, policy, cutoff,
          inference, intervals]
    for title, head, body in tables:
        md.extend(["## "+title, "\n".join("| "+" | ".join(r)+" |" for r in
                                          [head,["---"]*len(head),*body])])
    md.extend(["## Figures", "The private review includes these figures. From the public run directory, "
               "run `python3 -B src/report3c.py . ../phase3c_rendered` to recreate them in a new directory."]
              +[f"`figures/{stem}.pdf`  \n{caption}" for stem,caption in figures])
    md += ["## Supporting evidence",
           "The tables directory contains the full annual, linked, seed, sensitivity and contrast "
           "tables. The nine cell diagnostics contain screen counts, agreement, exposure, "
           "calibration, episode and exit tables. These aggregates cannot verify source quotes "
           "or individual fills. Historical provenance and replay checks are separate."]
    (out/"REPORT.md").write_text("\n\n".join(md)+"\n", encoding="utf-8")

    def esc(t):
        return t.replace("%",r"\%").replace("_",r"\_")
    def table(i):
        title, head, body = tables[i]
        lines = [r"\begin{table}[!htbp]\centering\small\setlength{\tabcolsep}{4pt}",
                 r"\caption{"+esc(title)+r"}\label{tab:gate3c"+str(i)+"}",
                 r"\begin{tabular}{l"+"r"*(len(head)-1)+r"}\toprule",
                 " & ".join(esc(t) for t in head)+r"\\ \midrule"]
        lines += [" & ".join(esc(v) for v in row)+r"\\" for row in body]
        return "\n".join(lines+[r"\bottomrule\end{tabular}\end{table}"])
    def fig(i):
        stem,caption = figures[i]
        return "\n".join([r"\begin{figure}[!htbp]\centering",
                          r"\includegraphics[width=.94\linewidth]{figures/"+stem+".pdf}",
                          r"\caption{"+caption+r"}\label{fig:gate3c"+stem+"}",
                          r"\end{figure}"])
    tex = [r"\section{Expert specialization and entry selectivity}\label{sec:gate3c}",
           esc(methods), esc(policy), esc(cutoff),
           r"\subsection{Paired performance on development folds}",
           esc(gate), r"Table~\ref{tab:gate3c0} reports the gross outcomes. "
           r"For daily simple returns $r_d$, the annualized statistic is"
           r"\[S=\sqrt{365}\,\frac{\bar r}{\sqrt{\sum_{d=1}^{D}(r_d-\bar r)^2/(D-1)}}.\]",
           table(0), r"\clearpage\subsection{Scope for routing}",
           r"For expert probabilities $q_i$ and normalized nonnegative weights $w_i$, the "
           r"gate can change a call only if the calls at $\min_i q_i$ and $\max_i q_i$ differ. "
           r"The movement of the mixture relative to equal weights satisfies"
           r"\[\left|\sum_i w_i q_i-\bar q\right|\leq"
           r"(\max_i q_i-\min_i q_i)\,\frac12\sum_i|w_i-1/4|.\]",
           esc(opportunity), esc(decisions), table(3),
           r"Figure~\ref{fig:gate3crouting} separates expert spread from routing discretion.",
           fig(0), r"\clearpage\subsection{Selection and portfolio paths}",
           esc(compare), esc(trading), esc(attribution), fig(1),
           r"\clearpage\subsection{Sensitivity across models}",
           r"Table~\ref{tab:gate3c1} gives the N entries and denominators. "
           r"Figure~\ref{fig:gate3ccutoffs} shows dispersion across models and thresholds.",
           table(1), fig(2),r"\clearpage\subsection{Uncertainty and interpretation}",
           esc(inference),esc(intervals), table(2),
           r"The N-A interaction subtracts the native N-A difference from the difference at "
           r"20\%. Table~\ref{tab:gate3c2} lists the focal contrasts.",fig(3),esc(caution)]
    (out/"results_section.tex").write_text("\n\n".join(tex)+"\n",encoding="utf-8")
    (out/"standalone.tex").write_text(r"""\documentclass[a4paper,10pt]{article}
\usepackage[margin=21mm]{geometry}
\usepackage{amsmath,booktabs,graphicx}
\setlength{\parskip}{4pt}
\setlength{\parindent}{0pt}
\begin{document}
\input{results_section.tex}
\end{document}
""",encoding="utf-8")


def verify_text(root, out):
    """Compare all prose and displayed statistics against the supplied aggregates."""
    root, out = Path(root), Path(out)
    parts, tables = _numbers(*_input(root, out))
    with tempfile.TemporaryDirectory(dir=out) as d:
        _write_text(Path(d), parts, tables)
        for file in ("REPORT.md","standalone.tex","results_section.tex"):
            if (Path(d)/file).read_bytes() != (out/file).read_bytes():
                raise ValueError(f"{file} differs from regenerated report")
    return True


def compile_tex(out):
    """Build twice in a temporary directory, rejecting broken cross-references or overflow."""
    out = Path(out).resolve()
    env = os.environ.copy()
    if not shutil.which("pdflatex"):
        raise RuntimeError("pdflatex is required to verify the thesis PDF")
    with tempfile.TemporaryDirectory(dir=out) as stage:
        folder = Path(stage)
        for f in ("standalone.tex","results_section.tex"):
            shutil.copyfile(out/f,folder/f)
        (folder/"figures").mkdir()
        for stem in ("routing","cutoffs","screen","intervals"):
            f = Path("figures")/(stem+".pdf")
            shutil.copyfile(out/f,folder/f)

        def run(*cmd):
            proc = subprocess.run(cmd, cwd=folder, env=env, stdout=subprocess.PIPE,
                                  stderr=subprocess.STDOUT, text=True, errors="replace", timeout=120)
            if proc.returncode:
                raise RuntimeError("TeX build failed: "+proc.stdout[-1500:])
            return proc.stdout
        env.update(TEXMFVAR=str(folder/"texvar"), TEXMFCONFIG=str(folder/"texcfg"))
        # Some minimal Debian images ship TeX sources without a format or file index.
        # Build a transient format with installed sources, without changing TeX Live.
        if (shutil.which("kpsewhich") and
                subprocess.run(["kpsewhich","-engine=pdftex","pdflatex.fmt"],env=env,cwd=folder,
                               stdout=subprocess.DEVNULL).returncode):
            dist = Path(run("kpsewhich","-var-value=TEXMFDIST").strip())
            if not dist.is_absolute() or not (dist/"tex"/"latex").is_dir():
                raise RuntimeError("Missing TeX Live files for offline build")
            env.update(TEXMF=str(dist), TEXFORMATS=".:")
            run("pdftex","-ini","-etex","-no-shell-escape","-interaction=nonstopmode",
                "-halt-on-error","-jobname=pdflatex","-progname=pdflatex","pdflatex.ini")
            shutil.copyfile(run("kpsewhich","cm.map").strip(),folder/"pdftex.map")
        for _ in range(2):
            run("pdflatex","-no-shell-escape","-interaction=nonstopmode","-halt-on-error","standalone.tex")
        log = (folder/"standalone.log").read_text(errors="replace")
        for flag in ("undefined references","overfull ","float too large","missing character",
                     "multiply defined","rerun to get cross-references right"):
            if flag in log.lower():
                lines = [line for line in log.splitlines() if flag in line.lower()]
                raise ValueError("Check TeX layout or cross-references: "+" ".join(lines))
        pdf = folder/"standalone.pdf"
        if not pdf.read_bytes().startswith(b"%PDF-"):
            raise ValueError("Invalid compiled document")
        os.replace(pdf, out/"standalone.pdf")
    return out/"standalone.pdf"


def build(root, out):
    """Create review text, four vector figures and the portable thesis PDF."""
    root, out = Path(root), Path(out)
    cells, linked, ci = _input(root,out)
    parts, tables = _numbers(cells, linked, ci)
    _plots(out, cells, linked, ci)
    _write_text(out, parts, tables)
    compile_tex(out)
    return dict(report="REPORT.md", latex="results_section.tex", pdf="standalone.pdf", figures=4)



def rebuild_public(export, destination):
    """Render a fresh copy from scoped JSON tables. No private accounts needed.

    Public aggregates cannot reproduce paired draws or audit the private histories.
    Use the compact archive for the independent daily-panel recomputation.
    """
    import json
    export, dest = Path(export), Path(destination)
    dest.mkdir(parents=True, exist_ok=False)

    def convert(source, output):
        rows = json.loads(source.read_text(encoding="utf-8"))
        if not rows or not all(isinstance(row, list) and len(row) == len(rows[0]) and
                               all(isinstance(v, str) for v in row) for row in rows):
            raise ValueError(f"{source.name}: expected a rectangular string array")
        output.parent.mkdir(parents=True,exist_ok=True)
        with output.open("x", encoding="utf-8", newline="") as f:
            csv.writer(f).writerows(rows)

    for name in ("annual","linked","seed_summary","sensitivity","contrasts"):
        convert(export/"review"/"tables"/(name+".json"), dest/"review"/"tables"/(name+".csv"))
    for year in YEARS:
        for seed in SEEDS:
            key = f"fold{year-2022}_seed{seed}"
            for name in ("policy_exposure","funnel","exit_classes","routing","call_tables","pairs",
                         "bins","entry_matching","episode_summary","breakout","entry_contributions"):
                convert(export/"aggregates"/key/(name+".json"),
                        dest/"cells"/key/"diagnostics"/(name+".csv"))
    build(dest,dest/"review")
    for filename in ("REPORT.md","standalone.tex","results_section.tex"):
        if (export/"review"/filename).read_bytes() != (dest/"review"/filename).read_bytes():
            raise ValueError("published report differs from table reconstruction")
    return dest/"review"/"standalone.pdf"


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Rebuild the public Phase 3C thesis figures and PDF.")
    parser.add_argument("export", type=Path, help="published run directory containing aggregates and review")
    parser.add_argument("destination", type=Path, help="fresh, empty-path output directory")
    args = parser.parse_args()
    print(rebuild_public(args.export,args.destination))

