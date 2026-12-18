"""Minimal World Bank WDI API client used by the reproducible pipeline."""

from __future__ import annotations

from datetime import datetime, timezone

import pandas as pd
import requests

from src.config import END_YEAR, INDICATORS, START_YEAR, WDI_BASE_URL


class WDIRequestError(RuntimeError):
    """Raised when the World Bank API returns an unusable response."""


def _get_json(url: str, params: dict[str, object]) -> list[object]:
    try:
        response = requests.get(url, params=params, timeout=60)
        response.raise_for_status()
        payload = response.json()
    except requests.RequestException as exc:
        raise WDIRequestError(f"World Bank API request failed: {exc}") from exc
    except ValueError as exc:
        raise WDIRequestError("World Bank API did not return JSON.") from exc

    if not isinstance(payload, list) or len(payload) < 2:
        raise WDIRequestError(f"Unexpected World Bank API response: {payload!r}")
    return payload


def fetch_real_countries() -> pd.DataFrame:
    """Return countries/economies with a World Bank region, excluding aggregates."""
    payload = _get_json(f"{WDI_BASE_URL}/country", {"format": "json", "per_page": 400})
    countries = []
    for record in payload[1] or []:
        region = record.get("region", {})
        if region.get("id") == "NA":
            continue
        countries.append(
            {
                "country_code": record.get("id"),
                "country_name": record.get("name"),
                "region": region.get("value"),
                "income_level": record.get("incomeLevel", {}).get("value"),
            }
        )
    result = pd.DataFrame(countries).dropna(subset=["country_code", "country_name"])
    if result.empty:
        raise WDIRequestError("No non-aggregate countries were returned by the API.")
    return result.drop_duplicates("country_code").sort_values("country_name").reset_index(drop=True)


def fetch_indicator(indicator_code: str, allowed_countries: set[str]) -> pd.DataFrame:
    """Download one indicator for every economy and retain only real countries."""
    payload = _get_json(
        f"{WDI_BASE_URL}/country/all/indicator/{indicator_code}",
        {"date": f"{START_YEAR}:{END_YEAR}", "format": "json", "per_page": 20000},
    )
    rows = []
    for record in payload[1] or []:
        code = record.get("countryiso3code")
        if code not in allowed_countries:
            continue
        value = record.get("value")
        rows.append(
            {
                "country_code": code,
                "country_name": record.get("country", {}).get("value"),
                "year": int(record["date"]),
                "value": value if value is not None else float("nan"),
            }
        )
    return pd.DataFrame(rows)


def fetch_wdi_panel() -> tuple[pd.DataFrame, dict[str, object]]:
    """Download the six WDI indicators and return a country-year wide panel."""
    countries = fetch_real_countries()
    frames = []
    for feature, metadata in INDICATORS.items():
        frame = fetch_indicator(metadata["code"], set(countries["country_code"]))
        frames.append(frame.rename(columns={"value": feature}))

    panel = frames[0]
    for frame in frames[1:]:
        panel = panel.merge(frame, on=["country_code", "country_name", "year"], how="outer")
    panel = panel.merge(countries, on=["country_code", "country_name"], how="left")
    metadata = {
        "source": "World Bank, World Development Indicators (WDI)",
        "license": "CC BY 4.0",
        "api_base_url": WDI_BASE_URL,
        "accessed_at_utc": datetime.now(timezone.utc).isoformat(),
        "year_range": [START_YEAR, END_YEAR],
        "indicator_codes": {feature: item["code"] for feature, item in INDICATORS.items()},
    }
    return panel.sort_values(["country_code", "year"]).reset_index(drop=True), metadata
