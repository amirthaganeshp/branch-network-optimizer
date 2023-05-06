"""CLI for branch network segmentation, MILP optimization, and dashboard export."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from branch_optimizer.clustering import evaluate_k_range, segment_customers
from branch_optimizer.data import generate_network_data
from branch_optimizer.optimizer import result_to_dict, solve_branch_network


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="branch-optimizer",
        description="Customer clustering + capacitated branch network MILP optimizer.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    opt_p = sub.add_parser("optimize", help="Run MILP optimization for a branch budget.")
    opt_p.add_argument("--max-branches", type=int, default=4)
    opt_p.add_argument("--seed", type=int, default=42)

    exp_p = sub.add_parser("export-dashboard", help="Export scenarios + clusters to docs/data.")
    exp_p.add_argument("--out", type=Path, default=Path("docs/data/dashboard.json"))
    exp_p.add_argument("--seed", type=int, default=42)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    dataset = generate_network_data(seed=args.seed)

    if args.command == "optimize":
        sol = solve_branch_network(
            dataset.customers, dataset.branches, max_branches=args.max_branches
        )
        print(json.dumps(result_to_dict(sol), indent=2))
        return 0

    if args.command == "export-dashboard":
        k_eval = evaluate_k_range(dataset.customers)
        best_k = max(k_eval, key=lambda item: item["silhouette"])["k"]
        segmented = segment_customers(dataset.customers, n_clusters=best_k)

        scenarios = {}
        for p in [3, 4, 5, 6]:
            sol = solve_branch_network(segmented, dataset.branches, max_branches=p)
            scenarios[str(p)] = result_to_dict(sol)

        payload = {
            "seed": args.seed,
            "best_k": best_k,
            "k_diagnostics": k_eval,
            "customers": segmented.to_dict(orient="records"),
            "branches": dataset.branches.to_dict(orient="records"),
            "scenarios": scenarios,
        }
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        print(f"Wrote dashboard data to {args.out}")
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
