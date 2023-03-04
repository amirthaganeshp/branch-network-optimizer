# Branch Network Optimizer

Customer segmentation and capacitated branch-network optimization inspired by Georgia Tech **ISYE 6501 (Introduction to Analytics Modeling)**—combining **K-Means clustering** (elbow & silhouette diagnostics) with **Mixed-Integer Linear Programming (`scipy.optimize.milp` / HiGHS)** to choose optimal branch sites and customer assignments.

**Live Interactive Explorer:** https://amirthaganeshp.github.io/branch-network-optimizer/

## Highlights
- **Reproducible Regional Demand (`data.py`):** Seeded generator producing multi-cluster customer demand zones and candidate branch sites with fixed opening costs and capacities.
- **K-Means Segmentation (`clustering.py`):** Evaluates `k = 2..8` clusters using inertia (elbow) and silhouette scores on standardized coordinates & demand.
- **Capacitated Facility Location MILP (`optimizer.py`):** Solves exact binary open/assign decisions minimizing `fixed_cost + transport_cost * distance * demand` subject to branch capacity and max-open-branches constraints.
- **Interactive Web UI (`docs/`):** Visualizes the optimized network map, elbow/silhouette chart, scenario comparison (`2..6` branches), and live browser re-assignment explorer.

## Quickstart

```bash
uv sync
uv run ruff check .
uv run pytest -v
uv run branch-optimizer optimize --max-branches 4
```
