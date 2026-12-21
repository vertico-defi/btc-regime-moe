"""Write the Phase 1F review from completed, validated result tables."""
from pathlib import Path
import math
from itertools import product

import numpy as np
import pandas as pd

CELLS = ("00", "10", "01", "11")
ARMS = ("P2", "Q", "QD")
PAIRS = ("P2-Q", "QD-Q", "P2-QD")
YEARS = (1, 2, 3)
EFFECTS = {
    "S00": "Both raw", "S10": "Breakout only", "S01": "Direction only",
    "S11": "Both calibrated", "B0": "10 minus 00", "B1": "11 minus 01",
    "D0": "01 minus 00", "D1": "11 minus 10", "interaction": "Interaction",
    "B_mean": "Breakout mean", "D_mean": "Direction mean", "total": "11 minus 00",
}
PREAMBLE = r"""% Compile twice with pdfLaTeX, or in your thesis load
% amsmath,booktabs,graphicx,tikz,float and use
% \def\GatePhaseFEmbedded{1}\input{results_section.tex}
\ifdefined\GatePhaseFEmbedded
\newcommand{\GPFPage}{\par}
\else
\documentclass[11pt,a4paper]{article}
\usepackage[T1]{fontenc}
\usepackage{lmodern,amsmath,booktabs,graphicx,tikz,float,microtype,fancyhdr}
\usepackage[margin=25mm,headheight=15pt]{geometry}
\pagestyle{fancy}\fancyhf{}
\fancyhead[L]{\small\sffamily Gate BTC/USDT\enspace/\enspace Phase 1F}
\fancyhead[R]{\small\sffamily Development replay\enspace 2023--2025}
\fancyfoot[L]{\footnotesize\sffamily Regime-aware mixture of experts for cryptocurrency trading}
\fancyfoot[R]{\small\sffamily\bfseries\thepage}
\setlength{\parindent}{0pt}\setlength{\parskip}{5pt}
\setlength{\intextsep}{7pt}\renewcommand{\arraystretch}{1.07}
\newcommand{\GPFPage}{\clearpage}
\raggedbottom
\begin{document}
\fi
\begingroup
\definecolor{GPFInk}{HTML}{20354D}
\definecolor{GPFTeal}{HTML}{006F71}
\definecolor{GPFRust}{HTML}{AE4422}
\newsavebox{\GPFTable}
"""
END = r"""\par\endgroup
\ifdefined\GatePhaseFEmbedded\else\end{document}\fi
"""


def fmt(x, digits=3, sign=True):
    return format(x, ("+" if sign else "") + f".{digits}f") if np.isfinite(x) else "undefined"


def tex(s):
    return str(s).replace("±", r"\(\pm\)").replace("%", r"\%").replace("−", r"\ensuremath{-}").replace(
        "–", "--").replace("×", r"\(\times\)").replace("_", r"\_")


def checked(table, keys, levels):
    if table.duplicated(keys).any() or set(table[keys].itertuples(index=False, name=None)) != set(product(*levels)):
        raise ValueError(f"Unexpected or incomplete report keys {keys}")
    return table.set_index(keys).sort_index()


def relationship(a, b):
    if not np.isfinite([a, b]).all():
        return "has an undefined comparison"
    if a * b < 0:
        return "changes sign"
    if a == 0 or b == 0:
        return "is zero in at least one setting"
    return "retains its sign"


