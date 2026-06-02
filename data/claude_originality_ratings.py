"""
Claude Opus 4.7 Max originality ratings for the 98 Deep Funding Level 2 repos.

Rubric (from contest):
  0.2 = fork or wrapper (most work inherited from dependencies)
  0.5 = heavy deps but has done substantial original work
  0.8 = primarily original work; deps are generic/replaceable

Ratings are calibrated against:
- Whether the project IS a fork (GitHub flag)
- Whether the README explicitly says "based on", "fork of", "wrapper around X"
- The ratio of original logic to glue/aggregation code
- Whether dependencies could be swapped trivially (high originality) or are core to the project (low)

TRUE_MEAN target = 0.7688 (jury-derived). My raw average might differ; the
output will be mean-shifted to 0.7688 before submission.
"""

# (index, slug_or_url_fragment, rating, brief_reasoning)
RATINGS = {
    # ===== [0-9] =====
    "ethpandaops/checkpointz": (0.65, "Original Ethereum beacon checkpoint sync service. Builds on beacon clients."),
    "argotorg/act": (0.70, "Original formal spec language. README: 'builds on the previous Act project'. Uses hevm."),
    "ethdebug/format": (0.75, "Standards working group / spec design. Original new debug format."),
    "powdr-labs/powdr": (0.70, "Original zkVM tools. Mentions 'powdr-OpenVM extensions' — partial integration."),
    "evmts/tevm-monorepo": (0.80, "Original JavaScript-native EVM. Heavy bespoke implementation."),
    "TrueBlocks/trueblocks-core": (0.80, "Original Ethereum indexing system + unchained index design."),
    "shazow/whatsabi": (0.85, "Original ABI extraction algorithm. Minimal deps; novel approach to bytecode analysis."),
    "chainsafe/lodestar": (0.85, "Original TS implementation of consensus spec. Substantial new work."),
    "erigontech/silkworm": (0.65, "C++ implementation 'based on Erigon architecture'. Inherits design from Erigon."),
    "ethpandaops/ethereum-helm-charts": (0.40, "Helm charts to deploy existing Ethereum clients. Configuration/wrapping work."),

    # ===== [10-19] =====
    "DefiLlama/DefiLlama-Adapters": (0.40, "Adapter library for protocol TVL computation. Heavy aggregation + per-protocol glue."),
    "blockscout/blockscout": (0.80, "Original block explorer. 'Open-source alternative to Etherscan'. Substantial bespoke work."),
    "argotorg/hevm": (0.85, "Original symbolic EVM execution engine. Substantial research/implementation."),
    "wevm/viem": (0.85, "Original TS Ethereum library. Designed from scratch."),
    "vyperlang/vyper": (0.90, "Original smart contract language. Major independent project."),
    "vyperlang/titanoboa": (0.40, "Vyper interpreter. README: 'uses vyper as a library + py-evm + adds instrumentation'. Wraps existing tools."),
    "status-im/nimbus-eth2": (0.85, "Original Nim consensus client. Substantial bespoke implementation."),
    "scaffold-eth/scaffold-eth-2": (0.35, "Combines NextJS + Foundry/Hardhat + Wagmi + Viem + RainbowKit. Heavy aggregation."),
    "OffchainLabs/prysm": (0.85, "Original Go consensus client by Offchain Labs."),
    "safe-global/safe-smart-account": (0.80, "Original Safe multisig contracts. Substantial bespoke security work."),

    # ===== [20-29] =====
    "paradigmxyz/reth": (0.85, "Modular Rust Ethereum client built from scratch."),
    "openzeppelin/openzeppelin-contracts": (0.85, "Original secure smart contract library; reference implementations of ERCs."),
    "nomicfoundation/hardhat": (0.85, "Original Ethereum development environment."),
    "nethermindeth/nethermind": (0.85, "Original C# execution client."),
    "nethereum/nethereum": (0.75, "Original .NET Ethereum integration library."),
    "hyperledger-web3j/web3j": (0.75, "Original Java Ethereum library."),
    "grandinetech/grandine": (0.80, "Original optimized Rust consensus client."),
    "foundry-rs/foundry": (0.85, "Original Rust toolkit for Ethereum dev. Substantial new work over previous frameworks."),
    "ethers-io/ethers.js": (0.85, "Original JS Ethereum library. Foundational."),
    "argotorg/sourcify": (0.75, "Original source code verification service."),

    # ===== [30-39] =====
    "argotorg/solidity": (0.95, "The Solidity language itself. Core protocol-defining work."),
    "remix-project-org/remix-project": (0.85, "Original browser-based Solidity IDE."),
    "ethereum/go-ethereum": (0.95, "Flagship Go Ethereum client. Original reference implementation."),
    "argotorg/fe": (0.75, "Original Rust-based smart contract language. New compiler design."),
    "ethereum/execution-apis": (0.70, "JSON-RPC standards collection. Specification work."),
    "ethereum/eips": (0.85, "Ethereum Improvement Proposals — the canonical specs themselves."),
    "ethereum-lists/chains": (0.45, "Metadata aggregation for EVM chains. Curation/list work."),
    "ethereum/consensus-specs": (0.90, "The PoS consensus spec itself. Original protocol design."),
    "erigontech/erigon": (0.85, "Original modular Go Ethereum implementation."),
    "consensys/teku": (0.85, "Original Java consensus client."),

    # ===== [40-49] =====
    "apeworx/ape": (0.70, "Python framework for Ethereum. Successor to brownie family (topics list 'brownie')."),
    "alloy-rs/alloy": (0.65, "Per README: 'rewrite of ethers-rs from the ground up'. Inherits API design from ethers-rs."),
    "a16z/helios": (0.80, "Original multi-chain light client."),
    "swiss-knife-xyz/swiss-knife": (0.35, "'All your EVM tools in one place' — heavy aggregation/composition of existing tools."),
    "axiom-crypto/snark-verifier": (0.40, "Marked as FORK on GitHub. Generic SNARK verifier built on top of previous work."),
    "risc0/risc0-ethereum": (0.55, "Integration of RISC Zero with Ethereum. Uses RISC Zero core; integration glue."),
    "dl-solarity/solidity-lib": (0.65, "Solarity Solidity library. Like OpenZeppelin alternative."),
    "ethstaker/ethstaker-deposit-cli": (0.30, "Marked as FORK on GitHub. Likely fork of eth2-deposit-cli with branding/safety changes."),
    "OffchainLabs/stylus-sdk-rs": (0.70, "Original Rust SDK for Stylus (Arbitrum's WASM contracts)."),
    "aestus-relay/mev-boost-relay": (0.25, "Marked as FORK on GitHub. Fork of flashbots/mev-boost-relay."),

    # ===== [50-59] =====
    "succinctlabs/rsp": (0.55, "Reth Succinct Processor. 'Uses components from Reth + SP1'. Integration work."),
    "edb-rs/edb": (0.75, "Original time-travel Solidity debugger."),
    "0xMiden/miden-vm": (0.85, "Polygon Miden zkVM. Original advanced research project."),
    "holiman/goevmlab": (0.60, "Per README: 'inspired by EVMlab (Python). This is a golang rewrite from scratch'."),
    "Cyfrin/aderyn": (0.75, "Original Solidity static analyzer."),
    "Commit-Boost/commit-boost-client": (0.75, "Original Ethereum commitment middleware. New protocol."),
    "NethermindEth/juno": (0.80, "Original Starknet client by Nethermind."),
    "lambdaclass/ethrex": (0.80, "Original Rust Ethereum client. Substantial bespoke work."),
    "succinctlabs/sp1": (0.85, "Original general-purpose zkVM. Major research project."),
    "succinctlabs/op-succinct": (0.55, "'Powered by SP1' + OP Stack integration. Integration project."),

    # ===== [60-69] =====
    "a16z/halmos": (0.75, "Original symbolic testing tool for EVM."),
    "EspressoSystems/jellyfish": (0.80, "Cryptographic primitives lib by Espresso. Original research-grade work."),
    "skalenetwork/libBLS": (0.65, "BLS lib by SKALE. Reasonable original work but standard primitives."),
    "lambdaclass/lambdaworks": (0.85, "Original SNARK/STARK prover library."),
    "wealdtech/ethdo": (0.75, "Original Ethereum 2.0 staking CLI tool."),
    "dappnode/DAppNode": (0.80, "Original node operator OS / infrastructure."),
    "intellij-solidity/intellij-solidity": (0.70, "Original Solidity plugin for IntelliJ — substantial UI/language integration work."),
    "ChainSafe/bls": (0.70, "BLS lib by ChainSafe. Standard crypto primitive but original impl."),
    "Plonky3/Plonky3": (0.85, "Original PLONK-family prover library. Research-grade work."),
    "Certora/CertoraProver": (0.90, "Original formal verification engine."),

    # ===== [70-79] =====
    "ethstaker/eth-docker": (0.40, "Docker automation for existing Ethereum clients. Configuration/wrapping."),
    "supranational/blst": (0.85, "Original highly-optimized BLS12-381 library."),
    "wighawag/hardhat-deploy": (0.55, "Hardhat plugin. Builds on hardhat as core."),
    "libp2p/libp2p": (0.85, "Modular P2P networking stack. Originated outside Ethereum (Protocol Labs) but extensive original work."),
    "ethereum/js-ethereum-cryptography": (0.45, "README: 'Implemented with 6 noble & scure dependencies'. Wrapper/aggregator over noble libs."),
    "flashbots/mev-boost-relay": (0.80, "Original MEV-Boost relay implementation."),
    "flashbots/mev-boost": (0.85, "Original MEV-Boost middleware specification + impl."),
    "taikoxyz/taiko-mono": (0.80, "Original based rollup protocol."),
    "Vectorized/solady": (0.75, "Gas-optimized Solidity library. Original work though competing with OpenZeppelin."),
    "Consensys/gnark-crypto": (0.75, "Original crypto library backing gnark."),

    # ===== [80-89] =====
    "l2beat/l2beat": (0.65, "L2 analytics & research site. Aggregation + original research."),
    "protofire/solhint": (0.75, "Original Solidity linter."),
    "paulmillr/noble-curves": (0.85, "Original audited elliptic curve library."),
    "flashbots/rbuilder": (0.80, "Original Rust block builder. Substantial new work."),
    "arkworks-rs/algebra": (0.85, "Original finite-field/elliptic-curve crypto math library."),
    "herumi/mcl": (0.85, "Original pairing-crypto library, foundational."),
    "LFDT-web3j/web3j": (0.70, "Hyperledger fork/maintenance of web3j. Some inheritance."),
    "ethereum/py_ecc": (0.75, "Original Python ECC pairing library."),
    "lambdaclass/lambda_ethereum_consensus": (0.80, "Original Elixir consensus client."),
    "sigp/lighthouse": (0.90, "Original Rust consensus client. Sigma Prime's flagship."),

    # ===== [90-97] =====
    "otterscan/otterscan": (0.55, "Block explorer 'built on top of Erigon'. Heavily depends on Erigon."),
    "hyperledger/besu": (0.85, "Original Java enterprise Ethereum client."),
    "ethereum/web3.py": (0.85, "Foundational Python Ethereum library."),
    "eth-infinitism/account-abstraction": (0.80, "Reference implementation of ERC-4337."),
    "smartcontracts/simple-optimism-node": (0.30, "Docker compose wrapper for OP Stack nodes. Configuration only."),
    "ipsilon/evmone": (0.85, "Original fast C++ EVM implementation."),
    "ethpandaops/ethereum-package": (0.40, "Kurtosis package for deploying ethereum testnet. Configuration/orchestration."),
    "DefiLlama/chainlist": (0.45, "Chain list aggregator. Curation/list work."),
}


