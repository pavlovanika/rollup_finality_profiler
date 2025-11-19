# rollup_finality_profiler

rollup_finality_profiler is a small CLI tool that estimates how “final” a given block looks from the point of view of a Web3 RPC endpoint. It is conceptually aligned with ideas from Aztec-style privacy rollups, Zama-style FHE systems, and soundness-first protocol engineering, where finality and reorg risk matter for proofs, encrypted compute, and correctness guarantees.


Repository layout

This repository intentionally contains exactly two files:

- app.py
- README.md


What the tool does

Given:

- a target block number
- an RPC endpoint
- an assumed finality window in blocks
- an interpretation style (aztec, zama, soundness)

the tool:

- connects to the given RPC endpoint
- fetches chain ID and latest block number
- measures simple connection latency
- computes the number of confirmations for the target block
- compares confirmations against your assumed finality window
- estimates how many more blocks and minutes may be needed to reach that window
- assigns a human friendly status and risk level

It does not send transactions and does not require any private keys. It is purely read only.


Status and risk levels

Status values:

- unconfirmed: 0 confirmations, the target block is at or above the tip
- confirming: confirmations are positive but below the finality window
- final-ish: confirmations are at or above the finality window

Risk levels:

- high: block is unconfirmed
- elevated: block is confirming but below the finality window
- low: block has reached the finality window
- very_low: block has at least twice the finality window in confirmations
- unknown: the tool could not determine confirmations


Interpretation styles

The style flag adjusts only the language and interpretation hints, not the core math. The profiles are:

- aztec  
  Aztec-style privacy rollup viewpoint, biased toward conservative finality because private proofs and encrypted state may rely heavily on stability.

- zama  
  Zama-style FHE compute viewpoint, where heavy encrypted pipelines may justify longer settling windows and more conservative operational assumptions.

- soundness  
  Soundness-first protocol lab viewpoint, where finality is treated as a correctness boundary and strong safety margins are recommended.

These styles do not reference any proprietary systems; they are conceptual lenses.


Installation

Requirements:

- Python 3.10 or newer
- web3 Python package

Install the dependency:

pip install web3

Then:

1. Create a new GitHub repository with any name.
2. Place app.py and this README.md in the root directory.
3. Commit and push if desired.


Usage

All commands below assume you are in the root directory of the repository.

Check finality for block 19000000 on Ethereum mainnet:

python app.py 19000000 --rpc https://mainnet.infura.io/v3/YOUR_KEY

Use a different finality window, e.g. 120 blocks, with a soundness focused interpretation:

python app.py 19000000 --rpc https://mainnet.infura.io/v3/YOUR_KEY --finality-blocks 120 --style soundness

View through an Aztec style privacy rollup lens:

python app.py 19000000 --rpc https://mainnet.infura.io/v3/YOUR_KEY --finality-blocks 64 --style aztec

View through a Zama style FHE compute lens:

python app.py 19000000 --rpc https://mainnet.infura.io/v3/YOUR_KEY --finality-blocks 96 --style zama

Get JSON output for dashboards or CI pipelines:

python app.py 19000000 --rpc https://mainnet.infura.io/v3/YOUR_KEY --json


Environment variables

If you set the RPC_URL environment variable, it becomes the default RPC:

export RPC_URL="https://mainnet.infura.io/v3/YOUR_KEY"

Then you can omit the --rpc flag:

python app.py 19000000


Output fields

In human readable mode, the tool prints:

- RPC endpoint and network name
- measured latency
- target block and latest block
- confirmation count
- assumed finality window in blocks
- status and risk level
- blocks and minutes remaining to reach the finality window (if applicable)
- interpretation style and a short hint

In JSON mode, it prints a structured object derived from the FinalityReport dataclass, including:

- rpc_url
- chain_id
- network_name
- target_block
- latest_block
- confirmations
- assumed_finality_blocks
- style, style_label, style_hint
- status
- risk_level
- eta_blocks_to_safe
- eta_minutes_to_safe
- measured_latency_ms


Exit codes

The tool uses simple exit codes suitable for scripting:

- 0: status known and risk level is not high
- 1: invalid arguments or connection failures
- 2: status is unknown
- 3: risk level is high (unconfirmed block)

These can be combined with JSON output in automation to gate operations that depend on a certain finality posture.


Notes

- The estimates are heuristic, not economic or protocol level finality guarantees.
- The tool relies entirely on the honesty and correctness of the RPC endpoint.
- It is most useful as a small soundness oriented check to integrate into pipelines that involve zk proofs, FHE jobs, or formally verified systems where reorg risk matters.

