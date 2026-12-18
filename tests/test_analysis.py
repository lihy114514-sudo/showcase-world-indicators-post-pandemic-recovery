import pandas as pd
import pytest

from src.analysis import analyze_panel, build_transitions, clean_panel, validate_panel
from src.config import FEATURE_COLUMNS


def make_panel() -> pd.DataFrame:
    rows = []
    countries = [("AUS", "Australia"), ("CHN", "China"), ("BRA", "Brazil"), ("IND", "India"), ("ZAF", "South Africa"), ("MEX", "Mexico"), ("JPN", "Japan")]
    for country_index, (code, name) in enumerate(countries):
        for year in range(2015, 2025):
            row = {"country_code": code, "country_name": name, "year": year}
            for feature_index, feature in enumerate(FEATURE_COLUMNS):
                row[feature] = country_index * 10 + feature_index + (year - 2015) * 0.1
            rows.append(row)
    return pd.DataFrame(rows)


def test_validate_panel_rejects_duplicates():
    panel = make_panel()
    duplicated = pd.concat([panel, panel.iloc[[0]]], ignore_index=True)
    with pytest.raises(ValueError, match="duplicate"):
        validate_panel(duplicated)


def test_clean_panel_fills_internal_and_yearly_missing_values():
    panel = make_panel()
    panel.loc[(panel.country_code == "AUS") & (panel.year == 2020), "gdp_growth"] = None
    panel.loc[panel.year == 2015, "inflation"] = None
    cleaned, report = clean_panel(panel)
    assert not cleaned[FEATURE_COLUMNS].isna().any().any()
    assert report.loc[report.feature == "gdp_growth", "filled_by_interpolation"].iloc[0] == 1
    assert report.loc[report.feature == "inflation", "filled_by_global_median"].iloc[0] == 7


def test_analysis_is_reproducible_and_builds_transitions():
    cleaned, _ = clean_panel(make_panel())
    analysis_one, profiles_one, scores_one = analyze_panel(cleaned)
    analysis_two, profiles_two, scores_two = analyze_panel(cleaned)
    assert analysis_one["cluster_id"].tolist() == analysis_two["cluster_id"].tolist()
    assert analysis_one["recovery_change_from_2019"].notna().all()
    assert profiles_one["cluster_id"].equals(profiles_two["cluster_id"])
    assert scores_one["n_clusters"].tolist() == [3, 4, 5, 6]
    assert scores_one.equals(scores_two)
    transitions = build_transitions(analysis_one)
    assert set(zip(transitions.from_year, transitions.to_year)) == {(2019, 2021), (2021, 2024)}
    assert transitions.country_count.sum() == 14
