#!/usr/bin/env python3
import json, sys
from pathlib import Path
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
sys.path.insert(0, str(Path(__file__).resolve().parent))
from config import BUILD, FIG

OUT=BUILD; FIG.mkdir(exist_ok=True, parents=True)
df=pd.read_csv(OUT/"merged.csv"); res=json.load(open(OUT/"results.json"))
JURY=0.7688; BMEAN=res["baseline"]["mean"]

INK="#1f2933"; BASE="#6C8EBF"; LLM="#E0A458"; POS="#2E8B7F"; NEG="#C45B5B"; GRID="#E6E9ED"; MUTE="#8A94A6"
plt.rcParams.update({"font.size":11,"axes.edgecolor":"#C9CFD8","axes.linewidth":1,
  "text.color":INK,"axes.labelcolor":INK,"xtick.color":INK,"ytick.color":INK,
  "axes.titlesize":13,"axes.titleweight":"bold","figure.dpi":150,"savefig.bbox":"tight",
  "font.family":"DejaVu Sans"})
def short(s): return s.split("/")[-1]

# 1) baseline distribution vs jury mean
fig,ax=plt.subplots(figsize=(8.4,4.4))
ax.hist(df["baseline"].dropna(),bins=np.arange(0.2,0.86,0.05),color=BASE,edgecolor="white",alpha=.92,zorder=3)
ax.axvline(BMEAN,color=NEG,lw=2.4,zorder=5); ax.axvline(JURY,color=POS,lw=2.4,zorder=5)
ax.annotate(f"baseline mean\n{BMEAN:.3f}",(BMEAN,ax.get_ylim()[1]*.86),color=NEG,ha="center",fontsize=10,fontweight="bold")
ax.annotate(f"jury mean\n{JURY:.3f}",(JURY,ax.get_ylim()[1]*.86),color=POS,ha="center",fontsize=10,fontweight="bold")
ax.annotate("",xy=(JURY,ax.get_ylim()[1]*.55),xytext=(BMEAN,ax.get_ylim()[1]*.55),
  arrowprops=dict(arrowstyle="<->",color=MUTE,lw=1.6))
ax.text((BMEAN+JURY)/2,ax.get_ylim()[1]*.60,f"gap +{JURY-BMEAN:.3f}",ha="center",color=MUTE,fontsize=10,fontweight="bold")
ax.set_xlabel("Originality score"); ax.set_ylabel("Number of repos")
ax.set_title("The provided baseline sits ~0.26 below the jury's center of mass")
ax.grid(axis="y",color=GRID,zorder=0); ax.set_axisbelow(True); [s.set_visible(False) for s in (ax.spines["top"],ax.spines["right"])]
fig.savefig(FIG/"fig1_baseline_dist.png"); plt.close(fig)

# 2) baseline vs LLM scatter
fig,ax=plt.subplots(figsize=(7.4,6.4))
m=df.dropna(subset=["baseline","llm"]).copy(); m["d"]=m["llm"]-m["baseline"]
sc=ax.scatter(m["baseline"],m["llm"],c=m["d"],cmap="RdYlGn",vmin=-.65,vmax=.65,s=70,edgecolor=INK,linewidth=.5,zorder=3)
ax.plot([0,1],[0,1],"--",color=MUTE,lw=1.5,zorder=2,label="perfect agreement")
# well-separated points get direct labels
for slug,off in {"defillama/defillama-adapters":(8,-2),"smartcontracts/simple-optimism-node":(8,-2),
                 "risc0/risc0-ethereum":(8,-2),"ethereum/go-ethereum":(-6,6),"argotorg/solidity":(8,6)}.items():
    r=m[m["slug"]==slug]
    if len(r):
        x,y=r["baseline"].iloc[0],r["llm"].iloc[0]
        ax.annotate(short(slug),(x,y),fontsize=8.5,xytext=off,textcoords="offset points",color=INK,
                    ha="right" if off[0]<0 else "left")
