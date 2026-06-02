#!/usr/bin/env python3
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np, matplotlib, json
matplotlib.use("Agg"); import matplotlib.pyplot as plt
import harness as h
from config import FIG as FIG_PATH
FIG=str(FIG_PATH)
INK="#1f2933"; BASE="#6C8EBF"; LLM="#E0A458"; POS="#2E8B7F"; NEG="#C0524F"; GRID="#E6E9ED"; MUTE="#8A94A6"; ACC="#1b3a5b"
plt.rcParams.update({"font.size":11,"axes.edgecolor":"#C9CFD8","text.color":INK,"axes.labelcolor":INK,
  "xtick.color":INK,"ytick.color":INK,"axes.titlesize":13,"axes.titleweight":"bold","figure.dpi":150,
  "savefig.bbox":"tight","font.family":"DejaVu Sans"})

labels=["A · EDA prior","B · triangulated","C · robust ensemble"]
pred =[0.1506,0.0308,0.0189]
act  =[0.1506,0.0404,0.0302]
x=np.arange(3); w=0.36
fig,ax=plt.subplots(figsize=(8.8,5.0))
b1=ax.bar(x-w/2,pred,w,color=MUTE,edgecolor="white",label="Predicted (from May constraints)",zorder=3)
b2=ax.bar(x+w/2,act,w,color=ACC,edgecolor="white",label="Actual (June leaderboard)",zorder=3)
ax.axhline(0.0277,color=NEG,lw=1.8,ls="--",zorder=4)
ax.text(2.46,0.0277,"best so far 0.0277",color=NEG,fontsize=8.6,fontweight="bold",va="bottom",ha="right")
for xi,p,a in zip(x,pred,act):
    ax.text(xi-w/2,p+0.003,f"{p:.3f}",ha="center",fontsize=9,color=INK)
    ax.text(xi+w/2,a+0.003,f"{a:.3f}",ha="center",fontsize=9,color=ACC,fontweight="bold")
# annotate the gaps
ax.annotate("exact",(0,0.1506),xytext=(0,0.131),ha="center",fontsize=9,color=POS,fontweight="bold")
for xi,p,a in [(1,0.0308,0.0404),(2,0.0189,0.0302)]:
    ax.annotate(f"+{a-p:.3f}\n(drift)",(xi+w/2,a),xytext=(xi+w/2+0.07,a+0.022),fontsize=8.4,color=NEG,fontweight="bold",
                arrowprops=dict(arrowstyle="->",color=NEG,lw=1))
ax.set_xticks(x); ax.set_xticklabels(labels,fontsize=10.5)
ax.set_ylabel("Mean absolute error (lower = better)"); ax.set_ylim(0,0.17)
ax.set_title("Predicted vs actual: ordering held, A exact, B/C ran hot on a drifted jury")
ax.legend(loc="upper right",frameon=False,fontsize=9.5); ax.grid(axis="y",color=GRID,zorder=0); ax.set_axisbelow(True)
[s.set_visible(False) for s in (ax.spines["top"],ax.spines["right"])]
fig.savefig(f"{FIG}/fig10_results.png"); plt.close(fig)
print("wrote fig10_results.png")
