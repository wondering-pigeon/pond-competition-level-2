#!/usr/bin/env python3
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
import harness as h
from config import BUILD, FIG as FIG_PATH
FIG=str(FIG_PATH)

INK="#1f2933"; BASE="#6C8EBF"; LLM="#E0A458"; POS="#2E8B7F"; NEG="#C0524F"; GRID="#E6E9ED"; MUTE="#8A94A6"; ACC="#1b3a5b"
plt.rcParams.update({"font.size":11,"axes.edgecolor":"#C9CFD8","text.color":INK,"axes.labelcolor":INK,
  "xtick.color":INK,"ytick.color":INK,"axes.titlesize":13,"axes.titleweight":"bold","figure.dpi":150,
  "savefig.bbox":"tight","font.family":"DejaVu Sans"})

# proxy & true for the 25 historical
proxy=np.array([np.abs(h.H[i]-h.WSTAR).mean() for i in range(len(h.H))])
true=h.S
_fv=np.load(BUILD/"final_vectors.npz")
A=_fv["A"]
B=_fv["B"]
Cv=_fv["C"]

# ---- fig8: calibration / triangulation validation ----
fig,ax=plt.subplots(figsize=(8.2,5.4))
xs=np.linspace(0,max(proxy.max(),0.18),100)
ax.fill_between(xs,h.CAL_A*xs+h.CAL_B-h.CAL_SD,h.CAL_A*xs+h.CAL_B+h.CAL_SD,color=ACC,alpha=.10,zorder=1,label=f"±{h.CAL_SD:.3f} (resid)")
ax.plot(xs,h.CAL_A*xs+h.CAL_B,color=ACC,lw=2,zorder=3,label=f"calibration: true ≈ {h.CAL_A:.2f}·proxy + {h.CAL_B:.3f}")
ax.scatter(proxy,true,s=46,color=BASE,edgecolor=INK,linewidth=.4,zorder=4,label="25 historical submissions (real scores)")
offs={"A · EDA prior":(8,8),"B · triangulated":(10,-4),"C · robust ensemble":(-6,12)}
has={"A · EDA prior":"left","B · triangulated":"left","C · robust ensemble":"left"}
for W,lab,col in [(A,"A · EDA prior",LLM),(B,"B · triangulated",POS),(Cv,"C · robust ensemble",ACC)]:
    px=h.predict_score(W); ax.scatter([px],[h.expected_true_score(W)],s=160,marker="*",color=col,edgecolor=INK,linewidth=.6,zorder=6)
    ax.annotate(lab,(px,h.expected_true_score(W)),xytext=offs[lab],textcoords="offset points",fontsize=9.5,fontweight="bold",color=col,ha=has[lab])
ax.set_xlabel("Proxy: mean |W − triangulated target W*|"); ax.set_ylabel("Leaderboard score (mean abs error)")
ax.set_title("Triangulation gives a trustworthy yardstick (LOO ±0.007)")
ax.legend(loc="upper left",frameon=False,fontsize=9); ax.grid(color=GRID,zorder=0); ax.set_axisbelow(True)
[s.set_visible(False) for s in (ax.spines["top"],ax.spines["right"])]
fig.savefig(f"{FIG}/fig8_calibration.png"); plt.close(fig)

# ---- fig9: expected-score ladder ----
items=[("Raw baseline (provided)",h.expected_true_score(h.BASELINE),MUTE),
       ("Raw LLM ratings",h.expected_true_score(h.LLM),MUTE),
       ("A · EDA prior (calibrated)",h.expected_true_score(A),LLM),
       ("B · leaderboard-triangulated",h.expected_true_score(B),POS),
       ("C · robust ensemble",h.expected_true_score(Cv),ACC)]
items=sorted(items,key=lambda t:-t[1])
labs=[x[0] for x in items]; vals=[x[1] for x in items]; cols=[x[2] for x in items]
fig,ax=plt.subplots(figsize=(8.6,4.8))
ax.barh(range(len(items)),vals,color=cols,edgecolor="white",zorder=3)
for i,v in enumerate(vals): ax.text(v+0.004,i,f"{v:.3f}",va="center",fontsize=9.5,color=INK)
ax.axvline(0.0277,color=NEG,lw=2,ls="--",zorder=5); ax.text(0.034,2.5,"best so far\n0.0277 (actual)",color=NEG,fontsize=9,fontweight="bold",ha="left",va="center")
ax.set_yticks(range(len(items))); ax.set_yticklabels(labs,fontsize=10.5)
ax.set_xlabel("Predicted leaderboard score — mean abs error (calibrated; lower = better)")
ax.set_title("Expected score ladder: where each hypothesis should land")
ax.set_xlim(0,0.27); ax.grid(axis="x",color=GRID,zorder=0); ax.set_axisbelow(True)
[s.set_visible(False) for s in (ax.spines["top"],ax.spines["right"],ax.spines["left"])]
fig.savefig(f"{FIG}/fig9_ladder.png"); plt.close(fig)
print("wrote fig8_calibration.png, fig9_ladder.png")
print("ladder:",[(l,round(v,4)) for l,v,_ in items])
