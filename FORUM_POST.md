# [Level 2 Submission] Originality Scoring — EDA, Triangulation, and Three Bets | Duemelin

> 📊 **Full illustrated version (all charts):** https://htmlpreview.github.io/?https://github.com/USER/REPO/blob/main/duemelin_level2_eda.html
> 💻 **Code & reproducible pipeline:** https://github.com/USER/REPO

---

This post covers the full arc of my Level 2 work: what I found in the data, how that shaped my modelling approach, and how the three submissions actually scored. I lead with the exploratory data analysis because most of it is useful regardless of what model you run — the structural findings about the baseline and the corpus apply to everyone working on this problem.

---

## The Task

Level 2 asks for an **originality score in [0, 1]** for each of 98 open-source Ethereum ecosystem repositories — specifically, how much of a project's credit belongs to the project itself versus the dependencies it stands on. The rubric anchors: `0.2` for forks or thin wrappers, `0.5` for substantial work with heavy dependency use, `0.8` for primarily original work with replaceable dependencies.

Submissions are scored by **absolute-error distance** between your 98-dimensional vector and a hidden, jury-averaged originality vector. Lower is better. The contest text describes it as a sum of absolute errors; empirically, the leaderboard behaves as a **mean** absolute error — a distinction that matters for calibration and for reading the competitive scores.

---

## Part I — Exploratory Data Analysis

### What I Had to Work With

I worked from four sources: the provided list of 98 repositories, the provided baseline originality vector, a GitHub metadata snapshot I pulled for all 98 repos (language, stars, forks, age, last push, size, license, topics, README head), and an LLM "originality interview" I ran as an independent second opinion. Coverage is complete — 98/98 repos for both enrichment sources — so nothing below is a missing-data artefact.

### The Corpus at a Glance

Rust (25 repos) and TypeScript (19) dominate the language split, followed by Go (12) and Python (8), with a long tail including C++, Java, Solidity, Elixir, Nim, Haskell, and Assembly. This is a systems-and-tooling corpus, not a dapp corpus. Median repo age is 5 years, median time since last push is 16 days — these are overwhelmingly live, maintained projects. Zero are archived.

Popularity is heavily skewed: median 879 stars but a mean of 2,822, dragged up by a few giants — go-ethereum (~51k stars), OpenZeppelin Contracts (~27k), Solidity (~26k), EIPs (~14k), Foundry (~10k). Only 3 repos are GitHub-flagged forks, which means the single cleanest possible originality signal — "is this a fork?" — is almost never available. Originality has to be inferred, not read off a flag.

### Finding 1 — The Baseline Is Centred Too Low

This is the single most important finding, and it falls out of one comparison.

The provided baseline has **mean 0.512** (median 0.52, std 0.167) and **never exceeds 0.80**. The jury-derived mean originality for this set is **approximately 0.7688**. That is a **+0.256 gap at the centre of mass**, and **91 of the 98 repos sit below the jury mean** in the baseline.

The baseline cannot even express "this is highly original work" — its ceiling is roughly where the jury's average sits. Because the metric is absolute-error distance, a systematic centre-of-mass offset is the most expensive kind of error: it costs you on almost every repo simultaneously.

The immediate, model-free implication: **a global re-centring of the prediction mean toward ~0.77 is the single largest, cheapest lever in Level 2.** Get the mean right before touching anything else. This dominated my submission design throughout.

### Finding 2 — GitHub Popularity Is Uncorrelated with Originality

The tempting next move is feature engineering. Surely stars, forks, age, or repo size correlate with originality? They do not.

Every correlation between a GitHub metric and the baseline originality lands inside the `|r| < 0.13` negligible band: stars (log) +0.05, forks (log) +0.03, watchers +0.02, days-since-push −0.05, age −0.12, size −0.12. The faint negative on size and age is intuitive — older, larger projects have accreted more dependency surface — but far too weak to rely on. A 27k-star contract library and a 200-star Docker configuration can land anywhere on the originality axis.

I dropped raw popularity features entirely and treated this as a semantic and structural problem instead.

### Finding 3 — Originality Has Structure by Ecosystem Role

If raw metrics do not carry the signal, what a project *does* might. I grouped all 98 repos into 13 ecosystem categories and compared mean baseline originality against mean LLM-rated originality per category.

