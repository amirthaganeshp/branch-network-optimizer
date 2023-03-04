"""Seeded customer demand and candidate branch site generator."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd


@dataclass(frozen=True)
class NetworkDataset:
    """Container for customer demand nodes and candidate branch locations."""

    customers: pd.DataFrame
    branches: pd.DataFrame


def generate_network_data(
    n_customers: int = 120,
    n_branches: int = 10,
    seed: int = 42,
) -> NetworkDataset:
    """Generate reproducible multi-cluster customer demand and candidate branch sites."""
    rng = np.random.default_rng(seed)

    centers = np.array(
        [
            [22.0, 74.0],
            [74.0, 76.0],
            [28.0, 26.0],
            [76.0, 28.0],
            [50.0, 52.0],
        ]
    )
    cluster_ids = rng.integers(0, len(centers), size=n_customers)
    coords = centers[cluster_ids] + rng.normal(0.0, 8.5, size=(n_customers, 2))
    coords = np.clip(coords, 4.0, 96.0)
    demand = rng.integers(12, 48, size=n_customers)

    customers = pd.DataFrame(
        {
            "customer_id": [f"C{i + 1:03d}" for i in range(n_customers)],
            "x": np.round(coords[:, 0], 2),
            "y": np.round(coords[:, 1], 2),
            "demand": demand,
            "region_hint": cluster_ids,
        }
    )

    branch_coords = np.array(
        [
            [20.0, 75.0],
            [30.0, 68.0],
            [72.0, 78.0],
            [80.0, 68.0],
            [24.0, 24.0],
            [36.0, 32.0],
            [74.0, 26.0],
            [82.0, 36.0],
            [50.0, 52.0],
            [52.0, 36.0],
        ]
    )
    if n_branches != len(branch_coords):
        extra = rng.uniform(10.0, 90.0, size=(n_branches, 2))
        branch_coords = extra

    fixed_costs = rng.integers(4200, 7600, size=len(branch_coords)).astype(float)
    capacities = rng.integers(950, 1450, size=len(branch_coords)).astype(int)

    branches = pd.DataFrame(
        {
            "branch_id": [f"B{i + 1:02d}" for i in range(len(branch_coords))],
            "name": [
                "Northgate",
                "Westside Hub",
                "Northeast Plaza",
                "Highland Park",
                "Southpoint",
                "Riverbend",
                "Eastgate",
                "Harbor View",
                "Midtown Central",
                "Crossroads",
            ][: len(branch_coords)]
            if len(branch_coords) == 10
            else [f"Site {i + 1}" for i in range(len(branch_coords))],
            "x": np.round(branch_coords[:, 0], 2),
            "y": np.round(branch_coords[:, 1], 2),
            "fixed_cost": fixed_costs,
            "capacity": capacities,
        }
    )

    return NetworkDataset(customers=customers, branches=branches)