def forest(rows, title):
    """Native TikZ plot from point and interval values. Exclude undefined intervals."""
    ok = [r for r in rows if np.isfinite(r[1:]).all()]
    if not ok:
        return ""
    bound = max(abs(float(v)) for r in ok for v in r[1:])
    limit = max(.1, math.ceil(bound * 10) / 10)
    x = lambda v: round(v * 4.7 / limit, 5)
    n = len(ok)
    parts = [r"\begin{figure}[H]\centering\resizebox{.94\linewidth}{!}{%",
             r"\begin{tikzpicture}[font=\footnotesize,x=1cm,y=.55cm]"]
    for i in range(-2, 3):
        q = limit * i / 2
        colour = "GPFInk!65" if i == 0 else "GPFInk!18"
        parts.append(fr"\draw[{colour}] ({x(q)},.5)--({x(q)},{n+.5});")
        parts.append(fr"\node[anchor=north] at ({x(q)},.46) {{$ {q:.2f} $}};")
    for j, (name, est, lo, hi) in enumerate(ok):
        y = n - j
        c = "GPFTeal" if j < n // 2 else "GPFRust"
        parts.extend([fr"\node[anchor=east,text={c}] at (-4.84,{y}) {{{tex(name)}}};",
                      fr"\draw[{c},thick] ({x(lo)},{y})--({x(hi)},{y});",
                      fr"\fill[{c}] ({x(est)},{y}) circle (2.3pt);",
                      fr"\node[anchor=west] at (4.85,{y}) {{$ {fmt(est)} $}};"])
    parts.extend([r"\end{tikzpicture}}", r"\caption{" + tex(title) + "}", r"\end{figure}"])
    return "\n".join(parts)


