"""Tests for customer clustering, MILP facility location solver, and CLI."""

from __future__ import annotations

import json
from pathlib import Path

from branch_optimizer.cli import main
from branch_optimizer.clustering import evaluate_k_range, segment_customers
from branch_optimizer.data import generate_network_data
from branch_optimizer.optimizer import solve_branch_network


def test_generate_network_data_is_reproducible() -> None:
    d1 = generate_network_data(seed=42)
    d2 = generate_network_data(seed=42)
    assert d1.customers.equals(d2.customers)
    assert d1.branches.equals(d2.branches)
    assert len(d1.customers) == 120
    assert len(d1.branches) == 10


def test_clustering_diagnostics_and_segments() -> None:
    ds = generate_network_data(seed=42)
    diag = evaluate_k_range(ds.customers, k_values=[3, 4, 5, 6])
    assert len(diag) == 4
    assert all(0.0 < row["silhouette"] < 1.0 for row in diag)

    segmented = segment_customers(ds.customers, n_clusters=5)
    assert set(segmented["segment"].unique()) == {0, 1, 2, 3, 4}


def test_milp_respects_capacity_and_branch_budget() -> None:
    ds = generate_network_data(seed=42)
    sol = solve_branch_network(ds.customers, ds.branches, max_branches=4)
    assert len(sol.opened_branches) <= 4
    assert len(sol.assignments) == len(ds.customers)
    assert sol.total_cost == round(sol.fixed_cost + sol.transport_cost, 2)

    for row in sol.branch_utilization:
        assert row["assigned_demand"] <= row["capacity"]
        if not row["opened"]:
            assert row["assigned_demand"] == 0


def test_cli_export_dashboard(tmp_path: Path) -> None:
    out_file = tmp_path / "dashboard.json"
    assert main(["export-dashboard", "--out", str(out_file)]) == 0
    payload = json.loads(out_file.read_text(encoding="utf-8"))
    assert sorted(payload["scenarios"].keys()) == ["3", "4", "5", "6"]
    assert len(payload["k_diagnostics"]) == 7