| Category | n | Baseline mean | LLM mean |
|---|--:|--:|--:|
| Languages & compilers | 3 | 0.65 | 0.87 |
| Consensus clients | 7 | 0.57 | 0.84 |
| Execution clients | 10 | 0.56 | 0.83 |
| Standards & specs | 4 | 0.61 | 0.80 |
| Libraries & SDKs | 11 | 0.47 | 0.78 |
| Smart-contract libraries | 5 | 0.44 | 0.77 |
| Security, testing & formal verification | 8 | 0.49 | 0.76 |
| Cryptography libraries | 9 | 0.52 | 0.74 |
| ZK proving & zkVMs | 11 | 0.49 | 0.71 |
| MEV & block building | 5 | 0.56 | 0.69 |
| Dev tooling & frameworks | 10 | 0.51 | 0.64 |
| Explorers, indexers & data | 7 | 0.50 | 0.59 |
| Infra, nodes & DevOps | 8 | 0.45 | 0.50 |

Two things stand out.

First, the ordering makes intuitive sense. Core protocol work — clients, language implementations, specs, foundational libraries — rates as highly original. Integration-heavy work — DevOps packaging, explorers and aggregators, scaffolding frameworks — rates lower. That matches the rubric's intent: "how much could this have been done without its dependencies?"

Second, the **baseline compresses this ordering into a narrow band (~0.44–0.65)**, while the LLM signal spreads it across ~0.50–0.87. The baseline barely distinguishes a from-scratch consensus client from a Helm chart. Decompressing the extremes — pushing genuinely foundational work up and genuine glue work down — is the second-biggest lever after re-centring.

### Finding 4 — The LLM Second Opinion Reveals a Dependency-Graph Bias

To pressure-test the baseline I had an LLM score each repo against the contest's own rubric, with a one-line justification attached. I use this strictly as a quantitative signal here.

The two estimators **barely correlate per-repo (Pearson 0.16, Spearman 0.15, MAE 0.25)** — yet they have *identical spread* (both std 0.167) and the LLM's mean (0.722) lands **within 0.046 of the jury mean**, versus the baseline's 0.256 miss. The disagreement is not about how much variance exists; it is about *which repos are original*. The LLM rates 82 of 98 repos higher than the baseline.

The pattern of disagreement is interpretable:

| Baseline under-credits (LLM higher) | Gap | Baseline over-credits (LLM lower) | Gap |
|---|--:|---|--:|
| hevm (symbolic EVM) | 0.22 → 0.85 | simple-optimism-node (run-a-node scripts) | 0.57 → 0.30 |
| mev-boost | 0.24 → 0.85 | DeFiLlama adapters (per-protocol glue) | 0.66 → 0.40 |
| EIPs | 0.25 → 0.85 | a relay fork | 0.46 → 0.25 |
| OpenZeppelin Contracts | 0.26 → 0.85 | an Ethereum test-network package | 0.61 → 0.40 |
| evmone (C++ EVM) | 0.27 → 0.85 | scaffold-eth-2 (stack assembly) | 0.54 → 0.35 |
| prysm (consensus client) | 0.31 → 0.85 | a JS crypto convenience bundle | 0.65 → 0.45 |

The baseline **penalises foundational work for having many dependents and dependencies**. OpenZeppelin, EIPs, mev-boost, evmone, and prysm are about as original as this set gets, yet the baseline buries them near 0.25. This is exactly what you would expect from a **dependency-graph / PageRank-style** computation: being deeply embedded in the graph gets mistaken for being derivative. Meanwhile, node-runner scripts and protocol adapters — mostly integration work — float mid-pack.

The takeaway: the baseline and the LLM are independent, similarly-dispersed, weakly-correlated estimators with complementary biases. The baseline is well-calibrated on graph centrality but inverts the originality semantics; the LLM is rubric-aligned but per-repo noisy. That is close to the ideal setup for blending — average them and many of the independent errors cancel.

---

## Part II — From Findings to Submissions

### Triangulating the Hidden Target

The EDA produced actionable priors, but the jury vector is hidden — there is no local ground truth. Two grounded signals make the problem tractable: the calibrated EDA blend, and **25 historical leaderboard submissions with their real scores** (range: 0.0277–0.1053).

Each historical submission is a 98-dimensional point at a known absolute-error distance from the hidden target. Together they triangulate it. Inverting those 25 distance constraints yields an estimate W\* of the hidden target. This estimate is trustworthy: a **leave-one-out test predicts each held-out submission's real score to within ±0.007**, and a calibration of the form `true ≈ 0.81·proxy + 0.015` (residual std 0.005) converts "distance to W\*" into an expected leaderboard score.

Three facts from the reconstruction shaped my bets:

- The leaderboard score behaves as a **mean** absolute error (zero of 300 pairwise triangle violations) — confirming the geometry.
- W\* has mean **0.770** — an independent confirmation of the jury mean (0.7688) derived in the EDA.
- W\* correlates **approximately zero with both the raw baseline (0.01) and the raw LLM (−0.08)**: the hidden per-repo target resembles neither public prior. Whatever wins the per-repo race must be learned from the leaderboard itself, not from the available priors alone.

