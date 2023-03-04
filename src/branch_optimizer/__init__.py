"""Customer segmentation and capacitated branch network MILP optimization."""

from branch_optimizer.clustering import evaluate_k_range, segment_customers
from branch_optimizer.data import generate_network_data
from branch_optimizer.optimizer import OptimizationResult, solve_branch_network

__all__ = [
    "OptimizationResult",
    "evaluate_k_range",
    "generate_network_data",
    "segment_customers",
    "solve_branch_network",
]
