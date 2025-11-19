#!/usr/bin/env python3
import argparse
import json
import os
import sys
import time
from dataclasses import dataclass, asdict
from typing import Optional, Dict, Any

from web3 import Web3
from web3.exceptions import BlockNotFound

DEFAULT_RPC = os.getenv("RPC_URL", "https://mainnet.infura.io/v3/your_api_key")


NETWORKS: Dict[int, str] = {
    1: "Ethereum Mainnet",
    5: "Goerli (legacy)",
    10: "Optimism",
    137: "Polygon",
    42161: "Arbitrum One",
    8453: "Base",
    11155111: "Ethereum Sepolia",
}


@dataclass
class FinalityReport:
    rpc_url: str
    chain_id: Optional[int]
    network_name: str
    target_block: int
    latest_block: Optional[int]
    confirmations: Optional[int]
    assumed_finality_blocks: int
    style: str
    style_label: str
    style_hint: str
    status: str
    risk_level: str
    eta_blocks_to_safe: Optional[int]
    eta_minutes_to_safe: Optional[float]
    measured_latency_ms: float


STYLES: Dict[str, Dict[str, str]] = {
    "aztec": {
        "label": "Aztec-style privacy rollup",
        "hint": "Bias toward conservative finality for private rollup proofs and encrypted state.",
    },
    "zama": {
        "label": "Zama-style FHE compute stack",
        "hint": "Assumes longer settling windows to account for heavy encrypted compute pipelines.",
    },
    "soundness": {
        "label": "Soundness-first protocol lab",
        "hint": "Treats finality as a correctness boundary; favors strong safety margins.",
    },
}


def network_name(chain_id: Optional[int]) -> str:
    if chain_id is None:
        return "Unknown network"
    return NETWORKS.get(chain_id, f"Chain {chain_id}")


def connect(rpc_url: str, timeout: int) -> tuple[Web3, float]:
    t0 = time.time()
    w3 = Web3(Web3.HTTPProvider(rpc_url, request_kwargs={"timeout": timeout}))
    if not w3.is_connected():
        print(f"❌ Failed to connect to RPC endpoint: {rpc_url}", file=sys.stderr)
        sys.exit(1)
    latency_ms = (time.time() - t0) * 1000.0
    return w3, latency_ms


def build_report(
    w3: Web3,
    rpc_url: str,
    target_block: int,
    finality_blocks: int,
    style: str,
    latency_ms: float,
) -> FinalityReport:
    try:
        chain_id = w3.eth.chain_id
    except Exception:
        chain_id = None

    try:
        latest_block = w3.eth.block_number
    except Exception:
        latest_block = None

    confirmations: Optional[int]
    eta_blocks_to_safe: Optional[int]
    eta_minutes_to_safe: Optional[float]

    if latest_block is None:
        confirmations = None
        eta_blocks_to_safe = None
        eta_minutes_to_safe = None
    else:
        confirmations = max(0, latest_block - target_block)
        if confirmations >= finality_blocks:
            eta_blocks_to_safe = 0
            eta_minutes_to_safe = 0.0
        else:
            eta_blocks_to_safe = finality_blocks - confirmations
            try:
                tip_block = w3.eth.get_block(latest_block)
                parent_block = w3.eth.get_block(latest_block - 1)
                dt = tip_block.timestamp - parent_block.timestamp
                avg_block_time = max(1.0, float(dt))
            except (BlockNotFound, ValueError, TypeError):
                avg_block_time = 12.0
            eta_minutes_to_safe = round(eta_blocks_to_safe * avg_block_time / 60.0, 2)

    if confirmations is None:
        status = "unknown"
        risk_level = "unknown"
    elif confirmations == 0:
        status = "unconfirmed"
        risk_level = "high"
    elif confirmations < finality_blocks:
        status = "confirming"
        risk_level = "elevated"
    else:
        status = "final-ish"
        if confirmations >= finality_blocks * 2:
            risk_level = "very_low"
        else:
            risk_level = "low"

    style_info = STYLES[style]
    return FinalityReport(
        rpc_url=rpc_url,
        chain_id=chain_id,
        network_name=network_name(chain_id),
        target_block=target_block,
        latest_block=latest_block,
        confirmations=confirmations,
        assumed_finality_blocks=finality_blocks,
        style=style,
        style_label=style_info["label"],
        style_hint=style_info["hint"],
        status=status,
        risk_level=risk_level,
        eta_blocks_to_safe=eta_blocks_to_safe,
        eta_minutes_to_safe=eta_minutes_to_safe,
        measured_latency_ms=round(latency_ms, 2),
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="rollup_finality_profiler",
        description=(
            "Estimate finality and risk level for a given block using a Web3 RPC endpoint.\n"
            "Conceptually aligned with privacy rollups (Aztec), FHE-heavy designs (Zama), "
            "and soundness-focused protocol engineering."
        ),
    )
    parser.add_argument(
        "block",
        type=int,
        help="Target block number to assess.",
    )
    parser.add_argument(
        "--rpc",
        default=DEFAULT_RPC,
        help="HTTP RPC endpoint (default: RPC_URL env or a placeholder mainnet RPC).",
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=15,
        help="RPC timeout in seconds (default: 15).",
    )
    parser.add_argument(
        "--finality-blocks",
        type=int,
        default=64,
        help="Assumed finality window in blocks (default: 64).",
    )
    parser.add_argument(
        "--style",
        choices=list(STYLES.keys()),
        default="soundness",
        help="Interpretation style: aztec, zama, or soundness (default: soundness).",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Output JSON instead of human-readable text.",
    )
    return parser.parse_args()


