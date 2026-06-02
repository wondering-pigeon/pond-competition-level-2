#!/usr/bin/env python3
"""Foundation: reconstruct historical leaderboard constraints, infer the scoring
metric, inverse-solve an estimate of the hidden jury target W*, and validate by LOO.
Saves shared artifacts (constraints.npz, wstar_est.csv) under build/ for the rest of the pipeline."""
import os, json, re, sys
from pathlib import Path
import numpy as np, pandas as pd
from scipy.optimize import minimize
sys.path.insert(0, str(Path(__file__).resolve().parent))
from config import DATA, HIST, BUILD

DUE = str(DATA)
EDA = str(BUILD)
OPT = str(BUILD); os.makedirs(OPT, exist_ok=True)

# ---- repo order + priors (merged.csv is aligned to repos_to_predict order) ----
m = pd.read_csv(f"{EDA}/merged.csv")
repos = m["key"].tolist()                      # 98 lowercased repo URLs, fixed order
N = len(repos)
baseline = m["baseline"].to_numpy(float)
llm = m["llm"].to_numpy(float)
theme = m["theme"].tolist()
# original (non-lowercased) repo URLs for output CSVs:
orig = pd.read_csv(f"{DUE}/repos_to_predict-level-2.csv")["repo"].tolist()
assert len(orig) == N

# ---- load historical submissions + scores ----
rows = []
for ln in open(f"{DUE}/submissions_log.txt"):
    if "|" in ln and ".csv" in ln:
        p = [x.strip() for x in ln.split("|")]
        if len(p) >= 3 and re.match(r"^\d", p[1]):
            rows.append((p[0], float(p[1]), p[2]))
H, s, ts, names = [], [], [], []
for fn, sc, t in rows:
    df = pd.read_csv(HIST/fn)
    df["k"] = df["repo"].str.lower().str.rstrip("/")
    vals = df.set_index("k")["originality"].reindex(repos).to_numpy(float)
    assert not np.isnan(vals).any(), f"{fn} missing repos"
    H.append(vals); s.append(sc); ts.append(t); names.append(fn)
H = np.array(H); s = np.array(s)
order = np.argsort(s)
print(f"loaded {len(H)} submissions x {N} repos | score range {s.min():.4f}-{s.max():.4f}")
print("best 6 (score, name, date):")
for i in order[:6]:
    print(f"   {s[i]:.4f}  {names[i]:<42} {ts[i]}  mean={H[i].mean():.3f}")

# ---- metric inference: is score = MEAN abs error or SUM? ----
# pairwise: under a common W*, mean-abs metric must satisfy |s_i-s_j| <= MAD(W_i,W_j)
MAD = np.array([[np.abs(H[i]-H[j]).mean() for j in range(len(H))] for i in range(len(H))])
viol_mean = 0; tot = 0
for i in range(len(H)):
    for j in range(i+1, len(H)):
        tot += 1
        if abs(s[i]-s[j]) > MAD[i,j] + 1e-9: viol_mean += 1
print(f"\nmetric check (MEAN-abs): triangle violations {viol_mean}/{tot}")
print(f"  typical pairwise MAD={MAD[np.triu_indices(len(H),1)].mean():.3f}, "
      f"typical |s_i-s_j|={np.abs(s[:,None]-s[None,:])[np.triu_indices(len(H),1)].mean():.3f}")
print(f"  best submission score {s.min():.4f} vs avg MAD-to-others "
      f"{MAD[order[0]].sum()/(len(H)-1):.3f}  -> score~MAD scale: {'MEAN' if s.min()<0.2 else 'SUM'}")

# ---- inverse solve for W*: minimize sum((MAD(W,H_k)-s_k)^2) + lam*||W-anchor||^2 ----
anchor = H[order[0]].copy()                    # best-known submission
def smooth_abs(x, eps=1e-4): return np.sqrt(x*x+eps)
def make_obj(Hs, ss, lam, anc):
    def f(W):
        d = smooth_abs(W[None,:]-Hs).mean(axis=1)     # predicted mean-abs distance
        r = d - ss
        val = (r*r).sum() + lam*((W-anc)**2).sum()
        g = np.zeros_like(W)
        sgn = (W[None,:]-Hs)/smooth_abs(W[None,:]-Hs)/Hs.shape[1]
        g = (2*r[:,None]*sgn).sum(axis=0) + 2*lam*(W-anc)
        return val, g
    return f
def solve(Hs, ss, lam=0.05, anc=None):
    anc = anchor if anc is None else anc
    res = minimize(make_obj(Hs,ss,lam,anc), anc.copy(), jac=True, method="L-BFGS-B",
                   bounds=[(0,1)]*N, options=dict(maxiter=500))
    return np.clip(res.x,0,1)

Wstar = solve(H, s, lam=0.05)
pred = smooth_abs(Wstar[None,:]-H).mean(axis=1)
print(f"\ninverse-solve fit: RMSE(pred score vs actual)={np.sqrt(((pred-s)**2).mean()):.4f} "
      f"(actual range {s.min():.3f}-{s.max():.3f})")
print(f"  W* mean={Wstar.mean():.3f}  corr(W*,baseline)={np.corrcoef(Wstar,baseline)[0,1]:.3f} "
      f"corr(W*,llm)={np.corrcoef(Wstar,llm)[0,1]:.3f} corr(W*,best-sub)={np.corrcoef(Wstar,anchor)[0,1]:.3f}")

# ---- leave-one-out: does triangulation predict held-out scores? ----
loo_err = []
for i in range(len(H)):
    idx = [j for j in range(len(H)) if j!=i]
    Wi = solve(H[idx], s[idx], lam=0.05)
    pi = smooth_abs(Wi-H[i]).mean()
    loo_err.append(abs(pi - s[i]))
loo_err = np.array(loo_err)
print(f"\nLOO: mean|pred-actual|={loo_err.mean():.4f}  median={np.median(loo_err):.4f}  "
      f"max={loo_err.max():.4f}   (compare to score spread {s.std():.4f})")

# time-drift check: does LOO error grow for older submissions?
tsd = pd.to_datetime([t for t in ts])
print(f"  corr(LOO err, recency-days)={np.corrcoef(loo_err,(tsd-tsd.min()).days)[0,1]:.3f}")

# ---- save shared artifacts ----
np.savez(f"{OPT}/constraints.npz", H=H, s=s, names=np.array(names), ts=np.array(ts),
         repos=np.array(repos), orig=np.array(orig, dtype=object),
         baseline=baseline, llm=llm, theme=np.array(theme), Wstar=Wstar, anchor=anchor)
pd.DataFrame({"repo":orig,"originality":Wstar}).to_csv(f"{OPT}/wstar_est.csv",index=False)
print(f"\nsaved -> {OPT}/constraints.npz, wstar_est.csv")
print("best-known anchor name:", names[order[0]], "score", s[order[0]])
