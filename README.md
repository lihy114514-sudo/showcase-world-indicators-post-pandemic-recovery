# Post-Pandemic Economic Recovery Paths

[中文说明](README.zh-CN.md)  ·  [Portfolio case study (中文)](https://hangyi-data-portfolio.foggycinch32.chatgpt.site/#p0)

## How do economic profiles differ across economies?

I built a panel of **217 economies and 2,170 annual observations** from six World Bank indicators. An equal-weight index tracks change from 2019, while a single KMeans model keeps group assignments comparable across 2019, 2021 and 2024.

Six clusters scored highest among the four candidates (**0.221** silhouette), but separation was weak. Use the dashboard to inspect individual indicators rather than treating clusters as recovery rankings.

![Silhouette by cluster count](assets/results.png)

[WDI client](src/download.py) · [Index and clustering](src/analysis.py) · [Streamlit](app.py) · [Tests](tests/)

Chart source for this run (generated locally): `data/processed/cluster_selection_scores.csv` · WDI • 2026-08-25 UTC

Independent implementation inspired by a coursework topic. It uses public data and excludes original assignments, team materials and personal records. This is descriptive analysis, not investment advice or causal inference.

## Questions

- How did country-level economic profiles change between the 2019 pre-pandemic baseline, the 2021 shock period, and 2024?
- Which economies show the largest direction-adjusted improvement relative to 2019?
- How did economies move between comparable multi-indicator clusters?

## Indicators

| Dimension | WDI indicator |
| --- | --- |
| Growth | GDP growth (annual %) - `NY.GDP.MKTP.KD.ZG` |
| Price stability | Inflation, consumer prices (annual %) - `FP.CPI.TOTL.ZG` |
| Labour market | Unemployment, total (% of total labor force) - `SL.UEM.TOTL.ZS` |
| External exposure | Trade (% of GDP) - `NE.TRD.GNFS.ZS` |
| Industrial base | Manufacturing, value added (% of GDP) - `NV.IND.MANF.ZS` |
| Social outcome | Life expectancy at birth, total (years) - `SP.DYN.LE00.IN` |

Higher GDP growth, trade, manufacturing share, and life expectancy are treated as positive in the equal-weight recovery index. Higher inflation and unemployment are treated as negative. This direction adjustment is a transparent comparison choice, not a causal model.

## Run locally

Use a separate Python 3.11 or 3.12 environment in the repository root. Initial data download requires network access.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
python run_pipeline.py
python -m streamlit run app.py
```

The pipeline downloads only the requested WDI series from the official API, excludes World Bank aggregates, interpolates internal country-level gaps, then fills remaining gaps with same-year medians. If an entire year is missing for an indicator, it uses that indicator's full-period median as a documented final fallback. Generated data remains ignored by Git and is rebuilt locally.

## Application pages

- **Overview:** global recovery-index map and the strongest improvements relative to 2019.
- **Country Explorer:** country selection, recovery-index trends, direction-adjusted standardised indicator profiles, and cluster context.
- **Cluster Transitions:** 2019 -> 2021 -> 2024 Sankey flows and PCA country profiles.
- **Methodology:** data provenance, missing-data policy, index definition, and reproducibility metadata.

## Screenshots

![Overview page](assets/overview.png)

![Country Explorer page](assets/country-explorer.png)

Screenshots are generated from a local pipeline run and use only independently downloaded WDI data.

## Reproducibility and testing

```powershell
python -m pytest
python -m compileall src app.py
```

Tests validate schema, duplicate handling, documented missing-data treatment, deterministic clustering, and transition output. The final pipeline run writes `pipeline_metadata.json`, including the WDI API access time and selected cluster count.

## Data attribution and license

Data source: World Bank, *World Development Indicators (WDI)*, accessed via the [World Bank API](https://data.worldbank.org/). WDI is licensed under [CC BY 4.0](https://datacatalog.worldbank.org/public-licenses). This project records access dates and transforms the data independently. It does not imply World Bank endorsement.

Some WDI indicators may originate with third-party providers and can carry additional attribution requirements. Check the current WDI metadata before changing indicator selections or redistributing derived data.

## Streamlit Community Cloud deployment

1. Create a GitHub repository after reviewing `git status` and `PUBLISHING_CHECKLIST.md`; choose private or public visibility based on the intended audience.
2. Push source files only; do not push `data/raw/` or `data/processed/`.
3. In Streamlit Community Cloud, choose the repository and set the main file to `app.py`.
4. The deployment must run `python run_pipeline.py` once through a build step or scheduled refresh workflow. Do not work around a failed API fetch by uploading course data.
