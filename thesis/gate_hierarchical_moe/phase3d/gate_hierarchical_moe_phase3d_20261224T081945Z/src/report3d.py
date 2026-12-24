"""Generate a historical Phase 3D report from verified statistical and diagnostic outputs.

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
import json
import stats3d as st
from stats3d import ARMS, CUTS, DAYS, SEEDS, YEARS, policies, registry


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
    return float(row[field]) if row[field] not in ("", "NA") else np.nan


def _frac(a, b):
    return a/b if b else np.nan


def _fmt(n, digits=3):
    if not math.isfinite(n):
        return "NA"
    return f"{0 if round(n,digits)==0 else n:,.{digits}f}"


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
        for stem in PLOTS:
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


PLOTS = ("wealth","selection","payoffs","intervals")
PRIMARY = "N@value-N@matched"
THESIS = "N@value-A@value"
INTERACTION = "(N@value-A@value)-(N@native-A@native)"
PAIRS = ("N@matched","N@native","N@p20","A@value")
DAYS_TOTAL = sum(DAYS)

def _input(root):
    root = Path(root)
    tables = root/"review"/"tables"
    ci = _idx(_rows(tables/"contrasts.csv"), "contrast", "block_days")
    if set(ci) != {(c,str(w)) for c in registry() for w in st.BLOCK_DAYS}:
        raise ValueError("incomplete interval registry")
    summary = _idx(_rows(tables/"seed_summary.csv"),"period","policy")
    sens = _idx(_rows(tables/"sensitivity.csv"),"period","contrast","seed")
    annual = _idx(_rows(tables/"annual.csv"),"year","seed","policy")
    if (len(summary),len(sens),len(annual)) != (36,189,72):
        raise ValueError("incomplete economics")
    cells = {}
    for year in YEARS:
        for seed in SEEDS:
            key=f"fold{year-2022}_seed{seed}"
            model=json.loads((root/"models"/(key+".json")).read_text(encoding="utf-8"))
            if (model["year"],model["seed"])!=(year,seed):
                raise ValueError("model identity")
            r,_=st._read(root/"cells"/key/"economics.npz",year,seed)
            def diag(name,*cols,where=None):
                rows=_rows(root/"cells"/key/"diagnostics"/(name+".csv"))
                return _idx(rows,*cols,where=where)
            p=diag("policy_exposure","policy")
            m=diag("entry_matching","left","right")
            b=diag("value_bins","arm","bin")
            g=diag("value_groups","arm","group",where=lambda t:t["side"]=="all")
            ex=diag("exit_classes","policy","category",where=lambda t:t["side"]=="all")
            for pol in policies():
                row=p[pol,]
                a=annual[str(year),str(seed),pol]
                if (int(row["fills"])*2!=float(a["turnover"]) or
                    abs(float(row["terminal"])-1-float(a["gross_return"]))>st.ATOL or
                    sum(int(ex[pol,k]["count"]) for k in ("hit","gap","timeout"))!=int(row["fills"])):
                    raise ValueError("inconsistent accounts "+key+" "+pol)
            for arm in ARMS:
                cnt=int(g[arm,"all"]["n"])
                if (sum(int(b[arm,"b"+str(i)]["n"]) for i in range(8))!=cnt or
                    sum(int(g[arm,h]["n"]) for h in ("accepted","vetoed"))!=cnt):
                    raise ValueError("candidate support "+key+" "+arm)
            for comp in PAIRS:
                row=m["N@value",comp]
                if (int(row["matched"])+int(row["left_only"])!=int(p["N@value",]["fills"]) or
                    int(row["matched"])+int(row["right_only"])!=int(p[comp,]["fills"])):
                    raise ValueError("entry matching "+key+" "+comp)
            cells[year,seed]=dict(p=p,b=b,m=m,g=g,ex=ex,model=model,r=r)
    return dict(cells=cells,summary=summary,ci=ci,sens=sens)


def _pool(d,part,key,field):
    rows=[cell[part][key] for cell in d["cells"].values()]
    n=sum(int(r["n"]) for r in rows)
    return n,_frac(sum(int(r["n"])*float(r[field]) for r in rows if int(r["n"])),n)


def _figures(data,out):
    os.environ.setdefault("MPLCONFIGDIR",str(out.parent/".mpl3d"))
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size":8,"axes.spines.top":False,"axes.spines.right":False,
                         "legend.frameon":False,"pdf.fonttype":42})
    target=out/"figures"
    target.mkdir(exist_ok=True,parents=True)
    colors=("#34536e","#bf6a27","#007c70","#794e92")
    cells=data["cells"]
    def finish(fig,name):
        for ax in fig.axes:
            ax.set_axisbelow(True)
            ax.grid(axis="y",alpha=.20)
        st._atomic(target/(name+".pdf"),lambda path:fig.savefig(path,format="pdf",
            metadata={"CreationDate":None,"ModDate":None}))
        plt.close(fig)

    fig,axes=plt.subplots(2,3,figsize=(7,3.8),layout="constrained",sharex=True,sharey="row")
    for j,s in enumerate(SEEDS):
        for k,r in enumerate(CUTS):
            i=policies().index("N@"+r)
            wealth=np.cumprod(1+np.r_[0.,np.concatenate([cells[y,s]["r"][i] for y in YEARS])])
            axes[0,j].plot(wealth,label=r,color=colors[k],lw=1)
            axes[1,j].plot(100*(1-wealth/np.maximum.accumulate(wealth)),color=colors[k],lw=1)
        axes[0,j].set_title(f"N, seed {s}")
        for ax in axes[:,j]:
            ax.set_xticks([0,366,731],["Start","End 2024","End 2025"])
            ax.axvline(366,color="#999999",lw=.6)
    axes[0,0].set_ylabel("Gross wealth")
    axes[1,0].set_ylabel("Close drawdown (%)")
    axes[0,1].legend(ncol=4,loc="lower center",bbox_to_anchor=(.5,1.12))
    finish(fig,"wealth")

    fig,axes=plt.subplots(2,2,figsize=(7,4.2),layout="constrained")
    x=np.arange(6)
    lab=[f"{y%100}/{s}" for y,s in cells]
    for ax in axes.flat:
        ax.set_xticks(x,lab)
    ax=axes[0,0]
    ax.set_title("Prior Q4 fills per day")
    for j,col in enumerate(("target","attained")):
        ax.bar(x+(j-.5)*.4,[c["model"][col]/92 for c in cells.values()],.38,
               color=colors[j+2],label=("value","matched")[j])
    ax.legend(loc="upper left",ncol=2,fontsize=7)
    ax.set_ylim(0,ax.get_ylim()[1]*1.3)
    for ax,key,title in [(axes[0,1],"fills","Evaluation fills per day"),
                         (axes[1,0],"approved","Assumed-flat approvals per day")]:
        ax.set_title(title)
        for k,cut in enumerate(CUTS):
            ax.bar(x+(k-1.5)*.215,[int(c["p"]["N@"+cut,][key])/DAYS[YEARS.index(y)]
                         for (y,s),c in cells.items()],.20,color=colors[k],label=cut)
        ax.set_ylim(0,ax.get_ylim()[1]*1.38)
        ax.legend(ncol=2,loc="upper left",fontsize=7)
    ax=axes[1,1]
    ax.set_title("Entries exclusive to one N rule")
    for j,col in enumerate(("left_only","right_only")):
        ax.bar(x+(j-.5)*.4,[int(c["m"]["N@value","N@matched"][col]) for c in cells.values()],
               .38,color=colors[j+2],label=("value","matched")[j])
    ax.legend(ncol=2,loc="upper left",fontsize=7)
    ax.set_ylim(0,ax.get_ylim()[1]*1.3)
    finish(fig,"selection")

    fig,axes=plt.subplots(2,1,figsize=(7,3.9),layout="constrained",sharex=True)
    for k,col in enumerate(("pred_bp","actual_bp")):
        n,vals=zip(*[_pool(data,"b",("N","b"+str(i)),col) for i in range(8)])
        axes[0].plot(np.arange(8),vals,"o-",color=colors[k],label=("Predicted","Realized")[k])
    axes[0].axhline(0,color="grey",lw=.6)
    axes[0].set_ylabel("Mean gross bp")
    axes[0].legend(ncol=2)
    axes[1].bar(np.arange(8),n,color=colors[2])
    axes[1].set_ylabel("Settled candidates")
    axes[1].set_xticks(np.arange(8),["<−5","−5 to −2","−2 to −1","−1 to 0","0 to 1","1 to 2","2 to 5","5+"])
    axes[1].set_xlabel("N predicted payoff (bp), lower endpoint included")
    finish(fig,"payoffs")

    names=list(registry())
    fig,ax=plt.subplots(figsize=(7,5.6),layout="constrained")
    ax.axvline(0,color="gray",lw=.75)
    for i,name in enumerate(names):
        r=data["ci"][name,"7"]
        est,lo,hi=(_get(r,k) for k in ("estimate","lo","hi"))
        color=colors[2] if name==PRIMARY else colors[1] if name in (THESIS,INTERACTION) else colors[0]
        if np.isfinite(lo) and np.isfinite(hi):
            ax.plot([lo,hi],[i,i],color=color,lw=1.2,ls="--" if int(r["undefined"]) else "-")
        if np.isfinite(est):
            ax.scatter(est,i,s=15,color=color,zorder=3)
        else:
            ax.annotate("NA",(0,i),xytext=(4,0),textcoords="offset points",va="center")
    ax.set_yticks(range(len(names)),names,fontsize=7)
    ax.set_xlabel("Mean paired difference in annualized Sharpe")
    ax.invert_yaxis()
    finish(fig,"intervals")

def _describe(ci):
    if not math.isfinite(_get(ci,"estimate")):
        return "At least one required path has undefined Sharpe, so the paired estimate is unavailable."
    if int(ci["undefined"]):
        return "Undefined draws limit interpretation. Any finite limits condition on defined draws."
    if float(ci["lo"]) > 0:
        return "The pointwise interval favors the first rule over this historical period."
    if float(ci["hi"]) < 0:
        return "The pointwise interval favors the comparator over this historical period."
    return "The pointwise interval includes zero."

def _texts(data):
    """Make Markdown and native LaTeX from the same keyed aggregate records."""
    summary,ci,cells=data["summary"],data["ci"],data["cells"]
    md,tex=[],[]
    def esc(s):
        return str(s).replace("%",r"\%").replace("_",r"\_").replace("&",r"\&")
    def heading(s,level=2):
        md.append("#"*level+" "+s)
        tex.append("\\"+("subsection" if level==1 else "subsubsection")+"{"+esc(s)+"}")
    def para(s):
        md.append(s)
        tex.append(esc(s))
    def table(headers,rows):
        rows=[list(map(str,row)) for row in rows]
        md.append("\n".join("| "+" | ".join(r)+" |" for r in [headers,["---"]*len(headers),*rows]))
        # Values are finite formatted numerics or NA. Keep a portable, editable native table.
        body=[r"\begin{center}\small\setlength{\tabcolsep}{4pt}",
              r"\begin{tabular}{@{}l"+"r"*(len(headers)-1)+r"@{}}\toprule",
              " & ".join(map(esc,headers))+r"\\\midrule"]
        body.extend(" & ".join(map(esc,row))+r"\\" for row in rows)
        tex.append("\n".join(body+[r"\bottomrule\end{tabular}\end{center}"]))
    def figure(name,caption):
        md.append(f"Figure [{name}](figures/{name}.pdf). {caption}")
        tex.append(r"\begin{figure}[!htbp]\centering"+"\n"+
                   r"\includegraphics[width=.98\linewidth]{figures/"+name+".pdf}\n"+
                   r"\caption{"+esc(caption)+r"}\label{fig:phase3d"+name+"}\n"+r"\end{figure}")
    def s(period,p,m):
        return float(summary[str(period),p][m+"_mean"])
    def delta(k,period="linked"):
        return float(np.mean([float(data["sens"][str(period),k,str(seed)]["sharpe"]) for seed in SEEDS]))
    def describe(label,k):
        row=ci[k,"7"]
        f=lambda m:_fmt(_get(row,m),4)
        para(f"{label} changed mean linked Sharpe by {f('estimate')} with a paired seven-day 95% interval "
             f"of [{f('lo')}, {f('hi')}]. {_describe(row)} "
             f"Annual differences were {_fmt(delta(k,2024),4)} in 2024 and {_fmt(delta(k,2025),4)} in 2025.")
    def fills(p):
        return sum(int(c["p"][p,]["fills"]) for c in cells.values())
    def match(comp,field):
        return sum(int(c["m"]["N@value",comp][field]) for c in cells.values())
    def econ(period,pols):
        rows=[]
        for p in pols:
            f=lambda m:s(period,p,m)
            rows.append([p,_fmt(f("gross_return")*100,2),_fmt(f("sharpe"),4),
                         _fmt(float(summary[str(period),p]["sharpe_sd"]),4),
                         _fmt(f("max_drawdown")*100,2),_fmt(f("turnover"),1)])
        table([("Linked policy" if period=="linked" else period+" policy"),"Gross %","Sharpe","Seed SD","Max DD %","Turnover"],rows)

    heading("Phase 3D. Estimating the value of entering a trade",1)
    para("This retrospective Gate BTC/USDT study compares 12 entry policies across 2024 and 2025. "
         "Each seed used forecasts from the appropriate historical fold. F combined four frozen experts equally, "
         "A used affine gating and N used neural gating. The models and exit rules stayed fixed.")
    describe("For N, the payoff screen relative to the frequency control",PRIMARY)
    describe("With the payoff screen, neural relative to affine gating",THESIS)
    describe("The neural advantage under the payoff screen relative to its original advantage",INTERACTION)
    nv,nm=fills("N@value"),fills("N@matched")
    para(f"The N payoff and frequency rules filled {nv:,} and {nm:,} entries across three seeds. "
         f"Of the payoff entries, {match('N@matched','left_only'):,} were absent from the frequency control, "
         f"including {match('N@matched','left_blocked_other'):,} when that account was occupied. "
         "The prior-quarter match does not ensure equal evaluation activity. Differences in turnover and time "
         "exposed can also affect returns.")
    econ("linked",["N@native","N@p20","N@matched","N@value","A@value","F@value"])
    para("All economics are gross of costs. Maximum drawdown uses intraday marks. Seed SD measures Sharpe "
         "dispersion among three fits sharing 731 dates. These years had already been inspected. "
         "The evidence is exploratory and cannot establish net profitability or justify changing an active policy.")

    heading("Chronology and payoff target")
    para("The 2024 regressions used January through September 2023. The 2025 fits used January 2023 through "
         "September 2024. The preceding fourth quarter in each case determined the frequency control. "
         "Inputs came from each origin's historical model vintage. Only settled outcomes before the applicable "
         "cutoff entered a fit. The three seeds never shared a fitted regression.")
    para("Every eligible F proposal with conditional upward probability p at least 0.55 or at most 0.45 "
         "contributed a long or short training candidate before any breakout filter. Each hypothetical order "
         "assumed a flat account. An unavailable next 100 ms entry canceled for zero payoff. Actual exits used "
         "the first inclusive 0.5% barrier or ten-minute expiry followed by a one-slot delay. A final-slot hit "
         "had priority. Positions remained exposed through gaps until recovery.")
    para("Let b denote the breakout forecast, q the conditional probability favoring the proposed side, "
         "m equal twice q minus one and s the side sign. Within each training window the regression standardized "
         "the three inputs by population moments. Near-constant columns received zero. The intercept was unpenalized.")
    eqs=[r"x_i=(b_i,m_i,b_i m_i),\quad z_i=(x_i-\mu)/\sigma,\quad v_i=\alpha+z_i^\top\beta,",
         r"y_i=10^4 s_i(P_{\rm exit}/P_{\rm entry}-1),\qquad \min_{\alpha,\beta}\ n^{-1}\sum_{i=1}^{n}(y_i-v_i)^2+0.01\|\beta\|_2^2."]
    for eq in eqs:
        md.append("$$\n"+eq+"\n$$")
        tex.append(r"\["+eq+r"\]")
    para("The fitted response estimates isolated submission payoff in basis points. It assumes conditional "
         "symmetry of long and short proposals. It cannot value the next opportunity or optimize Sharpe. "
         "Each fit transfers unchanged from F to A and N. Overlapping targets are dependent.")
    heading("Historical frequency control")
    para("Native uses the original fold cutoff. The p20 rule requires a breakout probability of at least 20%. "
         "Value adds a strictly positive predicted payoff to native eligibility. Matched adds a breakout cutoff "
         "chosen by comparing actual prior-quarter N fill counts on a 0.005 grid from zero to one. The smallest "
         "cutoff wins ties. A zero target turns matching off and the matched account abstains. Each simulation "
         "starts flat, permits one open position and forbids direct reversal.")
    rows=[]
    for (y,seed),c in cells.items():
        a=c["model"]
        cutoff="OFF" if a["cutoff"] is None else _fmt(a["cutoff"])
        rows.append([f"{y}/{seed}",_fmt(a["n"],0),cutoff,a["target"],a["attained"],
                     c["p"]["N@value",]["fills"],c["p"]["N@matched",]["fills"]])
    table(["Year/seed","Fit rows","Cutoff","Q4 goal","Q4 fills","N value","N matched"],rows)
    para("The last two columns give evaluation-year fills. The cutoff is the added threshold before the "
         "upcoming year's native floor. The prior quarter uses its own historical floor.")
    figure("selection","N frequency matching and realized activity. Labels show year and seed. "
           "Quarterly rates include all 92 days. Annual rates include all calendar days.")
    heading("Payoff ranking and portfolio selection")
    av,aa=_pool(data,"g",("N","accepted"),"actual_bp")
    bv,ba=_pool(data,"g",("N","vetoed"),"actual_bp")
    if av and bv:
        verdict=("higher" if aa>ba else "lower" if aa<ba else "equal")
        para(f"N assigned positive scores to {av:,} settled proposals averaging {_fmt(aa)} bp. "
             f"The other {bv:,} averaged {_fmt(ba)} bp. The approved group had {verdict} mean gross "
             "payoff on this historical sample. This pooled comparison includes overlapping and blocked proposals.")
    else:
        para(f"N accepted {av:,} and vetoed {bv:,} settled proposals. One group is empty, so this sample "
             "cannot compare the two payoff groups.")
    rows=[]
    for arm in ARMS:
        for group in ("accepted","vetoed"):
            n,pred=_pool(data,"g",(arm,group),"pred_bp")
            _,obs=_pool(data,"g",(arm,group),"actual_bp")
            rows.append([arm,group,_fmt(n,0),_fmt(pred),_fmt(obs),_fmt(pred-obs)])
    table(["Arm","Group","Settled","Predicted bp","Actual bp","Bias bp"],rows)
    para("Counts cover hypothetical direction-qualified native proposals pooled over both years and seeds. "
         "Bias is prediction minus outcome. Unsettled proposals are excluded from payoff means. "
         "These overlapping observations cannot be compounded as a portfolio.")
    figure("payoffs","N predictions and isolated payoffs with support by score bin. An empty bin has no mean. "
           "An exact zero belongs to the nonnegative bin and is vetoed.")
    heading("Account paths and exit mechanisms")
    para("Entry matching uses execution timestamp and side. An omitted trade can free capacity for another "
         "signal. The table compares N value to each alternative. Replacement counts refer to N value entries "
         "when the comparison account was occupied.")
    table(["Comparator","Common","Value only","Other only","Replacement"],
          [[p,*[_fmt(match(p,k),0) for k in ("matched","left_only","right_only","left_blocked_other")]] for p in PAIRS])
    rows=[]
    for p in policies():
        def logsum(k):
            return sum(float(c["ex"][p,k]["log_growth"]) for c in cells.values())/len(SEEDS)
        expo=sum(float(c["p"][p,]["exposure"])*DAYS[YEARS.index(y)] for (y,_),c in cells.items())/(DAYS_TOTAL*3)
        rows.append([p,_fmt(fills(p),0),_fmt(100*expo,2),*[_fmt(logsum(k),4) for k in ("hit","timeout","gap")]])
    table(["Policy","Fills","Exposed %","Hit log","Expiry log","Gap log"],rows)
    para("Fills pool six annual accounts per policy. Exposure uses elapsed time. The last three columns "
         "sum log wealth by exit mechanism within a seed and then average over seeds. They add to mean log "
         "wealth and cannot decompose Sharpe. A known hit can still lead to delayed execution during a gap.")
    figure("wealth","N gross wealth and daily-close drawdown by seed. The 2025 account starts flat "
           "with prior wealth carried forward. The primary drawdown measure uses finer marks.")
    heading("Annual and linked gross performance")
    para("Returns compound across calendar dates. Sharpe uses the daily mean divided by the sample standard "
         "deviation and scaled by the square root of 365. The risk-free rate is zero. Fine-grid drawdown carries "
         "earlier peaks across the year boundary. Turnover sums absolute changes in position, two per round trip. "
         "The tables average annual or linked metrics across seeds. An undefined Sharpe propagates as NA.")
    for period in ("2024","2025","linked"):
        econ(period,policies())

    heading("Paired inference")
    para("Differences use linked Sharpe within seed before averaging across seeds. The bootstrap draws "
         "nonwrapping blocks separately by year with the same indices for every seed and policy. Each block "
         "width uses 5,000 draws. Limits are pointwise linear 2.5% and 97.5% quantiles. If any required seed "
         "has undefined Sharpe, the draw is undefined. Finite-only intervals are conditional. The analysis "
         "does not refit within draws or adjust for multiple comparisons.")
    rows=[]
    for k in (PRIMARY,THESIS,INTERACTION):
        for w in st.BLOCK_DAYS:
            a=ci[k,str(w)]
            title={PRIMARY:"Decision",THESIS:"Gate",INTERACTION:"Interaction"}[k]
            rows.append([title,w,*[_fmt(_get(a,t),4) for t in ("estimate","lo","hi")],a["valid"],a["undefined"]])
    table(["Comparison","Days","Estimate","Lower","Upper","Valid","Undefined"],rows)
    para("Decision compares N value with N matched. Gate compares N and A under the value rule. Interaction "
         "subtracts the native N minus A contrast from the corresponding value contrast.")
    figure("intervals","All 21 linked Sharpe contrasts with seven-day 95% intervals. Dashed limits are "
           "conditional on finite draws. NA indicates an undefined estimate.")
    heading("Interpretation and next test")
    para("Each year has a different forecast vintage. The second payoff fit also uses earlier 2024 outcomes. "
         "Uncertainty therefore conditions on the fitted policies. An advantage common to F and A cannot by "
         "itself establish incremental neural gating value. Differences in fill frequency and exposure may "
         "explain part of any observed performance gap. A confirmatory study should freeze the rule in advance, "
         "test on genuinely new observations and preserve the original comparison arms.")
    md.append("## Paired Sharpe comparisons by year and linked period")
    md.append("The table shows means of within-seed differences. Limits use seven-day blocks. "
              "A count below 5,000 makes finite-only intervals conditional. NA means undefined.")
    lines=["| Contrast | 2024 | 2025 | Linked | Lower | Upper | Valid |",
           "| --- | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for k in registry():
        r=ci[k,"7"]
        fields=[k,*[_fmt(delta(k,y),4) for y in YEARS],
                *[_fmt(_get(r,f),4) for f in ("estimate","lo","hi")],r["valid"]]
        lines.append("| "+" | ".join(fields)+" |")
    md.append("\n".join(lines))
    md.append("## Audit trail")
    md.append("The tables directory contains annual and linked economics, seed summaries, sensitivity by year "
              "and seed, and all 63 interval records. Cell diagnostics retain candidate support, side-specific "
              "errors, cancellations, gaps and episode contributions. The 26,316 daily observations cover "
              "731 unique dates. Compact verification reproduces aggregate calculations and cannot recover "
              "individual quotes, checkpoints or trades.")
    wrapper=r"""\documentclass[a4paper,10pt]{article}
