from pathlib import Path
ROOT  = Path(__file__).resolve().parents[1]
DATA  = ROOT/"data"
HIST  = DATA/"historical_submissions"
BUILD = ROOT/"build";        BUILD.mkdir(exist_ok=True, parents=True)
FIG   = BUILD/"figs";        FIG.mkdir(exist_ok=True, parents=True)
SUBM  = BUILD/"submissions"; SUBM.mkdir(exist_ok=True, parents=True)
CANON = ROOT/"submissions"   # canonical prebuilt CSVs for self-verification
JURY_MEAN = 0.7688
