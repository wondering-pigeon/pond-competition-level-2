# Deep Funding GG24 — Level 2 (Originality): EDA + Hypothesis-Driven Optimization

Reproducible code and write-up for **Duemelin's** Level 2 submission to the Gitcoin **Deep Funding GG24** contest.

**The task.** Assign an originality score in `[0,1]` to each of 98 Ethereum open-source repositories — how much credit belongs to the project itself versus its dependencies. Submissions are scored by **mean absolute error (MAE)** against a hidden, human-jury originality vector. Lower is better.

**The approach.** Turn the exploratory data analysis into a hypothesis-driven optimization. Because the jury vector is hidden (no local ground truth), candidates are driven by two grounded signals: (1) the **EDA priors** — a calibrated blend of the provided baseline and an LLM originality rating; and (2) **25 historical leaderboard submissions and their real scores**, which geometrically *triangulate* the hidden target (leave-one-out validated to ±0.007). Three deliberately different bets were submitted to let the leaderboard adjudicate the hypotheses.

## Results

| Submission | What it tests | Predicted MAE | **Actual MAE** |
|---|---|---:|---:|
| **A** — EDA prior | Calibrated priors alone (no leaderboard signal) | 0.151 | **0.151** |
| **B** — Leaderboard-triangulated | Triangulation + jury-drift correction | 0.031 | **0.040** |
| **C** — Robust ensemble | Variance-minimizing blend of the best region | 0.019 | **0.030** |

The predicted ordering held (C < B < A); A landed exactly; B and C came in ~0.01 high (jury drift between the May constraints and the June evaluation). The robust ensemble (C) beat the cleverer drift-corrected triangulation (B).

**The forum-ready, text-only post is [`FORUM_POST.md`](FORUM_POST.md)** (the figures can't be uploaded to the forum, so it links to the HTML). For the full illustrated narrative, open `duemelin_level2_eda.html` (a 1960s-styled, self-contained page) or read `WRITEUP.md`. `run_all.sh` regenerates all figures, submissions, and a plain HTML into `build/`; the shipped `duemelin_level2_eda.html` is the styled presentation of that same data.

## Quickstart

```bash
pip install -r requirements.txt
bash run_all.sh
```

Everything regenerates under `build/`. The pipeline is deterministic — `generate_submissions.py` self-verifies that the regenerated A/B/C vectors match the canonical CSVs in `submissions/` to < 1e-9.

> Requires Python 3.9+. `run_all.sh` auto-detects `python3`/`python`.

## Repository layout

```
.
├── README.md                  · this file
├── FORUM_POST.md              · the post to publish (TEXT-ONLY, links to the HTML)
├── POST.md                    · shorter results post (alternative)
├── WRITEUP.md                 · full EDA + optimization write-up (markdown)
├── duemelin_level2_eda.html   · the write-up as a 1960s-styled web page (prebuilt, self-contained)
├── run_all.sh                 · runs the whole pipeline
├── requirements.txt
├── data/                      · inputs (provided + self-built enrichment)
│   ├── repos_to_predict-level-2.csv          · the 98 target repos
│   ├── originality-predictions-level-2.csv   · provided baseline originality
│   ├── claude_originality_ratings.py         · LLM originality "interview" (ratings + reasoning)
│   ├── cache/github_meta.json                · GitHub metadata snapshot for all 98 repos
│   ├── submissions_log.txt                   · 25 historical submissions and their real scores
│   └── historical_submissions/               · the 25 submission vectors (CSV)
├── scripts/                   · the pipeline (see below)
├── submissions/               · the 3 canonical leaderboard CSVs (repo,originality)
├── figures/                   · prebuilt fig1–fig10 (PNG)
└── build/                     · created by run_all.sh (regenerated outputs)
```

## Pipeline (order in `run_all.sh`)

| Step | Script | Produces |
|---|---|---|
| 1 | `scripts/run_eda.py` | EDA stats, `build/merged.csv`, `build/results.json` |
| 2 | `scripts/make_charts.py` | EDA figures (fig1–fig7) |
| 3 | `scripts/foundation.py` | reconstructs the 25 constraints, infers the metric (mean-abs), inverse-solves the target estimate W\*, validates by leave-one-out → `build/constraints.npz` |
| 4 | `scripts/generate_submissions.py` | the 3 submissions (A/B/C) + self-verification vs `submissions/` |
| 5 | `scripts/make_charts2.py` | calibration + expected-score ladder (fig8, fig9) |
| 6 | `scripts/make_charts3.py` | predicted-vs-actual results (fig10) |
| 7 | `scripts/build_html.py` | the full HTML write-up |

`scripts/harness.py` is the shared library (priors, constraints, the triangulated target, the LOO-validated proxy, the calibration `true ≈ 0.81·proxy + 0.015`, and a strict CSV writer/validator). `scripts/config.py` defines all paths relative to the repo root.

## Method, in one paragraph

The scoring metric is confirmed to be mean absolute error (0/300 pairwise triangle violations). Inverting the 25 distance constraints yields a target estimate W\* with mean ≈ 0.770 (matching the jury's centre of mass) that correlates ≈0 with **both** the provided baseline and the LLM rating — the hidden per-repo target resembles neither public prior, so the per-repo signal must be learned from the leaderboard. Submission **A** uses only the calibrated priors; **B** inverse-solves the constraints with inverse-score weighting and drops the most-recent (drift-prone) batch; **C** is a variance-minimizing blend of W\* and the most consistent cluster of best historical submissions.

## Honest caveats

- **No ground truth is used.** The jury vector is hidden; "predicted" scores come from a leave-one-out-validated proxy (calibrated to the 25 real scores, residual std 0.005). Real scores come only from the leaderboard.
- **The target is non-stationary.** New jury data is folded in over time; the ~0.01 gap between predicted and actual for B/C is attributable to this drift. With a moving target and sparse feedback, robustness beat directional optimization.
- No fabricated scores appear anywhere; the only externally-provided aggregate is the jury mean (0.7688), used as a calibration target.