# grouped callout for the dense under-credited cluster at ~(0.25, 0.85)
ax.annotate("Under-credited by baseline\n(≈0.25 → 0.85): openzeppelin,\nmev-boost, eips, hevm, evmone, prysm…",
    xy=(0.265,0.85),xytext=(0.285,0.22),fontsize=8.6,color=POS,fontweight="bold",ha="left",
    arrowprops=dict(arrowstyle="->",color=POS,lw=1.4,connectionstyle="arc3,rad=-0.25"))
ax.set_xlim(.15,1); ax.set_ylim(.15,1); ax.set_xlabel("Provided baseline originality"); ax.set_ylabel("LLM interview originality")
ax.set_title(f"Two 'expert' signals barely agree  (r = {res['llm']['pearson_vs_baseline']})")
cb=fig.colorbar(sc,ax=ax,fraction=.046,pad=.04); cb.set_label("LLM − baseline",fontsize=9)
ax.legend(loc="upper left",frameon=False,fontsize=9); ax.grid(color=GRID,zorder=0); ax.set_axisbelow(True)
[s.set_visible(False) for s in (ax.spines["top"],ax.spines["right"])]
fig.savefig(FIG/"fig2_baseline_vs_llm.png"); plt.close(fig)

# 3) divergence diverging bars
lo=res["llm"]["llm_much_lower"]; hi=res["llm"]["llm_much_higher"]
items=sorted(lo+hi,key=lambda x:x["diff"])
labels=[short(x["slug"]) for x in items]; diffs=[x["diff"] for x in items]
cols=[NEG if d<0 else POS for d in diffs]
fig,ax=plt.subplots(figsize=(8.6,6.2))
ax.barh(range(len(items)),diffs,color=cols,edgecolor="white",zorder=3)
ax.set_yticks(range(len(items))); ax.set_yticklabels(labels,fontsize=9.5)
for i,x in enumerate(items):
    ax.text(x["diff"]+(0.012 if x["diff"]>0 else -0.012),i,f"{x['baseline']:.2f}→{x['llm']:.2f}",
            va="center",ha="left" if x["diff"]>0 else "right",fontsize=8,color=INK)
ax.axvline(0,color=INK,lw=1); ax.set_xlim(-.4,.8)
ax.set_xlabel("LLM rating − baseline rating"); ax.set_title("Where the two signals disagree most")
ax.text(-.38,len(items)-1.4,"LLM higher\n(under-credited original work)",color=POS,fontsize=9.5,fontweight="bold",ha="left",va="center")
ax.text(.30,1.1,"LLM lower\n(over-credited glue / wrappers)",color=NEG,fontsize=9.5,fontweight="bold",ha="left",va="center")
ax.grid(axis="x",color=GRID,zorder=0); ax.set_axisbelow(True); [s.set_visible(False) for s in (ax.spines["top"],ax.spines["right"],ax.spines["left"])]
fig.savefig(FIG/"fig3_divergence.png"); plt.close(fig)

# 4) theme originality grouped barh (sorted by llm)
th=pd.DataFrame(res["themes"]).sort_values("llm_mean")
y=np.arange(len(th)); h=.38
fig,ax=plt.subplots(figsize=(8.8,6.6))
ax.barh(y+h/2,th["llm_mean"],h,color=LLM,label="LLM interview",edgecolor="white",zorder=3)
ax.barh(y-h/2,th["baseline_mean"],h,color=BASE,label="Provided baseline",edgecolor="white",zorder=3)
ax.axvline(JURY,color=POS,lw=1.8,ls="--",zorder=4); ax.text(JURY+.005,len(th)-.4,f"jury mean {JURY:.3f}",color=POS,fontsize=8.5,fontweight="bold")
ax.set_yticks(y); ax.set_yticklabels([f"{r.theme}  (n={r.n})" for r in th.itertuples()],fontsize=9.5)
ax.set_xlim(0,1); ax.set_xlabel("Mean originality"); ax.set_title("Originality by ecosystem category: LLM separates, baseline compresses")
ax.legend(loc="lower right",frameon=False,fontsize=9.5); ax.grid(axis="x",color=GRID,zorder=0); ax.set_axisbelow(True)
[s.set_visible(False) for s in (ax.spines["top"],ax.spines["right"])]
fig.savefig(FIG/"fig4_theme_originality.png"); plt.close(fig)

