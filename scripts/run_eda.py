#!/usr/bin/env python3
"""Level 2 EDA for Duemelin's Deep Funding submission.
Loads target repos, provided baseline originality, GitHub metadata cache,
and the LLM originality ratings (quantitative use only). Computes stats,
theme grouping, and divergence analysis. Emits results.json + summary print.
"""
import json, re, sys, importlib.util
from pathlib import Path
import numpy as np
import pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parent))
from config import DATA, BUILD

BASE = DATA
OUT = BUILD
OUT.mkdir(exist_ok=True, parents=True)
REF = pd.Timestamp("2026-05-10")  # contest end

def norm_url(u): return u.strip().lower().rstrip("/")
def slug_of(u): return norm_url(u).replace("https://github.com/", "")

# ---------- load target repos + baseline ----------
repos = pd.read_csv(BASE/"repos_to_predict-level-2.csv")
repos["key"] = repos["repo"].map(norm_url)
base = pd.read_csv(BASE/"originality-predictions-level-2.csv")
base["key"] = base["repo"].map(norm_url)
df = repos[["key"]].merge(base[["key","originality"]], on="key", how="left")
df["slug"] = df["key"].map(slug_of)
df.rename(columns={"originality":"baseline"}, inplace=True)

# ---------- load github metadata ----------
gh = json.load(open(BASE/"cache/github_meta.json"))
gh_by_key = {norm_url(v.get("repo", k)): v for k, v in gh.items()}
def g(key, field, default=None):
    v = gh_by_key.get(key); return v.get(field, default) if v else default
for f in ["language","size","stargazers_count","forks_count","subscribers_count",
          "created_at","pushed_at","archived","fork","license","description","topics","readme_head"]:
    df[f] = df["key"].map(lambda k: g(k, f))
df["stars"]=pd.to_numeric(df["stargazers_count"],errors="coerce")
df["forks"]=pd.to_numeric(df["forks_count"],errors="coerce")
df["subs"]=pd.to_numeric(df["subscribers_count"],errors="coerce")
df["size_kb"]=pd.to_numeric(df["size"],errors="coerce")
df["created"]=pd.to_datetime(df["created_at"],errors="coerce",utc=True).dt.tz_localize(None)
df["pushed"]=pd.to_datetime(df["pushed_at"],errors="coerce",utc=True).dt.tz_localize(None)
df["age_years"]=(REF-df["created"]).dt.days/365.25
df["days_since_push"]=(REF-df["pushed"]).dt.days
df["is_fork"]=df["fork"].fillna(False).astype(bool)
df["archived_b"]=df["archived"].fillna(False).astype(bool)

# ---------- load LLM ratings (quantitative only) ----------
spec=importlib.util.spec_from_file_location("cor", BASE/"claude_originality_ratings.py")
cor=importlib.util.module_from_spec(spec); spec.loader.exec_module(cor)
RAT={k.lower():v for k,v in cor.RATINGS.items()}
def llm_rating(slug):
    r=RAT.get(slug.lower())
    return r[0] if r else np.nan
df["llm"]=df["slug"].map(llm_rating)
TRUE_MEAN=0.7688

res={}
# ===== A. baseline =====
b=df["baseline"].dropna()
res["n_repos"]=int(len(df))
res["baseline"]={k:round(float(v),4) for k,v in {
    "mean":b.mean(),"median":b.median(),"std":b.std(),"min":b.min(),"max":b.max(),
    "q25":b.quantile(.25),"q75":b.quantile(.75)}.items()}
res["jury_mean"]=TRUE_MEAN
res["baseline_gap_to_jury"]=round(float(TRUE_MEAN-b.mean()),4)
bands=pd.cut(b,[0,0.4,0.6,0.8,1.0],labels=["fork/wrapper (<0.4)","mixed (0.4-0.6)","mostly original (0.6-0.8)","highly original (>0.8)"])
res["baseline_bands"]={str(k):int(v) for k,v in bands.value_counts().sort_index().items()}