def print_human(report: FinalityReport) -> None:
    print("📊 rollup_finality_profiler")
    print("")
    print(f"RPC endpoint     : {report.rpc_url}")
    print(f"Network          : {report.network_name} (chainId={report.chain_id})")
    print(f"Measured latency : {report.measured_latency_ms:.2f} ms")
    print("")
    print(f"Target block     : {report.target_block}")
    print(f"Latest block     : {report.latest_block}")
    print(f"Confirmations    : {report.confirmations}")
    print(f"Assumed finality : {report.assumed_finality_blocks} blocks")
    print("")
    print(f"Status           : {report.status}")
    print(f"Risk level       : {report.risk_level}")
    if report.eta_blocks_to_safe is not None and report.eta_minutes_to_safe is not None:
        print(f"Blocks to safe   : {report.eta_blocks_to_safe}")
        print(f"ETA to safe      : {report.eta_minutes_to_safe:.2f} minutes")
    else:
        print("Blocks to safe   : unknown")
        print("ETA to safe      : unknown")
    print("")
    print(f"Interpretation style : {report.style_label} ({report.style})")
    print(f"Hint                 : {report.style_hint}")
    print("")
    print("Note: This profiler does not guarantee economic or reorg-proof finality.")
    print("      It is intended as a heuristic, soundness-oriented sanity check that")
    print("      you can layer on top of Web3 workflows in Aztec-like rollups,")
    print("      Zama-style FHE systems, or formally verified protocols.")


def main() -> int:
    args = parse_args()

    if args.block < 0:
        print("❌ Block number must be non-negative.", file=sys.stderr)
        return 1

    if args.finality_blocks <= 0:
        print("❌ --finality-blocks must be positive.", file=sys.stderr)
        return 1

    w3, latency_ms = connect(args.rpc, args.timeout)
    report = build_report(
        w3=w3,
        rpc_url=args.rpc,
        target_block=args.block,
        finality_blocks=args.finality_blocks,
        style=args.style,
        latency_ms=latency_ms,
    )

    if args.json:
        payload: Dict[str, Any] = asdict(report)
        print(json.dumps(payload, indent=2, sort_keys=True))
    else:
        print_human(report)

    if report.status in {"unknown"}:
        return 2
    if report.risk_level in {"high"}:
        return 3
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
