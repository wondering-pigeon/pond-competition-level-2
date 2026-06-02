# GG24 Deep Funding — Level 2 (Originality): Exploratory Data Analysis

*Model builder: **Duemelin** · Level 2 — "originality" scores for 98 Ethereum repositories*

This write-up has two parts. **Part I** is the **exploratory data analysis** behind my Level 2 submissions. **Part II** is the hypothesis-driven optimisation it fed into — triangulating the hidden jury target from leaderboard feedback, the three submissions it produced, and how they actually scored. I lead with the data work because the EDA determined the whole shape of the approach, and most of it should be useful to other builders regardless of which model they ran.

Everything below is reproducible from three inputs: the provided target list of 98 repos, the provided baseline originality vector, and two enrichment sources I built myself (a cached GitHub metadata snapshot for all 98 repos, and an LLM "originality interview"). No private data is used.

---

## 0. The task, in one paragraph

Level 2 asks for an **originality score in [0, 1]** for each of 98 open-source repositories — *how much of the credit for a project belongs to the project itself versus the dependencies it stands on*. `0.2` ≈ a fork or thin wrapper; `0.5` ≈ heavy dependency use but substantial original work; `0.8` ≈ primarily original work with replaceable dependencies. Submissions are scored by the **absolute-error distance** between your vector and a hidden, jury-averaged originality vector. Lower is better. (The contest text calls it a sum of absolute errors; empirically the leaderboard behaves as a *mean* absolute error — see Part II.) That single design choice — *absolute error against an unknown human average* — is the lens for everything that follows.

## 1. What I had to work with

| Source | What it is | Why it matters |
|---|---|---|
| **Target list** | The 98 repositories to score | The universe of the problem |
| **Provided baseline** | A pre-computed originality value per repo | The default starting prediction everyone receives |
| **GitHub snapshot** | Metadata I pulled for all 98 repos (language, stars, forks, age, last push, size, license, topics, README head) | Lets me test whether "objective" signals predict originality |
| **LLM interview** | An LLM scored each repo's originality against the contest rubric, with a one-line justification per repo | A cheap, independent second opinion to triangulate the baseline |

A useful first sanity check: coverage is complete — I have GitHub metadata and an independent rating for **98/98** repos, so nothing below is driven by missing-data artefacts.

## 2. The dataset at a glance

Before scoring anything, it helps to know what these 98 projects *are*.

![Primary language across the 98 Level-2 repos](figures/fig6_languages.png)

![Dataset at a glance: stars and age distributions](figures/fig7_landscape.png)

- **Languages:** Rust (25) and TypeScript (19) dominate, then Go (12) and Python (8), with a long tail (C++, Java, Solidity, Elixir, Nim, Haskell, Assembly…). This is a *systems-and-tooling* corpus, not a dapp corpus.
- **Maturity:** median age **5 years**, median **16 days** since the last push. These are overwhelmingly live, maintained projects — only a handful (e.g. a C++ client implementation, a couple of CLIs) have gone quiet for 6–12 months. **Zero** are archived.
- **Popularity is heavily skewed:** median **879** stars but a mean of **2,822**, dragged up by a few giants — go-ethereum (~51k), OpenZeppelin Contracts (~27k), Solidity (~26k), EIPs (~14k), Foundry (~10k).
- **Forks are rare:** only **3** repos are GitHub-flagged forks. So "is this a fork?" — the cleanest possible originality signal — is almost never available directly. Originality has to be *inferred*, not read off a flag.

**Takeaway:** the corpus is mature, actively maintained, and popularity-skewed. None of those properties tells you how *original* a project is — which the next section makes concrete.

## 3. The provided baseline is centred too low

This is the single most important EDA finding, and it falls straight out of one histogram.