# ===== B. github metadata =====
res["github"]={}
res["github"]["coverage"]=int(df["stars"].notna().sum())
res["github"]["languages"]={str(k):int(v) for k,v in df["language"].value_counts().items()}
res["github"]["n_forks_flag"]=int(df["is_fork"].sum())
res["github"]["n_archived"]=int(df["archived_b"].sum())
for col in ["stars","forks","subs","size_kb","age_years","days_since_push"]:
    s=df[col].dropna()
    res["github"][col]={k:round(float(v),2) for k,v in {"min":s.min(),"median":s.median(),"mean":s.mean(),"max":s.max()}.items()}
# license
lic=df["license"].fillna("None").value_counts()
res["github"]["licenses"]={str(k):int(v) for k,v in lic.items()}
# topics freq
from collections import Counter
tc=Counter()
for t in df["topics"].dropna():
    if isinstance(t,list):
        for x in t: tc[x]+=1
res["github"]["top_topics"]={k:int(v) for k,v in tc.most_common(15)}
# top repos by stars
top=df.sort_values("stars",ascending=False).head(12)[["slug","stars","language","baseline","llm"]]
res["github"]["top_by_stars"]=[{"slug":r.slug,"stars":int(r.stars),"lang":r.language,"baseline":r.baseline,"llm":r.llm} for r in top.itertuples()]

# correlations with originality
def corr(a,bcol,method="pearson"):
    sub=df[[a,bcol]].dropna()
    if len(sub)<5: return None
    return round(float(sub[a].corr(sub[bcol],method=method)),3)
df["log_stars"]=np.log10(df["stars"].clip(lower=1))
df["log_forks"]=np.log10(df["forks"].clip(lower=1))
res["correlations_with_baseline"]={
    "log_stars":corr("log_stars","baseline"),"log_forks":corr("log_forks","baseline"),
    "age_years":corr("age_years","baseline"),"days_since_push":corr("days_since_push","baseline"),
    "size_kb":corr("size_kb","baseline"),"subs":corr("subs","baseline")}

# ===== C. LLM quantitative =====
m=df[["baseline","llm"]].dropna()
res["llm"]={"n_matched":int(df["llm"].notna().sum()),
    "raw_mean":round(float(df["llm"].mean()),4),"raw_min":round(float(df["llm"].min()),3),
    "raw_max":round(float(df["llm"].max()),3),"raw_std":round(float(df["llm"].std()),4),
    "pearson_vs_baseline":round(float(m["baseline"].corr(m["llm"])),3),
    "spearman_vs_baseline":round(float(m["baseline"].corr(m["llm"],method="spearman")),3),
    "mae_vs_baseline":round(float((m["llm"]-m["baseline"]).abs().mean()),4)}
df["divergence"]=df["llm"]-df["baseline"]
dv=df.dropna(subset=["divergence"]).sort_values("divergence")
res["llm"]["llm_much_lower"]=[{"slug":r.slug,"baseline":round(r.baseline,2),"llm":round(r.llm,2),"diff":round(r.divergence,2)} for r in dv.head(8).itertuples()]
res["llm"]["llm_much_higher"]=[{"slug":r.slug,"baseline":round(r.baseline,2),"llm":round(r.llm,2),"diff":round(r.divergence,2)} for r in dv.tail(8).iloc[::-1].itertuples()]

