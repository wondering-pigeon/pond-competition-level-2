#!/usr/bin/env bash
# Reproduce the full Level-2 pipeline: EDA -> triangulation -> 3 submissions -> charts -> HTML.
# All regenerated outputs are written under build/ (figures, intermediates, submissions, HTML).
set -e
cd "$(dirname "$0")"

# pick an available Python interpreter (python3 preferred, fall back to python)
PY="$(command -v python3 || command -v python || true)"
if [ -z "$PY" ]; then echo "ERROR: python3 (or python) not found on PATH"; exit 1; fi
echo "Using interpreter: $PY"

"$PY" scripts/run_eda.py              # EDA stats  -> build/merged.csv, build/results.json
"$PY" scripts/make_charts.py          # EDA charts -> build/figs/fig1..7
"$PY" scripts/foundation.py           # triangulation -> build/constraints.npz, wstar_est.csv
"$PY" scripts/generate_submissions.py # the 3 bets -> build/submissions/*.csv (+ verify vs submissions/)
"$PY" scripts/make_charts2.py         # calibration + ladder -> build/figs/fig8,fig9
"$PY" scripts/make_charts3.py         # predicted-vs-actual  -> build/figs/fig10
"$PY" scripts/build_html.py           # final report -> build/duemelin_level2_eda.html
echo "DONE. See build/ for regenerated outputs."
