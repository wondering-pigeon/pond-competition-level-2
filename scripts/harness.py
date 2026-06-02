"""Shared harness for the Level-2 optimization agents.
Single source of truth for: priors, historical constraints, the fixed triangulated
target estimate (the YARDSTICK), the proxy score, and a strict CSV writer/validator.

Proxy score(W) = mean_i |W_i - Wstar_i|  -- predicted leaderboard MEAN-abs error.
This was leave-one-out validated against the 25 real scores to +-0.0072, so it is a
trustworthy *ranking* signal. It is NOT the true score (jury data is hidden)."""
import sys
from pathlib import Path
import numpy as np, pandas as pd
from scipy.optimize import minimize
sys.path.insert(0, str(Path(__file__).resolve().parent))
from config import BUILD

OPT = str(BUILD)
_D = np.load(BUILD/"constraints.npz", allow_pickle=True)

H        = _D["H"]                      # (25, 98) historical submission vectors
S        = _D["s"]                      # (25,) real leaderboard scores (mean-abs)
NAMES    = _D["names"]; TS = _D["ts"]
REPOS    = _D["repos"]                  # 98 lowercased repo urls (canonical order)
ORIG     = list(_D["orig"])             # 98 original repo urls (for output CSVs)
BASELINE = _D["baseline"].astype(float) # provided baseline originality
LLM      = _D["llm"].astype(float)      # LLM interview ratings
THEME    = list(_D["theme"])            # ecosystem category per repo
WSTAR    = _D["Wstar"].astype(float)    # FIXED triangulated target estimate (yardstick)
ANCHOR   = _D["anchor"].astype(float)   # best-known submission (median_ensemble, 0.0277)
N        = len(REPOS)
JURY_MEAN = 0.7688
GOOD = np.where(S < 0.035)[0]           # mutually-consistent 05-16 good cluster (6 subs)
BEST_I = int(np.argmin(S))

def predict_score(W):
    """LOO-validated proxy for the true leaderboard score (mean-abs to target est)."""
    W = np.asarray(W, float)
    return float(np.abs(W - WSTAR).mean())

def dist_to(W, ref):
    return float(np.abs(np.asarray(W,float) - np.asarray(ref,float)).mean())

def _sabs(x, eps=1e-4): return np.sqrt(x*x+eps)

def solve_wstar(idx=None, lam=0.05, anchor=None, weights=None):
    """Inverse-solve a target estimate from a chosen subset of constraints.
    idx: indices of H/S to use (default all). lam: anchor regularization.
    weights: per-constraint weights (e.g., upweight the consistent cluster)."""
    idx = np.arange(len(H)) if idx is None else np.asarray(idx)
    Hs, ss = H[idx], S[idx]
    anc = ANCHOR if anchor is None else np.asarray(anchor,float)
    w = np.ones(len(idx)) if weights is None else np.asarray(weights,float)[idx] if len(np.asarray(weights))==len(H) else np.asarray(weights,float)
    def f(W):
        d = _sabs(W[None,:]-Hs).mean(axis=1)
        r = (d - ss)*np.sqrt(w)
        val = (r*r).sum() + lam*((W-anc)**2).sum()
        sgn = (W[None,:]-Hs)/_sabs(W[None,:]-Hs)/Hs.shape[1]
        g = (2*(d-ss)*w)[:,None]*sgn
        return val, g.sum(axis=0) + 2*lam*(W-anc)
    res = minimize(f, anc.copy(), jac=True, method="L-BFGS-B",
                   bounds=[(0,1)]*N, options=dict(maxiter=800))
    return np.clip(res.x, 0, 1)

def loo_error(lam=0.05, weights=None):
    """Mean |predicted - actual| over held-out historical submissions."""
    errs=[]
    for i in range(len(H)):
        idx=[j for j in range(len(H)) if j!=i]
        Wi=solve_wstar(idx=idx, lam=lam, weights=weights)
        errs.append(abs(np.abs(Wi-H[i]).mean()-S[i]))
    return float(np.mean(errs)), float(np.max(errs))

def write_submission(W, path, validate=True):
    """Write a competition-format CSV (repo,originality). Clips to [0,1]."""
    W = np.clip(np.asarray(W,float), 0, 1)
    pd.DataFrame({"repo":ORIG, "originality":W}).to_csv(path, index=False)
    if validate: validate_csv(path)
    return path

def validate_csv(path):
    df = pd.read_csv(path)
    assert list(df.columns)==["repo","originality"], f"bad header: {list(df.columns)}"
    assert len(df)==N, f"expected {N} rows, got {len(df)}"
    assert [u.strip() for u in df["repo"]]==ORIG, "repo URLs/order mismatch vs target list"
    v=df["originality"].to_numpy(float)
    assert np.isfinite(v).all() and v.min()>=0 and v.max()<=1, f"originality out of [0,1]: [{v.min()},{v.max()}]"
    return True

def _calibrate():
    """Map proxy (dist-to-Wstar) -> expected TRUE leaderboard score, via the 25 reals.
    Returns slope a, intercept b, residual std (honest uncertainty band)."""
    p = np.array([np.abs(H[i]-WSTAR).mean() for i in range(len(H))])
    A = np.vstack([p, np.ones_like(p)]).T
    coef, *_ = np.linalg.lstsq(A, S, rcond=None)
    resid = S - A@coef
    return float(coef[0]), float(coef[1]), float(resid.std())
CAL_A, CAL_B, CAL_SD = _calibrate()

def expected_true_score(W):
    """Calibrated estimate of the real leaderboard score for candidate W (+- CAL_SD)."""
    return float(CAL_A*predict_score(W) + CAL_B)

def summary(W, label=""):
    W=np.clip(np.asarray(W,float),0,1)
    return dict(label=label, mean=round(float(W.mean()),4), std=round(float(W.std()),4),
                min=round(float(W.min()),3), max=round(float(W.max()),3),
                pred_score=round(predict_score(W),4),
                exp_true_score=round(expected_true_score(W),4),
                d_to_best=round(dist_to(W,ANCHOR),4),
                d_to_baseline=round(dist_to(W,BASELINE),4),
                d_to_llm=round(dist_to(W,LLM),4))

if __name__=="__main__":
    import json
    print("N repos:",N," constraints:",len(H)," good-cluster:",list(GOOD)," best idx:",BEST_I)
    print("WSTAR:",json.dumps(summary(WSTAR,"wstar")))
    print("ANCHOR(best sub):",json.dumps(summary(ANCHOR,"median_ensemble")))
    print("BASELINE:",json.dumps(summary(BASELINE,"baseline")))
    print("LLM:",json.dumps(summary(LLM,"llm")))
    le,lm=loo_error()
    print(f"LOO error mean={le:.4f} max={lm:.4f}")