# ===== D. theme grouping (hand-curated for accuracy across all 98 repos) =====
FULL_MAP={
 # Execution clients (incl. EVM impls & light clients)
 "ethereum/go-ethereum":"Execution clients","paradigmxyz/reth":"Execution clients",
 "nethermindeth/nethermind":"Execution clients","erigontech/erigon":"Execution clients",
 "erigontech/silkworm":"Execution clients","hyperledger/besu":"Execution clients",
 "lambdaclass/ethrex":"Execution clients","nethermindeth/juno":"Execution clients",
 "ipsilon/evmone":"Execution clients","a16z/helios":"Execution clients",
 # Consensus clients
 "offchainlabs/prysm":"Consensus clients","sigp/lighthouse":"Consensus clients",
 "chainsafe/lodestar":"Consensus clients","status-im/nimbus-eth2":"Consensus clients",
 "consensys/teku":"Consensus clients","grandinetech/grandine":"Consensus clients",
 "lambdaclass/lambda_ethereum_consensus":"Consensus clients",
 # Cryptography libraries
 "chainsafe/bls":"Cryptography libraries","supranational/blst":"Cryptography libraries",
 "consensys/gnark-crypto":"Cryptography libraries","ethereum/js-ethereum-cryptography":"Cryptography libraries",
 "arkworks-rs/algebra":"Cryptography libraries","paulmillr/noble-curves":"Cryptography libraries",
 "herumi/mcl":"Cryptography libraries","ethereum/py_ecc":"Cryptography libraries",
 "skalenetwork/libbls":"Cryptography libraries",
 # ZK proving & zkVMs
 "lambdaclass/lambdaworks":"ZK proving & zkVMs","succinctlabs/sp1":"ZK proving & zkVMs",
 "espressosystems/jellyfish":"ZK proving & zkVMs","powdr-labs/powdr":"ZK proving & zkVMs",
 "plonky3/plonky3":"ZK proving & zkVMs","0xmiden/miden-vm":"ZK proving & zkVMs",
 "axiom-crypto/snark-verifier":"ZK proving & zkVMs","risc0/risc0-ethereum":"ZK proving & zkVMs",
 "succinctlabs/rsp":"ZK proving & zkVMs","succinctlabs/op-succinct":"ZK proving & zkVMs",
 "taikoxyz/taiko-mono":"ZK proving & zkVMs",
 # Libraries & SDKs
 "ethers-io/ethers.js":"Libraries & SDKs","wevm/viem":"Libraries & SDKs",
 "ethereum/web3.py":"Libraries & SDKs","hyperledger-web3j/web3j":"Libraries & SDKs",
 "lfdt-web3j/web3j":"Libraries & SDKs","nethereum/nethereum":"Libraries & SDKs",
 "alloy-rs/alloy":"Libraries & SDKs","evmts/tevm-monorepo":"Libraries & SDKs",
 "offchainlabs/stylus-sdk-rs":"Libraries & SDKs","shazow/whatsabi":"Libraries & SDKs",
 "libp2p/libp2p":"Libraries & SDKs",
 # Dev tooling & frameworks
 "foundry-rs/foundry":"Dev tooling & frameworks","nomicfoundation/hardhat":"Dev tooling & frameworks",
 "remix-project-org/remix-project":"Dev tooling & frameworks","apeworx/ape":"Dev tooling & frameworks",
 "scaffold-eth/scaffold-eth-2":"Dev tooling & frameworks","vyperlang/titanoboa":"Dev tooling & frameworks",
 "wighawag/hardhat-deploy":"Dev tooling & frameworks","intellij-solidity/intellij-solidity":"Dev tooling & frameworks",
 "edb-rs/edb":"Dev tooling & frameworks","swiss-knife-xyz/swiss-knife":"Dev tooling & frameworks",
 # Security, testing & formal verification
 "argotorg/hevm":"Security, testing & formal verification","argotorg/act":"Security, testing & formal verification",
 "a16z/halmos":"Security, testing & formal verification","cyfrin/aderyn":"Security, testing & formal verification",
 "protofire/solhint":"Security, testing & formal verification","certora/certoraprover":"Security, testing & formal verification",
 "holiman/goevmlab":"Security, testing & formal verification","argotorg/sourcify":"Security, testing & formal verification",
 # Explorers, indexers & data
 "blockscout/blockscout":"Explorers, indexers & data","otterscan/otterscan":"Explorers, indexers & data",
 "trueblocks/trueblocks-core":"Explorers, indexers & data","l2beat/l2beat":"Explorers, indexers & data",
 "defillama/defillama-adapters":"Explorers, indexers & data","defillama/chainlist":"Explorers, indexers & data",
 "ethereum-lists/chains":"Explorers, indexers & data",
 # Infra, nodes & DevOps
 "ethpandaops/checkpointz":"Infra, nodes & DevOps","ethpandaops/ethereum-helm-charts":"Infra, nodes & DevOps",
 "ethpandaops/ethereum-package":"Infra, nodes & DevOps","ethstaker/eth-docker":"Infra, nodes & DevOps",
 "wealdtech/ethdo":"Infra, nodes & DevOps","ethstaker/ethstaker-deposit-cli":"Infra, nodes & DevOps",
 "dappnode/dappnode":"Infra, nodes & DevOps","smartcontracts/simple-optimism-node":"Infra, nodes & DevOps",
 # MEV & block building
 "flashbots/mev-boost":"MEV & block building","flashbots/mev-boost-relay":"MEV & block building",
 "aestus-relay/mev-boost-relay":"MEV & block building","flashbots/rbuilder":"MEV & block building",
 "commit-boost/commit-boost-client":"MEV & block building",
 # Smart-contract libraries
 "openzeppelin/openzeppelin-contracts":"Smart-contract libraries","safe-global/safe-smart-account":"Smart-contract libraries",
 "vectorized/solady":"Smart-contract libraries","dl-solarity/solidity-lib":"Smart-contract libraries",
 "eth-infinitism/account-abstraction":"Smart-contract libraries",
 # Standards & specs
 "ethereum/eips":"Standards & specs","ethereum/consensus-specs":"Standards & specs",
 "ethereum/execution-apis":"Standards & specs","ethdebug/format":"Standards & specs",
 # Languages & compilers
 "argotorg/solidity":"Languages & compilers","vyperlang/vyper":"Languages & compilers",
 "argotorg/fe":"Languages & compilers",
}
df["theme"]=df["slug"].map(lambda s: FULL_MAP.get(s.lower(),"UNMAPPED"))
unmapped=df[df["theme"]=="UNMAPPED"]["slug"].tolist()
assert not unmapped, f"UNMAPPED repos: {unmapped}"
tg=df.groupby("theme").agg(n=("slug","size"),baseline_mean=("baseline","mean"),
     llm_mean=("llm","mean"),stars_med=("stars","median")).reset_index().sort_values("n",ascending=False)
