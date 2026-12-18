"""Data quality, recovery-index, clustering, and transition analysis helpers."""

from __future__ import annotations

import os

# Keep small portfolio runs quiet and reproducible on Windows/MKL installations.
os.environ.setdefault("LOKY_MAX_CPU_COUNT", "4")
os.environ.setdefault("OMP_NUM_THREADS", "1")

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler

from src.config import COUNTRY_COLUMNS, FEATURE_COLUMNS, INDICATORS, KEY_YEARS, RANDOM_STATE


def validate_panel(panel: pd.DataFrame) -> None:
    required = set(COUNTRY_COLUMNS + FEATURE_COLUMNS)
    missing = sorted(required.difference(panel.columns))
    if missing:
        raise ValueError(f"Panel is missing required columns: {missing}")
    if panel.duplicated(COUNTRY_COLUMNS).any():
        raise ValueError("Panel contains duplicate country-year records.")
    if panel.empty:
        raise ValueError("Panel has no data.")


def clean_panel(panel: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Interpolate within each country, then median-impute remaining yearly gaps."""
    validate_panel(panel)
    data = panel.copy().sort_values(["country_code", "year"])
    before = data[FEATURE_COLUMNS].isna().sum()
    data[FEATURE_COLUMNS] = data.groupby("country_code")[FEATURE_COLUMNS].transform(
        lambda group: group.interpolate(method="linear", limit_area="inside")
    )
    after_interpolation = data[FEATURE_COLUMNS].isna().sum()
    for feature in FEATURE_COLUMNS:
        data[feature] = data[feature].fillna(data.groupby("year")[feature].transform("median"))
    after_imputation = data[FEATURE_COLUMNS].isna().sum()
    for feature in FEATURE_COLUMNS:
        data[feature] = data[feature].fillna(data[feature].median())
    after_global_median = data[FEATURE_COLUMNS].isna().sum()
    report = pd.DataFrame(
        {
            "feature": FEATURE_COLUMNS,
            "missing_before": [int(before[item]) for item in FEATURE_COLUMNS],
            "filled_by_interpolation": [int(before[item] - after_interpolation[item]) for item in FEATURE_COLUMNS],
            "filled_by_year_median": [int(after_interpolation[item] - after_imputation[item]) for item in FEATURE_COLUMNS],
            "filled_by_global_median": [int(after_imputation[item] - after_global_median[item]) for item in FEATURE_COLUMNS],
            "missing_after": [int(after_global_median[item]) for item in FEATURE_COLUMNS],
        }
    )
    if data[FEATURE_COLUMNS].isna().any().any():
        raise ValueError("Missing values remain after the documented cleaning procedure.")
    return data, report


def select_cluster_count(features: np.ndarray) -> tuple[int, pd.DataFrame]:
    """Choose k from 3..6 by silhouette score, preferring smaller k on ties."""
    scores = []
    for n_clusters in range(3, 7):
        if len(features) <= n_clusters:
            continue
        labels = KMeans(n_clusters=n_clusters, random_state=RANDOM_STATE, n_init=20).fit_predict(features)
        scores.append({"n_clusters": n_clusters, "silhouette_score": float(silhouette_score(features, labels))})
    if not scores:
        raise ValueError("Not enough observations to evaluate 3-6 clusters.")
    score_frame = pd.DataFrame(scores).sort_values(["silhouette_score", "n_clusters"], ascending=[False, True])
    return int(score_frame.iloc[0]["n_clusters"]), score_frame.sort_values("n_clusters")


def analyze_panel(cleaned: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Create recovery scores, stable cluster labels, PCA coordinates, and profiles."""
    directions = np.array([INDICATORS[feature]["direction"] for feature in FEATURE_COLUMNS])
    scaled = StandardScaler().fit_transform(cleaned[FEATURE_COLUMNS].to_numpy(dtype=float) * directions)
    cluster_count, cluster_scores = select_cluster_count(scaled)
    analysis = cleaned.copy()
    for index, feature in enumerate(FEATURE_COLUMNS):
        analysis[f"{feature}_z"] = scaled[:, index]
    analysis["recovery_index"] = scaled.mean(axis=1)
    analysis["cluster_id"] = KMeans(n_clusters=cluster_count, random_state=RANDOM_STATE, n_init=20).fit_predict(scaled) + 1
    analysis["cluster_label"] = analysis["cluster_id"].map(lambda value: f"Cluster {value}")
    coordinates = PCA(n_components=2, random_state=RANDOM_STATE).fit_transform(scaled)
    analysis["pca_1"] = coordinates[:, 0]
    analysis["pca_2"] = coordinates[:, 1]
    baseline = analysis.loc[analysis["year"] == 2019, ["country_code", "recovery_index"]].rename(columns={"recovery_index": "baseline_recovery_index"})
    analysis = analysis.merge(baseline, on="country_code", how="left")
    analysis["recovery_change_from_2019"] = analysis["recovery_index"] - analysis["baseline_recovery_index"]
    profiles = analysis.groupby(["cluster_id", "cluster_label"], as_index=False)[FEATURE_COLUMNS + ["recovery_index"]].mean().sort_values("cluster_id")
    return analysis, profiles, cluster_scores


def build_transitions(analysis: pd.DataFrame) -> pd.DataFrame:
    """Count country movements between pre-shock, shock, and recovery years."""
    records = []
    for from_year, to_year in zip(KEY_YEARS, KEY_YEARS[1:]):
        source = analysis.loc[analysis["year"] == from_year, ["country_code", "cluster_label"]].rename(columns={"cluster_label": "source_cluster"})
        target = analysis.loc[analysis["year"] == to_year, ["country_code", "cluster_label"]].rename(columns={"cluster_label": "target_cluster"})
        grouped = source.merge(target, on="country_code", how="inner").groupby(["source_cluster", "target_cluster"], as_index=False).size()
        grouped["from_year"] = from_year
        grouped["to_year"] = to_year
        records.append(grouped.rename(columns={"size": "country_count"}))
    return pd.concat(records, ignore_index=True)