\usepackage[margin=21mm]{geometry}
\usepackage{amsmath,booktabs,graphicx}
\setcounter{secnumdepth}{0}
\setlength{\parskip}{4pt}
\setlength{\parindent}{0pt}
\begin{document}
\input{results_section.tex}
\end{document}
"""
    return {"standalone.tex":wrapper,"REPORT.md":"\n\n".join(md)+"\n","results_section.tex":"\n\n".join(tex)+"\n"}


def verify_text(root: Path,out=None):
    out=Path(out) if out is not None else Path(root)/"review"
    for filename,expected in _texts(_input(Path(root))).items():
        if (out/filename).read_bytes()!=expected.encode("utf-8"):
            raise ValueError(f"{filename} differs from recomputed report")
    return True


def build(root: Path):
    root=Path(root)
    out=root/"review"
    data=_input(root)
    for filename,content in _texts(data).items():
        st._atomic(out/filename,lambda tmp:tmp.write_bytes(content.encode("utf-8")))
    _figures(data,out)
    compile_tex(out)
    verify_text(root,out)
    return dict(report="REPORT.md",latex="results_section.tex",pdf="standalone.pdf",figures=len(PLOTS))


if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root",type=Path)
    parser.add_argument("--verify",action="store_true",help="recompute report text only")
    opt=parser.parse_args()
    print(verify_text(opt.root) if opt.verify else build(opt.root))