res["themes"]=[{"theme":r.theme,"n":int(r.n),"baseline_mean":round(float(r.baseline_mean),3),
    "llm_mean":round(float(r.llm_mean),3) if pd.notna(r.llm_mean) else None,
    "stars_median":int(r.stars_med) if pd.notna(r.stars_med) else None} for r in tg.itertuples()]

# save merged frame + results
df.to_csv(OUT/"merged.csv",index=False)
json.dump(res,open(OUT/"results.json","w"),indent=2)

# ---------- print summary ----------
print("REPOS:",res["n_repos"]," GH coverage:",res["github"]["coverage"]," LLM matched:",res["llm"]["n_matched"])
print("\nBASELINE:",res["baseline"]," gap to jury(0.7688):",res["baseline_gap_to_jury"])
print("bands:",res["baseline_bands"])
print("\nLLM raw mean:",res["llm"]["raw_mean"],"range",res["llm"]["raw_min"],"-",res["llm"]["raw_max"],
      "| pearson vs baseline:",res["llm"]["pearson_vs_baseline"],"spearman:",res["llm"]["spearman_vs_baseline"],"MAE:",res["llm"]["mae_vs_baseline"])
print("corr w/ baseline:",res["correlations_with_baseline"])
print("\nlanguages:",dict(list(res["github"]["languages"].items())[:8]))
print("forks-flag:",res["github"]["n_forks_flag"],"archived:",res["github"]["n_archived"])
print("stars:",res["github"]["stars"],"age_years:",res["github"]["age_years"],"days_since_push:",res["github"]["days_since_push"])
print("\nTHEMES:")
for t in res["themes"]: print(f"  {t['theme']:<42} n={t['n']:<3} base={t['baseline_mean']} llm={t['llm_mean']} stars_med={t['stars_median']}")
print("\nLLM much LOWER than baseline:")
for x in res["llm"]["llm_much_lower"]: print("  ",x)
print("LLM much HIGHER than baseline:")
for x in res["llm"]["llm_much_higher"]: print("  ",x)
print("\nTOP topics:",res["github"]["top_topics"])
print("Licenses:",dict(list(res["github"]["licenses"].items())[:8]))
