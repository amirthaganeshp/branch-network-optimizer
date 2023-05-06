"""Capacitated facility location solver using SciPy HiGHS MILP."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any

import numpy as np
import pandas as pd
from scipy.optimize import Bounds, LinearConstraint, milp


@dataclass(frozen=True)
class OptimizationResult:
    """Optimal branch opening and customer-to-branch assignment solution."""

    max_branches: int
    opened_branches: list[str]
    total_cost: float
    fixed_cost: float
    transport_cost: float
    avg_distance: float
    assignments: list[dict[str, Any]]
    branch_utilization: list[dict[str, Any]]


def compute_distance_matrix(customers: pd.DataFrame, branches: pd.DataFrame) -> np.ndarray:
    """Compute Euclidean distance matrix of shape (n_customers, n_branches)."""
    c_xy = customers[["x", "y"]].to_numpy(dtype=float)
    b_xy = branches[["x", "y"]].to_numpy(dtype=float)
    diff = c_xy[:, None, :] - b_xy[None, :, :]
    return np.sqrt(np.sum(diff * diff, axis=2))


def solve_branch_network(
    customers: pd.DataFrame,
    branches: pd.DataFrame,
    max_branches: int = 4,
    cost_per_unit_dist: float = 2.5,
) -> OptimizationResult:
    """Solve capacitated single-source facility location via MILP.

    Decision variables:
      - y_j in {0, 1}: whether branch j is opened
      - x_{i,j} in {0, 1}: whether customer i is assigned to branch j
    """
    n_c = len(customers)
    n_b = len(branches)
    dist = compute_distance_matrix(customers, branches)
    demands = customers["demand"].to_numpy(dtype=float)
    fixed = branches["fixed_cost"].to_numpy(dtype=float)
    caps = branches["capacity"].to_numpy(dtype=float)

    # Variable layout: [y_0..y_{B-1}, x_{0,0}..x_{C-1,B-1}]
    n_vars = n_b + n_c * n_b
    c_vec = np.zeros(n_vars, dtype=float)
    c_vec[:n_b] = fixed
    for i in range(n_c):
        start = n_b + i * n_b
        c_vec[start : start + n_b] = cost_per_unit_dist * demands[i] * dist[i, :]

    rows: list[np.ndarray] = []
    lb: list[float] = []
    ub: list[float] = []

    # 1. Each customer assigned to exactly one branch: sum_j x_{i,j} = 1
    for i in range(n_c):
        row = np.zeros(n_vars, dtype=float)
        row[n_b + i * n_b : n_b + (i + 1) * n_b] = 1.0
        rows.append(row)
        lb.append(1.0)
        ub.append(1.0)

    # 2. Capacity & linking: sum_i demand_i * x_{i,j} - cap_j * y_j <= 0
    for j in range(n_b):
        row = np.zeros(n_vars, dtype=float)
        row[j] = -caps[j]
        for i in range(n_c):
            row[n_b + i * n_b + j] = demands[i]
        rows.append(row)
        lb.append(-np.inf)
        ub.append(0.0)

    # 3. At most max_branches opened: sum_j y_j <= max_branches
    cap_row = np.zeros(n_vars, dtype=float)
    cap_row[:n_b] = 1.0
    rows.append(cap_row)
    lb.append(-np.inf)
    ub.append(float(max_branches))

    A = np.vstack(rows)
    res = milp(
        c=c_vec,
        integrality=np.ones(n_vars, dtype=int),
        bounds=Bounds(0.0, 1.0),
        constraints=LinearConstraint(A, lb, ub),
    )
    if not res.success:
        raise RuntimeError(
            f"Optimization infeasible for max_branches={max_branches}: {res.message}"
        )

    sol = np.rint(res.x).astype(int)
    y_open = sol[:n_b]
    x_assign = sol[n_b:].reshape(n_c, n_b)

    opened_ids = [str(branches.iloc[j]["branch_id"]) for j in range(n_b) if y_open[j] == 1]
    assignments: list[dict[str, Any]] = []
    assigned_dists: list[float] = []
    used_cap = np.zeros(n_b, dtype=float)

    for i in range(n_c):
        j = int(np.argmax(x_assign[i]))
        d_ij = float(dist[i, j])
        assigned_dists.append(d_ij)
        used_cap[j] += float(demands[i])
        assignments.append(
            {
                "customer_id": str(customers.iloc[i]["customer_id"]),
                "branch_id": str(branches.iloc[j]["branch_id"]),
                "distance": round(d_ij, 2),
                "demand": int(demands[i]),
            }
        )

    utilization: list[dict[str, Any]] = []
    for j in range(n_b):
        cap_j = int(caps[j])
        load_j = int(used_cap[j])
        utilization.append(
            {
                "branch_id": str(branches.iloc[j]["branch_id"]),
                "name": str(branches.iloc[j]["name"]),
                "opened": bool(y_open[j] == 1),
                "fixed_cost": float(fixed[j]),
                "capacity": cap_j,
                "assigned_demand": load_j,
                "utilization_pct": round((load_j / cap_j) * 100.0, 1) if cap_j else 0.0,
            }
        )

    fixed_total = float(np.sum(fixed * y_open))
    total_cost = float(res.fun)
    transport_total = max(0.0, total_cost - fixed_total)

    return OptimizationResult(
        max_branches=max_branches,
        opened_branches=opened_ids,
        total_cost=round(total_cost, 2),
        fixed_cost=round(fixed_total, 2),
        transport_cost=round(transport_total, 2),
        avg_distance=round(float(np.mean(assigned_dists)), 2),
        assignments=assignments,
        branch_utilization=utilization,
    )


def result_to_dict(result: OptimizationResult) -> dict[str, Any]:
    """Convert OptimizationResult dataclass to JSON-serializable dict."""
    return asdict(result)
