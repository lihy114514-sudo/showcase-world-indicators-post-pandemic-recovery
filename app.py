from __future__ import annotations

import json

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from src.config import FEATURE_COLUMNS, INDICATORS, PROCESSED_DIR

st.set_page_config(page_title="Post-Pandemic Recovery Paths", page_icon="bar_chart", layout="wide")


def load_outputs() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, dict[str, object]]:
    required = ["country_year_analysis.csv", "cluster_profiles.csv", "cluster_transitions.csv", "pipeline_metadata.json"]
    missing = [name for name in required if not (PROCESSED_DIR / name).exists()]
    if missing:
        raise FileNotFoundError("Run `python run_pipeline.py` first. Missing: " + ", ".join(missing))
    metadata = json.loads((PROCESSED_DIR / "pipeline_metadata.json").read_text(encoding="utf-8"))
    return (
        pd.read_csv(PROCESSED_DIR / "country_year_analysis.csv"),
        pd.read_csv(PROCESSED_DIR / "cluster_profiles.csv"),
        pd.read_csv(PROCESSED_DIR / "cluster_transitions.csv"),
        metadata,
    )


def indicator_label(feature: str) -> str:
    return INDICATORS[feature]["label"]


try:
    analysis, profiles, transitions, metadata = load_outputs()
except FileNotFoundError as exc:
    st.title("Post-Pandemic Economic Recovery Paths")
    st.info(str(exc))
    st.stop()

st.sidebar.title("Navigation")
page = st.sidebar.radio("View", ["Overview", "Country Explorer", "Cluster Transitions", "Methodology"])
years = sorted(analysis["year"].unique())

if page == "Overview":
    st.title("Post-Pandemic Economic Recovery Paths")
    st.caption("Independent WDI analysis for data and industry-research portfolios. Not investment advice.")
    selected_year = st.selectbox("Year", years, index=years.index(2024) if 2024 in years else len(years) - 1)
    frame = analysis.loc[analysis["year"] == selected_year].copy()
    metrics = st.columns(4)
    metrics[0].metric("Economies analysed", frame["country_code"].nunique())
    metrics[1].metric("Clusters", int(frame["cluster_id"].nunique()))
    metrics[2].metric("Median recovery index", f"{frame['recovery_index'].median():.2f}")
    metrics[3].metric("Median change vs 2019", f"{frame['recovery_change_from_2019'].median():.2f}")
    left, right = st.columns([1.5, 1])
    with left:
        map_chart = px.choropleth(
            frame,
            locations="country_code",
            color="recovery_change_from_2019",
            hover_name="country_name",
            hover_data={"cluster_label": True, "recovery_index": ":.2f"},
            color_continuous_scale="RdYlGn",
            title=f"Recovery-index change from 2019 ({selected_year})",
        )
        st.plotly_chart(map_chart, use_container_width=True)
    with right:
        top = frame.nlargest(10, "recovery_change_from_2019").sort_values("recovery_change_from_2019")
        chart = px.bar(top, x="recovery_change_from_2019", y="country_name", orientation="h", title="Largest improvement vs 2019")
        st.plotly_chart(chart, use_container_width=True)

elif page == "Country Explorer":
    st.title("Country Explorer")
    options = analysis[["country_code", "country_name"]].drop_duplicates().sort_values("country_name")
    names = options.set_index("country_code")["country_name"].to_dict()
    default_codes = [code for code in ["AUS", "CHN"] if code in names]
    selected_codes = st.multiselect("Economies", options["country_code"], default=default_codes, format_func=lambda code: names[code])
    if not selected_codes:
        st.warning("Select at least one economy to explore its recovery path.")
        st.stop()
    country_data = analysis.loc[analysis["country_code"].isin(selected_codes)]
    line = px.line(country_data, x="year", y="recovery_index", color="country_name", markers=True, title="Recovery index over time")
    st.plotly_chart(line, use_container_width=True)
    selected_year = st.selectbox("Profile year", years, index=years.index(2024) if 2024 in years else len(years) - 1)
    profile = country_data.loc[country_data["year"] == selected_year]
    profile_long = profile.melt(
        id_vars=["country_name"],
        value_vars=[f"{feature}_z" for feature in FEATURE_COLUMNS],
        var_name="indicator",
        value_name="direction_adjusted_z_score",
    )
    profile_long["indicator"] = profile_long["indicator"].str.removesuffix("_z").map(indicator_label)
    profile_chart = px.bar(
        profile_long,
        x="indicator",
        y="direction_adjusted_z_score",
        color="country_name",
        barmode="group",
        title=f"Direction-adjusted standardised profile ({selected_year})",
        labels={"indicator": "", "direction_adjusted_z_score": "Standardised score", "country_name": "Economy"},
    )
    st.plotly_chart(profile_chart, use_container_width=True)
    st.dataframe(profile[["country_name", "cluster_label", "recovery_index", "recovery_change_from_2019"] + FEATURE_COLUMNS].round(3), use_container_width=True)

elif page == "Cluster Transitions":
    st.title("Cluster Transitions")
    pairs = transitions[["from_year", "to_year"]].drop_duplicates().sort_values(["from_year", "to_year"])
    labels = pairs.apply(lambda row: f"{row.from_year} to {row.to_year}", axis=1).tolist()
    selected_pair = st.selectbox("Transition period", labels)
    from_year, to_year = [int(value.strip()) for value in selected_pair.split("to")]
    flow = transitions.loc[(transitions["from_year"] == from_year) & (transitions["to_year"] == to_year)].copy()
    flow["source_node"] = flow["source_cluster"] + f" ({from_year})"
    flow["target_node"] = flow["target_cluster"] + f" ({to_year})"
    nodes = list(dict.fromkeys(flow["source_node"].tolist() + flow["target_node"].tolist()))
    node_index = {label: index for index, label in enumerate(nodes)}
    sankey = go.Figure(go.Sankey(node=dict(label=nodes, pad=18, thickness=20), link=dict(source=flow["source_node"].map(node_index), target=flow["target_node"].map(node_index), value=flow["country_count"])))
    sankey.update_layout(title=f"Country cluster movement: {from_year} to {to_year}")
    st.plotly_chart(sankey, use_container_width=True)
    selected_year = st.selectbox("PCA year", years, index=years.index(to_year))
    scatter_data = analysis.loc[analysis["year"] == selected_year]
    scatter = px.scatter(scatter_data, x="pca_1", y="pca_2", color="cluster_label", hover_name="country_name", title=f"Country profiles in PCA space ({selected_year})")
    st.plotly_chart(scatter, use_container_width=True)

else:
    st.title("Methodology")
    st.markdown("""
**Data source.** World Bank World Development Indicators, accessed through the WDI API. The project records an access timestamp and indicator codes after every pipeline run.

**Coverage.** Real countries/economies only; regional and income aggregates are excluded. The scope is 2015-2024, with 2019 as the pre-pandemic baseline, 2021 as the shock period, and 2024 as the recovery period.

**Data quality.** Interior country-level gaps are linearly interpolated. Remaining gaps are filled with the same-year median for that indicator. The pipeline exports a missingness report.

**Recovery index.** Six indicators are direction-adjusted, globally standardised, and equally weighted. It is an explanatory comparison tool, not a causal claim or investment recommendation.

**Clusters.** KMeans is evaluated for k=3..6 using silhouette score. A fixed random seed supports reproducible country transitions over time.
""")
    st.json(metadata)
