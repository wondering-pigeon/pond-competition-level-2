#!/usr/bin/env python3
"""Deterministically reproduce the 3 Level-2 submissions (A, B, C) from inputs.
Consolidates the round-1 agent recipes into one self-contained script so the
pipeline is fully reproducible without the agents' intermediate .npy files."""
import sys, json, os
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np, pandas as pd
from config import BUILD, SUBM, CANON
import harness as h          # loads constraints.npz, priors, WSTAR, solve_wstar, etc.

OUT = str(SUBM); os.makedirs(OUT, exist_ok=True)
theme = np.array(h.THEME)

# ---- Submission A: EDA prior (calibrated baseline+LLM blend + category decompression) ----
def build_A(a=0.5, beta=0.5):
    base_c = h.BASELINE + (h.JURY_MEAN - h.BASELINE.mean())
    llm_c  = h.LLM      + (h.JURY_MEAN - h.LLM.mean())
    P = a*base_c + (1-a)*llm_c
    glob = P.mean()
    cm = {c: P[theme==c].mean() for c in set(h.THEME)}
    P_dec = P + beta*np.array([cm[t] for t in h.THEME]) - beta*glob
    P_dec = P_dec + (h.JURY_MEAN - P_dec.mean())
    return np.clip(P_dec, 0, 1)
A = build_A()

# ---- Submission B: leaderboard-triangulated (inverse-score wts, drop 05-17 batch, lam .07) ----
drift_idx = [0,1,2]                     # the 2026-05-17 batch (most recent, drift-prone)
keep = [i for i in range(len(h.S)) if i not in drift_idx]
w_inv = 1.0/(h.S**2)                    # inverse-score weighting (full length 25)
B = h.solve_wstar(idx=keep, lam=0.07, weights=w_inv)

# ---- Submission C: robust ensemble  E5 = .5*W* + .25*median(good) + .25*invscore-mean ----
E1 = np.median(h.H[h.GOOD], axis=0)
w = w_inv/np.sum(w_inv); E4 = (w[:,None]*h.H).sum(axis=0)
C = np.clip(0.5*h.WSTAR + 0.25*E1 + 0.25*E4, 0, 1)

# ---- write + report ----
for name,W in [("A_eda_prior",A),("B_leaderboard_triangulated",B),("C_robust_ensemble",C)]:
    h.write_submission(W, f"{OUT}/submission_{name}.csv")
    print(f"{name:30}", json.dumps(h.summary(W)))
np.savez(BUILD/"final_vectors.npz", A=A, B=B, C=C, WSTAR=h.WSTAR, ANCHOR=h.ANCHOR,
         BASELINE=h.BASELINE, LLM=h.LLM, repos=h.REPOS, theme=theme)

# ---- verify against the canonical submitted CSVs ----
print("\nverification vs canonical CSVs (max abs per-repo diff):")
ref_dir=str(CANON)
for name,W in [("A_eda_prior",A),("B_leaderboard_triangulated",B),("C_robust_ensemble",C)]:
    ref=pd.read_csv(f"{ref_dir}/submission_{name}.csv")["originality"].to_numpy()
    print(f"  {name:30} max|diff|={np.abs(W-ref).max():.2e}  mean|diff|={np.abs(W-ref).mean():.2e}")