def write_report(outdir: Path):
    root = Path(outdir)
    def read(name):
        return pd.read_csv(root / (name + ".csv"), dtype={"cell":str}, float_precision="round_trip")
    seeds = (42,43,44)
    annual = checked(read("annual_metrics"), ["fold","cell","arm","seed"], [YEARS,CELLS,ARMS,seeds])
    linked = checked(read("linked_metrics"), ["cell","arm","seed"], [CELLS,ARMS,seeds])
    paired = checked(read("paired"), ["contrast","effect","block_days"], [PAIRS,EFFECTS,(3,7,14)])
    match = checked(read("match_means"), ["contrast","cell"], [("QD-Q","P2-QD"),CELLS])
    tm = read("trade_matching")
    md, tx = [], [PREAMBLE]
    def heading(s, main=False):
        md.append(("# " if main else "## ") + s)
        if not main:
            tx.append(r"\GPFPage")
        tx.append(("\\section{" if main else "\\subsection{") + tex(s) + "}")
    def para(s):
        md.append(s)
        tx.append(tex(s))
    def table(title, cols, rows, sep=0):
        rows = list(rows)
        md.append("**" + title + "**\n\n" + "\n".join(
            "| " + " | ".join(row) + " |" for row in [cols, ["---"] * len(cols)] + rows))
        tab = [r"\begin{table}[H]\centering\small\setlength{\tabcolsep}{5pt}",
               r"\caption{" + tex(title) + "}", r"\begin{lrbox}{\GPFTable}",
               r"\begin{tabular}{@{}l" + "r" * (len(cols)-1) + r"@{}}\toprule",
               " & ".join(map(tex,cols)) + r"\\\midrule"]
        for i, row in enumerate(rows):
            if sep and i and i % sep == 0:
                tab.append(r"\midrule")
            tab.append(" & ".join(map(tex,row)) + r"\\")
        tab.extend([r"\bottomrule\end{tabular}\end{lrbox}",
                    r"\ifdim\wd\GPFTable>\linewidth\resizebox{\linewidth}{!}{\usebox{\GPFTable}}",
                    r"\else\usebox{\GPFTable}\fi\end{table}"])
        tx.append("\n".join(tab))
    def result(c,e,w=7):
        return paired.loc[c,e,w]
    def pt(c,e):
        return result(c,e).estimate
    def ci(c,e,w=7):
        r = result(c,e,w)
        return f"[{fmt(r.lower)}, {fmt(r.upper)}]"
    def value(c,e):
        return fmt(pt(c,e)) + " " + ci(c,e)
    def avg(v):
        return float(np.mean(np.asarray(v,float)))
    def diff(a,c):
        l,r = c.split("-")
        return avg(a[l] - a[r])
    def contrasts(frame):
        return {c:diff(frame,c) for c in PAIRS}
    def levels(tab):
        return {cell:contrasts(tab.loc[cell].sharpe.unstack("arm")) for cell in CELLS}
    for cell, values in levels(linked).items():
        for c, v in values.items():
            np.testing.assert_allclose(pt(c,"S"+cell), v, rtol=0,atol=1e-8,equal_nan=True)
    heading("Phase 1F. Probability calibration and trade timing", True)
    para("Phase 1E changed the breakout and direction probabilities together. This retrospective replay changed one at a time to measure how each affected the difference in annualised gross Sharpe. The comparison used the same Gate BTC/USDT development years (2023–2025), parameters and trading rules. The two original settings supplied 54 annual accounts, and the two mixed settings supplied 54 new accounts.")
    para("P2 follows a trend with strength conditioned on sign and volatility. Q follows displacement from the trailing mean. In the disagreement group D, trend and displacement have the same sign, so following trend conflicts with reverting to the mean. QD uses Q exactly in D and is neutral elsewhere.")
    para("In a two-digit cell, the first digit selects breakout calibration and the second direction calibration. Each 0 uses raw probabilities and each 1 applies the original calibration. The decision rule combines the training hit-rate cutoff with conditional direction cutoffs of 0.55 and 0.45. Only a flat account can enter. The midpoint replay uses synthetic shorts, 100 ms entry latency, barriers at ±0.5%, a ten-minute deadline, delayed exits and the original recovery rule. Costs are zero.")
    rows = []
    for cell, arm in product(CELLS, ARMS):
        m = linked.loc[cell, arm]
        rows.append([cell+" / "+arm,fmt(100*avg(m.gross_return),2)+"%",fmt(avg(m.sharpe),4),
                     fmt(100*avg(m.max_drawdown_fine),2,False)+"%",f"{avg(m.turnover):,.1f}"])
    table("Mean linked gross metrics, computed within each seed first.",
          ["Cell / arm","Return","Sharpe","Drawdown","Turnover"],rows,3)
    para("Each account compounds 1,096 UTC daily returns including idle days across three years. Sharpe uses the daily arithmetic mean divided by sample standard deviation, multiplied by the square root of 365. The risk-free rate is zero. Drawdown uses the 100 ms equity path with peaks carried across years. A round trip adds two turnover units. The three seeds share the same historical dates.")

    if all(math.isfinite(pt(c, "S"+cell)) for cell in CELLS for c in PAIRS[:2]):
        # Paired panels use the same zero line and range, with a direct mark for each setting.
        vals = [pt(c, "S"+cell) for cell in CELLS for c in PAIRS[:2]]
        lim = max(.1, math.ceil(max(map(abs,vals))*10)/10)
        panel = [r"\begin{figure}[H]\centering\resizebox{.93\linewidth}{!}{%",
                 r"\begin{tikzpicture}[font=\footnotesize,x=1cm,y=1cm]"]
        for k,c in enumerate(PAIRS[:2]):
            base = 7.5*k
            panel.append(fr"\node[font=\bfseries\footnotesize] at ({base+2.6},1.6) {{{c}}};")
            for j in [-1,0,1]:
                y = j*1.1
                panel.append(fr"\draw[GPFInk!25] ({base},{y})--({base+5.2},{y});")
                panel.append(fr"\node[anchor=east] at ({base},{y}) {{$ {j*lim:.1f} $}};")
            for x,label in [(base+.65,"Raw breakout"),(base+4.55,"Calibrated breakout")]:
                panel.append(fr"\node at ({x},-1.42) {{{label}}};")
            for j,style in [("0","GPFTeal"),("1","GPFRust,dashed")]:
                ya, yb = [round(1.1*pt(c,"S"+i+j)/lim,5) for i in ("0","1")]
                panel.append(fr"\draw[{style},thick] ({base+.65},{ya})--({base+4.55},{yb});")
                for x,y in [(base+.65,ya),(base+4.55,yb)]:
                    if j=="0":
                        panel.append(fr"\fill[GPFTeal] ({x},{y}) circle (2pt);")
                    else:
                        panel.append(fr"\draw[GPFRust,thick] ({x-.10},{y-.10}) rectangle ({x+.10},{y+.10});")
        panel += [r"\end{tikzpicture}}", r"\caption{Annualised Sharpe differences by calibration setting. Solid lines use raw direction probabilities and dashed lines use calibrated direction probabilities.}", r"\end{figure}"]
        tx.append("\n".join(panel))

    heading("Changing one probability scale at a time")
    para("For each pair, S is the first arm's linked Sharpe minus the second's, averaged over matched seeds. Each effect compares S across cells. For example, 10 minus 00 changes breakout calibration at raw direction probabilities. The interaction measures how much the effect of one calibration changes when the other is already active.")
    tx.append(r"""\[
 I=S_{11}-S_{10}-S_{01}+S_{00},\qquad
 S_{11}-S_{00}=(S_{10}-S_{00})+(S_{01}-S_{00})+I.
\]""")
    md.append("I = S11 − S10 − S01 + S00. The total change is (S10 − S00) + (S01 − S00) + I.")
    table("Sharpe differences and changes with paired seven-day 95% intervals.",
          ["Setting or change", *PAIRS],
          [[label]+[value(c,e) for c in PAIRS] for e,label in EFFECTS.items()],4)
    para("The two mean effects average over the two orders of calibration and sum to the total. This divides the interaction equally by convention. The direct P2 minus Q difference equals P2 minus QD plus QD minus Q for each cell. Interval endpoints do not add.")
    for c in PAIRS[:2]:
        b = relationship(pt(c,"B0"),pt(c,"B1"))
        p = relationship(pt(c,"D0"),pt(c,"D1"))
        i = result(c,"interaction")
        conclusion = ("is undefined" if not np.isfinite([i.lower,i.upper]).all() else
                      "includes zero" if i.lower <= 0 <= i.upper else "excludes zero")
        para(f"For {c}, breakout calibration contributed {fmt(pt(c,'B_mean'))} Sharpe units and direction calibration {fmt(pt(c,'D_mean'))}, averaged across change orders. The breakout effect {b} when direction calibration changes. The direction effect {p} when breakout calibration changes. The interaction interval {conclusion}.")
    rows = [(c+" / "+EFFECTS[e], pt(c,e),result(c,e).lower,result(c,e).upper)
            for c,e in product(PAIRS[:2],("B_mean","D_mean","interaction"))]
    tx.append(forest(rows, "Mean changes and interactions in Sharpe units. Lines show paired 95% intervals."))

    heading("Which entries changed after abstention?")
    para("Each cell, year and seed was matched on entry timestamp and side. Skipping a call outside D may free an account for a later D trade. Net counts cannot identify a one-to-one substitution.")
    rows = []
    for c,cell in product(PAIRS[1:],CELLS):
        r = match.loc[c,cell]
        rows.append([c+" / "+cell]+[f"{int(v):,}" for v in
                     [r.common,r.left_only_D,r.right_only_D,r.right_only_outside,r.net_D_fills]])
    table("Matched and unique entries across three seeds. A is the first arm, B the second.",
          ["Pair / cell","Common","A only in D","B only in D","B only outside D","Net in D"],rows,4)
    para("Summing log(1 + trade return) gives linked log growth. Common trades cancel. Inside D we subtract unique Q trades from unique QD trades. Outside D only Q enters, so its contribution changes sign. These differences add for log growth alone.")
    rows = []
    for cell in CELLS:
        r = match.loc["QD-Q",cell]
        rows.append([cell]+[fmt(v,5) for v in
                    [r.log_left_only_D,-r.log_right_only_D,r.net_D_log,r.net_outside_log,r.total_log_difference]])
    table("QD minus Q contributions in cumulative log units, averaged over seeds.",
          ["Cell","QD only in D","Less Q only in D","Net in D","Outside D","Total"],rows)
    r = match.loc["QD-Q","11"]
    para(f"With both streams calibrated, QD recorded {int(r.net_D_fills):+,} net entries in D relative to Q. The changed set of D trades contributed {fmt(r.net_D_log,5)} log units, while abstaining elsewhere contributed {fmt(r.net_outside_log,5)}. Those contributions in the raw replay were {fmt(match.loc[('QD-Q','00'),'net_D_log'],5)} and {fmt(match.loc[('QD-Q','00'),'net_outside_log'],5)} respectively.")
    rows = []
    for c,cell in product(PAIRS[1:],CELLS):
        sub = tm[(tm.cell==cell)&(tm.contrast==c)&tm.category.isin(["left_only_D","right_only_D"])]
        blocked = sub.counterpart_screen=="direction_block"
        unavailable = sub.counterpart_state!="flat"
        count = lambda m: int(sub.loc[m,"trades"].sum())
        rows.append([c+" / "+cell]+[f"{v:,}" for v in
                    [count(blocked & ~unavailable),count(~blocked & unavailable),
                     count(blocked & unavailable),count(~blocked & ~unavailable)]])
    table("Why the other account missed an unmatched D trade.",
          ["Pair / cell","Direction only","State only","Both","Neither"],rows,4)
    para("State includes open positions, pending exits and closing ticks. Inside D, QD and Q call identically. P2 and QD can differ at the direction threshold.")

    heading("Consistency across years and resampling horizons")
    year_values = {f: levels(annual.loc[f]) for f in YEARS}
    rows = []
    for c,f in product(PAIRS,YEARS):
        u,v,w,x = [year_values[f][cell][c] for cell in CELLS]
        rows.append([c+" / "+str(2022+f)] + [fmt(z) for z in [u,v,w,x,(v-u+x-w)/2,(w-u+x-v)/2,x-v-w+u]])
    table("Annual differences and calibration effects in Sharpe units.",
          ["Pair / year", *CELLS,"Breakout","Direction","Interaction"],rows,3)
    for c in PAIRS[:2]:
        changes = [year_values[f]["11"][c] - year_values[f]["00"][c] for f in YEARS]
        state = ("has an undefined year" if not np.isfinite(changes).all() else
                 "changes sign across years" if min(changes) < 0 < max(changes) else
                 "does not reverse sign across years")
        by_year = np.array([[year_values[f][cell][c] for cell in CELLS] for f in YEARS])
        raw, b1, d1, both = by_year.T
        reversing = [name for name, effect in [("breakout", b1-raw+both-d1),("direction", d1-raw+both-b1)]
                     if min(effect) < 0 < max(effect)]
        note = ("Sign reversals occurred in the mean " + " and ".join(reversing) + " effect" + ("s." if len(reversing)>1 else ".")
                if reversing else "Neither mean effect reversed sign across years.")
        if not np.isfinite(by_year).all():
            note = "Incomplete annual Sharpe estimates prevent a full comparison by year."
        para(f"For {c}, the change from 00 to 11 {state}. The annual values are " + ", ".join(map(fmt,changes)) + ". " + note)
    para("Annual estimates are descriptive. Linking all years produces a different mean and volatility. Each of 5,000 draws per width resampled contiguous UTC day blocks with replacement inside each year, truncated to that year's length. Matched dates across cells, arms and seeds preserved pairing. All changes were recomputed within each draw.")
    rows = []
    for c,e in product(PAIRS[:2],("B_mean","D_mean","interaction","total")):
        rows.append([c+" / "+EFFECTS[e]]+[ci(c,e,w) for w in (3,7,14)])
    table("Pointwise percentile 95% intervals by block length.",
          ["Comparison","Three days","Seven days","Fourteen days"],rows,4)
    valid = paired.valid_draws
    undef = paired.undefined_draws
    if undef.max() == 0:
        para("All comparisons had 5,000 valid draws at each block length.")
    else:
        para(f"Valid draw counts ranged from {int(valid.min()):,} to {int(valid.max()):,}. Undefined Sharpe values were recorded separately. Exact counts appear in paired.csv.")
    para("These comparisons followed inspection of Phase 1E on previously studied years. Their intervals are exploratory and unadjusted for multiple comparisons. The original calibrated P2 minus Q result remains the Phase 1E comparison. The replay cannot establish net profitability, a learned reversion effect or an advantage from nonlinear gating. No calibration setting was selected.")
    (root/"REPORT.md").write_text("\n\n".join(md)+"\n",encoding="utf-8")
    (root/"results_section.tex").write_text("\n\n".join(tx+[END]),encoding="utf-8")