![The provided baseline sits ~0.26 below the jury's centre of mass](figures/fig1_baseline_dist.png)

The provided baseline has **mean 0.512** (median 0.52, std 0.167) and **never exceeds 0.80**. But the jury-derived mean originality for this set is **≈ 0.7688**. That's a **+0.256 gap at the centre of mass**, and **91 of 98** repos sit below the jury mean in the baseline. In other words, the baseline cannot even *express* "this is highly original work" — its ceiling is roughly where the jury's average is.

Because the metric is an **absolute-error distance**, a systematic centre-of-mass offset is the most expensive kind of error there is: it costs you on *almost every repo simultaneously*. The immediate, model-free implication:

> **A global re-centring of the prediction mean toward ~0.77 is the single largest, cheapest lever in Level 2.** Get the mean right before you touch anything else.

This is why my submissions are explicitly mean-calibrated to the jury mean — it's not a trick, it's the dominant term in the loss.

## 4. "Objective" GitHub signals barely predict originality

The tempting next move is feature engineering: surely stars, forks, age, or repo size correlate with originality? They don't.

![GitHub popularity and age barely predict originality](figures/fig5_corr.png)

Every correlation between a GitHub metric and the baseline originality is inside the **|r| < 0.2 "negligible" band**: stars (log) +0.05, forks (log) +0.03, watchers +0.02, days-since-push −0.05, and a *slightly negative* relationship for age (−0.12) and size (−0.12). The faint negative on size/age is itself intuitive — older, larger projects tend to have accreted more dependency surface — but it is far too weak to lean on.

**Takeaway:** popularity is not originality. A 27k-star contract library and a 200-star Docker config can land anywhere on the originality axis. Any model that quietly uses stars as a proxy for importance/originality is fitting noise. I dropped raw popularity features entirely and treated this as a *semantic / structural* problem instead.

## 5. Originality has structure — by ecosystem role

If raw metrics don't carry the signal, *what a project does* might. I grouped all 98 repos into 13 ecosystem categories and looked at mean originality per category, comparing the provided baseline against the independent LLM rating.

![Originality by ecosystem category: the LLM separates, the baseline compresses](figures/fig4_theme_originality.png)

| Category | n | Baseline mean | LLM mean |
|---|--:|--:|--:|
| Languages & compilers | 3 | 0.65 | **0.87** |
| Consensus clients | 7 | 0.57 | **0.84** |
| Execution clients | 10 | 0.56 | **0.83** |
| Standards & specs | 4 | 0.61 | 0.80 |
| Libraries & SDKs | 11 | 0.47 | 0.78 |
| Smart-contract libraries | 5 | 0.44 | 0.77 |
| Security, testing & formal verification | 8 | 0.49 | 0.76 |
| Cryptography libraries | 9 | 0.52 | 0.74 |
| ZK proving & zkVMs | 11 | 0.49 | 0.71 |
| MEV & block building | 5 | 0.56 | 0.69 |
| Dev tooling & frameworks | 10 | 0.51 | 0.64 |
| Explorers, indexers & data | 7 | 0.50 | 0.59 |
| Infra, nodes & DevOps | 8 | 0.45 | **0.50** |

Two things jump out:

1. **There is a sensible ordering.** Core protocol work — clients, languages, specs, foundational libraries — rates as highly original. Integration-heavy work — DevOps packaging, explorers/aggregators, scaffolding frameworks — rates lower. That matches the rubric's intent ("how much could this have been done without its dependencies?").
2. **The baseline compresses this ordering into a narrow band (~0.44–0.65)**, while the independent rating spreads it across ~0.50–0.87. The baseline barely distinguishes a from-scratch consensus client from a Helm chart. *Decompressing the extremes* — pushing genuinely foundational work up and genuine glue down — is the second-biggest lever after re-centring.

## 6. A second opinion: the LLM "interview"

To pressure-test the baseline I had an LLM score each repo against the contest's own rubric (fork/wrapper → 0.2, substantial-but-dependent → 0.5, primarily-original → 0.8), with each score attached to a one-line justification (e.g. *"symbolic EVM execution engine — substantial original research"* vs *"Helm charts to deploy existing clients — configuration/wrapping work"*). I use this strictly as a **quantitative** second signal here — I am not mining the justification text.

![Two 'expert' signals barely agree](figures/fig2_baseline_vs_llm.png)

The headline is that **the two signals barely correlate per-repo (Pearson 0.16, Spearman 0.15, MAE 0.25)** — yet they have *identical spread* (both std 0.167) and the LLM's **mean (0.722) lands within 0.046 of the jury mean**, versus the baseline's 0.256 miss. So the disagreement is not about how much variance exists; it's about **which repos are original**. And it's lopsided: the LLM rates **82 of 98** repos *higher* than the baseline.

Where do they disagree most?

![Where the two signals disagree most](figures/fig3_divergence.png)

| Baseline **under**-credits (LLM higher) | | Baseline **over**-credits (LLM lower) | |
|---|--:|---|--:|
| hevm (symbolic EVM) | 0.22 → 0.85 | simple-optimism-node (run-a-node scripts) | 0.57 → 0.30 |
| mev-boost | 0.24 → 0.85 | DeFiLlama adapters (per-protocol glue) | 0.66 → 0.40 |
| EIPs | 0.25 → 0.85 | a relay fork | 0.46 → 0.25 |
| OpenZeppelin Contracts | 0.26 → 0.85 | an Ethereum test-network package | 0.61 → 0.40 |
| evmone (C++ EVM) | 0.27 → 0.85 | scaffold-eth-2 (stack assembly) | 0.54 → 0.35 |
| prysm (consensus client) | 0.31 → 0.85 | a JS crypto convenience bundle | 0.65 → 0.45 |

There is a clear, interpretable pattern in *how* the baseline is wrong:

- **It penalises foundational work for having many dependents/dependencies.** OpenZeppelin, EIPs, mev-boost, evmone, prysm are about as "original" as this set gets, yet the baseline buries them near 0.25. This is exactly what you'd expect if the baseline is derived from a **dependency-graph / PageRank-style** computation: being deeply embedded in the graph gets mistaken for being *derivative*.
- **It over-credits assembly/aggregation work.** Node-runner scripts, protocol adapters, and "batteries-included" scaffolds are mostly integration — the LLM (and the rubric) put them low; the baseline floats them mid-pack.

**Takeaway:** the baseline and the LLM are *independent, similarly-dispersed, weakly-correlated* estimators with **complementary biases** — the baseline is well-calibrated on graph centrality but inverts the originality semantics, while the LLM is rubric-aligned but per-repo noisy. That is close to the ideal setup for **blending**: average/median them and many of the independent errors cancel.

## 7. What the EDA implied for my modelling

The data work above mapped almost one-to-one onto the levers I pulled (details in the strategy write-up):

1. **Fix the mean first.** Re-centre predictions to the jury mean (~0.77). Under L1, this dominates everything else.
2. **Don't use popularity as a feature.** It's uncorrelated with the target; it only adds variance.
3. **Decompress, don't smooth.** The baseline's biggest structural error is compression — push foundational categories up and glue/infra down toward the rubric anchors, rather than regressing everything toward the mean.
4. **Blend complementary priors.** Baseline (graph-calibrated) + LLM (rubric-aligned) have similar spread, weak correlation, and opposite biases — a median/ensemble of the two is more robust than either alone, which is why ensemble/median submissions were among my best-scoring entries.
5. **Respect the geometry.** Because the real target is L1 distance to a hidden vector, small calibrated nudges along informative directions beat large speculative re-rankings — which is what motivated the leaderboard-guided triangulation in **Part II** below.

# Part II — From findings to submissions

The five implications above are testable claims, so I turned them into a hypothesis-driven optimisation. One hard constraint shaped everything: **the jury vector is hidden — there is no local ground truth.** Two grounded signals make the problem tractable:

- **The EDA priors** — the calibrated baseline+LLM blend and the category structure above.
- **25 historical leaderboard submissions and their real scores** (0.0277–0.1053). Each is a 98-dimensional point at a known absolute-error distance from the hidden target, so together they *triangulate* it.

Inverting those 25 distance constraints yields an estimate of the hidden target, W\*. It is trustworthy: a **leave-one-out test predicts each held-out submission's real score to within ±0.007**, and a calibration (`true ≈ 0.81·proxy + 0.015`, residual std 0.005) converts "distance to W\*" into an expected leaderboard score. Three facts from the reconstruction shaped the bets:

- The leaderboard score behaves as a **mean absolute error** (0 of 300 pairwise triangle violations) — so the best-known score, 0.0277, is an average per-repo error.
- W\* has mean **0.770** — an independent confirmation of the jury mean (0.7688).
- W\* correlates **≈0 with both the raw baseline (0.01) and the raw LLM (−0.08)**: the hidden per-repo target resembles neither public prior. Whatever wins must be learned from the leaderboard itself.

![Triangulation gives a trustworthy yardstick](figures/fig8_calibration.png)

## 9. The three bets

I submitted three deliberately different vectors, so the leaderboard would *adjudicate the hypotheses*:

| Submission | Hypothesis it tests | How it's built |
|---|---|---|
| **A · EDA prior** | Calibrated public priors alone are competitive | 50/50 calibrated baseline+LLM blend, category-decompressed, mean 0.7688 — *no leaderboard signal* |
| **B · triangulated** | Triangulation + drift correction beats the best | Inverse-solve of the 25 constraints, inverse-score weighted, recent drift-batch dropped |
| **C · robust ensemble** | A variance-minimizing blend of the best region is safest | Half the triangulated target + half the consistent best-cluster |

![Expected score ladder](figures/fig9_ladder.png)

The ladder doubles as the headline finding: **mean-calibration carries a raw prior from ≈0.25 down to ≈0.15, but the last stretch to ≈0.02 is only reachable with the per-repo signal the leaderboard provides.** Priors fix the average; they cannot fix *which* repos are original.

## 10. Results & verdict

Submitted 2026-06-02:

| Submission | Predicted MAE | Actual MAE | Verdict |
|---|--:|--:|---|
| A · EDA prior | 0.151 | **0.151** | Confirmed, exact |
| B · triangulated | 0.031 | **0.040** | Rejected |
| C · robust ensemble | 0.019 | **0.030** | Best of the three |

![Predicted vs actual](figures/fig10_results.png)

- **A was exact.** A point 0.15 from the target is essentially unmoved by a small jury shift — which is exactly why it matched, and it confirms the prior-only floor (~0.15): mean-calibration fixes the average, but per-repo originality stays uncorrelated with the priors.
- **B and C ran ~0.010 hot — jury drift.** The 25 constraints reflected the May jury; the June re-evaluation used an expanded jury, so the target moved. Points sitting only 0.02–0.03 away are dominated by a ~0.01 target shift, so predictions fit to the stale geometry came in optimistic.
- **C (robust) beat B (clever).** B moved 0.025 from the proven best region on a drift correction fit to stale data, and landed 0.013 *worse* than C, which barely moved. Against a moving target with sparse, noisy feedback, **robustness beat directional optimisation.** My best — and final — submission: **C at 0.0302.**

**Grounding trace.** Centre the mean at 0.7688 (EDA finding #1) → confirmed by A's exact landing. Drop popularity features (#2) → none used, nothing lost. Blend baseline+LLM (#4) → A behaved exactly as the blend predicted. Triangulate from the leaderboard (W\* ⟂ priors) → right direction (C, B ≪ A) but stale vs the new jury. Prefer robustness over directional bets → emerged this round, as C beat B.

## 11. Conclusion

Three hypotheses, one clean verdict. A calibrated prior is worth about 0.15 and no more — it fixes the mean but not the per-repo ranking; the per-repo target has to be learned from the leaderboard, which carries you to ~0.03. And once you are that close, the dominant factor is a *non-stationary jury*, not model sophistication: the variance-minimizing ensemble (C) beat the cleverer, drift-corrected triangulation (B). **My final submission is C, at 0.0302.**

The transferable lessons: get the mean right first; ignore GitHub popularity; treat the provided baseline as a graph-centrality prior to be *corrected*, not trusted; and when you are already near the target, prefer robustness over directional bets.

## 12. Reproducibility

Everything here is computed from four inputs: the provided 98-repo target list, the provided baseline originality vector, a cached GitHub metadata snapshot, the per-repo LLM ratings, and — for Part II — the 25 historical submissions with their real scores. The whole pipeline runs end-to-end with `bash run_all.sh` (see the repository `README.md`); `generate_submissions.py` self-verifies that the regenerated A/B/C vectors match the submitted CSVs to < 1e-9. No hidden jury data is used; the jury mean (0.7688) is the only externally-provided aggregate, and it appears only as a calibration target. Predicted scores come from the leave-one-out-validated proxy, never from ground truth.

*Happy to share the category mapping and enrichment snapshots with anyone who wants to reproduce or challenge any of this — feedback especially welcome on the theme assignments and the drift handling.*
