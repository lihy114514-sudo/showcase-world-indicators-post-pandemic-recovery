"""Run the WDI download and analysis pipeline from an empty data directory."""

from __future__ import annotations

import json

from src.analysis import analyze_panel, build_transitions, clean_panel
from src.config import PROCESSED_DIR
from src.download import fetch_wdi_panel


def main() -> None:
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    raw_panel, metadata = fetch_wdi_panel()
    cleaned, missingness = clean_panel(raw_panel)
    analysis, profiles, cluster_scores = analyze_panel(cleaned)
    transitions = build_transitions(analysis)
    analysis.to_csv(PROCESSED_DIR / "country_year_analysis.csv", index=False)
    profiles.to_csv(PROCESSED_DIR / "cluster_profiles.csv", index=False)
    cluster_scores.to_csv(PROCESSED_DIR / "cluster_selection_scores.csv", index=False)
    transitions.to_csv(PROCESSED_DIR / "cluster_transitions.csv", index=False)
    missingness.to_csv(PROCESSED_DIR / "missingness_report.csv", index=False)
    metadata["selected_cluster_count"] = int(cluster_scores.loc[cluster_scores["silhouette_score"].idxmax(), "n_clusters"])
    metadata["output_rows"] = int(len(analysis))
    metadata["output_countries"] = int(analysis["country_code"].nunique())
    (PROCESSED_DIR / "pipeline_metadata.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    print(f"Generated analysis for {metadata['output_countries']} countries and {metadata['output_rows']} country-years.")


if __name__ == "__main__":
    main()