# 5) correlation bars
corr=res["correlations_with_baseline"]; names={"log_stars":"Stars (log)","log_forks":"Forks (log)","age_years":"Age (years)","days_since_push":"Days since push","size_kb":"Repo size","subs":"Watchers"}
ks=list(corr.keys()); vals=[corr[k] for k in ks]
fig,ax=plt.subplots(figsize=(7.8,4.4))
ax.axvspan(-.2,.2,color="#F3F0E9",zorder=0); ax.text(0,len(ks)-.3,"|r| < 0.2  → negligible",ha="center",fontsize=9,color=MUTE,style="italic")
ax.barh(range(len(ks)),vals,color=[POS if v>=0 else NEG for v in vals],edgecolor="white",zorder=3)
ax.set_yticks(range(len(ks))); ax.set_yticklabels([names[k] for k in ks])
for i,v in enumerate(vals): ax.text(v+(.01 if v>=0 else -.01),i,f"{v:+.2f}",va="center",ha="left" if v>=0 else "right",fontsize=9)
ax.axvline(0,color=INK,lw=1); ax.set_xlim(-.4,.4); ax.set_xlabel("Pearson correlation with baseline originality")
ax.set_title("GitHub popularity & age barely predict originality")
ax.grid(axis="x",color=GRID,zorder=0); ax.set_axisbelow(True); [s.set_visible(False) for s in (ax.spines["top"],ax.spines["right"],ax.spines["left"])]
fig.savefig(FIG/"fig5_corr.png"); plt.close(fig)

# 6) language composition
langs=res["github"]["languages"]; top=dict(list(langs.items())[:10]); other=sum(list(langs.values())[10:])
if other: top["Other"]=other
fig,ax=plt.subplots(figsize=(7.6,4.6))
ks=list(top.keys())[::-1]; vs=[top[k] for k in ks]
ax.barh(range(len(ks)),vs,color=BASE,edgecolor="white",zorder=3)
ax.set_yticks(range(len(ks))); ax.set_yticklabels(ks)
for i,v in enumerate(vs): ax.text(v+.2,i,str(v),va="center",fontsize=9.5)
ax.set_xlabel("Number of repos"); ax.set_title("Primary language across the 98 Level-2 repos")
ax.grid(axis="x",color=GRID,zorder=0); ax.set_axisbelow(True); [s.set_visible(False) for s in (ax.spines["top"],ax.spines["right"],ax.spines["left"])]
fig.savefig(FIG/"fig6_languages.png"); plt.close(fig)

# 7) dataset landscape: stars(log) + age
fig,axes=plt.subplots(1,2,figsize=(10,4.1))
s=df["stars"].dropna()
axes[0].hist(np.log10(s.clip(lower=1)),bins=12,color=BASE,edgecolor="white",zorder=3)
axes[0].set_xlabel("log10(stars)"); axes[0].set_ylabel("repos"); axes[0].set_title(f"Stars (median {int(s.median())}, max {int(s.max()):,})",fontsize=11)
axes[1].hist(df["age_years"].dropna(),bins=12,color=LLM,edgecolor="white",zorder=3)
axes[1].set_xlabel("age (years)"); axes[1].set_title(f"Repo age (median {df['age_years'].median():.1f} yrs)",fontsize=11)
for ax in axes: ax.grid(axis="y",color=GRID,zorder=0); ax.set_axisbelow(True); [sp.set_visible(False) for sp in (ax.spines["top"],ax.spines["right"])]
fig.suptitle("Dataset at a glance: mature, actively-maintained, popularity-skewed",fontweight="bold",y=1.02)
fig.savefig(FIG/"fig7_landscape.png"); plt.close(fig)

print("charts written:", sorted(p.name for p in FIG.glob("*.png")))