def get_ratings_array(repos_df, true_mean=0.7688):
    """Return ratings as a 98-dim array aligned with repos_df, mean-shifted to true_mean."""
    import numpy as np
    ratings = []
    matched = []
    missing = []
    for repo_url in repos_df["repo"]:
        # Try exact match on repo URL, then slug-based match
        slug = repo_url.replace("https://github.com/", "")
        # Try direct
        if slug in RATINGS:
            ratings.append(RATINGS[slug][0])
            matched.append(slug)
            continue
        # Try case-insensitive match
        slug_lower = slug.lower()
        found = False
        for key in RATINGS:
            if key.lower() == slug_lower:
                ratings.append(RATINGS[key][0])
                matched.append(slug)
                found = True
                break
        if not found:
            ratings.append(true_mean)
            missing.append(slug)

    raw = np.array(ratings, dtype=np.float64)
    # Mean-shift to true_mean
    shifted = raw + (true_mean - raw.mean())
    shifted = np.clip(shifted, 0.0, 1.0)
    return raw, shifted, matched, missing


if __name__ == "__main__":
    import pandas as pd
    import numpy as np
    from pathlib import Path

    repos = pd.read_csv(Path(__file__).parent / "repos_to_predict-level-2.csv")
    raw, shifted, matched, missing = get_ratings_array(repos)
    print(f"Matched: {len(matched)}/{len(repos)}")
    print(f"Missing (will use TRUE_MEAN): {missing}")
    print(f"Raw mean: {raw.mean():.4f}, shifted mean: {shifted.mean():.4f}")
    print(f"Raw range: [{raw.min():.2f}, {raw.max():.2f}]")
    print(f"Shifted range: [{shifted.min():.4f}, {shifted.max():.4f}]")
