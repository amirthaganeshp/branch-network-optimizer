"""K-Means customer segmentation with elbow inertia and silhouette diagnostics."""

from __future__ import annotations

from typing import Any

import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler


def evaluate_k_range(
    customers: pd.DataFrame,
    k_values: list[int] | None = None,
    random_state: int = 42,
) -> list[dict[str, Any]]:
    """Evaluate inertia and silhouette score across candidate cluster counts."""
    ks = k_values or [2, 3, 4, 5, 6, 7, 8]
    features = StandardScaler().fit_transform(customers[["x", "y", "demand"]])
    diagnostics: list[dict[str, Any]] = []

    for k in ks:
        km = KMeans(n_clusters=k, n_init=10, random_state=random_state)
        labels = km.fit_predict(features)
        sil = float(silhouette_score(features, labels))
        diagnostics.append(
            {
                "k": int(k),
                "inertia": round(float(km.inertia_), 2),
                "silhouette": round(sil, 4),
            }
        )
    return diagnostics


def segment_customers(
    customers: pd.DataFrame,
    n_clusters: int = 5,
    random_state: int = 42,
) -> pd.DataFrame:
    """Assign K-Means segment IDs to each customer node."""
    features = StandardScaler().fit_transform(customers[["x", "y", "demand"]])
    km = KMeans(n_clusters=n_clusters, n_init=10, random_state=random_state)
    out = customers.copy()
    out["segment"] = km.fit_predict(features).astype(int)
    return out