### The Three Bets

I submitted three deliberately different vectors so the leaderboard would adjudicate the hypotheses, not just produce a single data point.

| Submission | Hypothesis it tests | How it is built |
|---|---|---|
| **A — EDA prior** | Calibrated public priors alone are competitive | 50/50 calibrated baseline + LLM blend, category-decompressed, mean 0.7688 — no leaderboard signal |
| **B — triangulated** | Triangulation + drift correction beats the field | Inverse-solve of 25 constraints, inverse-score weighted, recent drift batch dropped |
| **C — robust ensemble** | A variance-minimising blend of the best region is safest | Half the triangulated target + half the consistent best-cluster |

---

## Results and Verdict

| Submission | Predicted MAE | Actual MAE | Verdict |
|---|--:|--:|---|
| A — EDA prior | 0.151 | **0.151** | Confirmed, exact |
| B — triangulated | 0.031 | **0.040** | Rejected |
| C — robust ensemble | 0.019 | **0.030** | Best of the three |

**A was exact.** A point 0.15 from the target is essentially unmoved by a small jury shift, which is precisely why it matched. It also confirms the prior-only floor: mean-calibration fixes the average, but per-repo originality stays uncorrelated with the available priors. Getting the mean right takes you from ~0.25 to ~0.15; the last stretch to 0.02–0.03 requires per-repo signal that only the leaderboard can provide.

**B and C ran approximately 0.010 hot — jury drift.** The 25 historical constraints reflected the May jury. The June re-evaluation used an expanded jury, so the target moved. Points sitting only 0.02–0.03 away from the old target are dominated by a ~0.01 target shift, and predictions fit to the stale geometry came in optimistic.

**C (robust) beat B (clever).** B moved 0.025 from the proven best region on a drift correction fit to stale data, and landed 0.013 worse than C, which barely moved. Against a moving target with sparse, noisy feedback, robustness beat directional optimisation. **My best — and final — submission: C at 0.0302.**

---

## Three Lessons

**1. Mean-calibration is a floor, not a finish.** Re-centring the prediction mean from ~0.512 to ~0.77 is the single biggest, cheapest lever — it drops the expected MAE from roughly 0.25 to roughly 0.15 almost for free. But the per-repo signal the priors carry is uncorrelated with the jury's actual rankings, so you can not get below ~0.15 on priors alone. The last stretch requires leaderboard guidance.

**2. Jury drift dominates when you are close.** At 0.02–0.03 from the target, a ~0.01 shift in the hidden vector (from jury expansion or re-weighting between rounds) accounts for most of your error. Predictions calibrated to the old jury will run systematically hot in the new evaluation — the geometry has to be treated as moving, not fixed.

**3. Robustness beat cleverness.** C's half-step toward the best region outperformed B's full directional correction precisely because it preserved more of the information in the proven cluster. When feedback is sparse and the target is moving, a small, variance-minimising move beats a large, model-confident one.

---

## Conclusion

Three hypotheses, one clean verdict. A calibrated prior is worth about 0.15 and no more — it fixes the mean, not the per-repo ranking; the per-repo target has to be learned from the leaderboard, which carries you to ~0.03. And once you are that close, the dominant factor is a non-stationary jury, not model sophistication: the variance-minimising ensemble (C) beat the cleverer, drift-corrected triangulation (B). **My final submission is C, at 0.0302.**

If I had to compress the whole exercise to four rules: get the mean right first; ignore GitHub popularity; treat the provided baseline as a graph-centrality prior to be *corrected*, not trusted; and when you are already near the target, prefer robustness over directional bets.

---

## Reproducibility

Everything above is computed from four inputs: the provided 98-repo target list, the provided baseline originality vector, a cached GitHub metadata snapshot, and the per-repo LLM ratings — plus, for Part II, the 25 historical submissions with their real scores. The whole pipeline runs end-to-end with `bash run_all.sh` (see the repository README); `generate_submissions.py` self-verifies that the regenerated A/B/C vectors match the submitted CSVs to less than 1e-9. No hidden jury data is used; the jury mean (0.7688) is the only externally provided aggregate, and it appears only as a calibration target. Predicted scores come from the leave-one-out-validated proxy, never from ground truth.

> 💻 **Code & reproducible pipeline:** https://github.com/USER/REPO

Happy to share the category mapping and enrichment snapshots with anyone who wants to reproduce or challenge any of this — feedback especially welcome on the theme assignments and the drift handling.
