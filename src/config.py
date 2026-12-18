from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data"
PROCESSED_DIR = DATA_DIR / "processed"

START_YEAR = 2015
END_YEAR = 2024
KEY_YEARS = (2019, 2021, 2024)
RANDOM_STATE = 42
WDI_BASE_URL = "https://api.worldbank.org/v2"

# direction = 1 means a larger value contributes positively to the recovery index.
INDICATORS = {
    "gdp_growth": {"code": "NY.GDP.MKTP.KD.ZG", "label": "GDP growth (annual %)", "direction": 1},
    "inflation": {"code": "FP.CPI.TOTL.ZG", "label": "Inflation, consumer prices (annual %)", "direction": -1},
    "unemployment": {"code": "SL.UEM.TOTL.ZS", "label": "Unemployment, total (% of total labor force)", "direction": -1},
    "trade_openness": {"code": "NE.TRD.GNFS.ZS", "label": "Trade (% of GDP)", "direction": 1},
    "manufacturing_share": {"code": "NV.IND.MANF.ZS", "label": "Manufacturing, value added (% of GDP)", "direction": 1},
    "life_expectancy": {"code": "SP.DYN.LE00.IN", "label": "Life expectancy at birth, total (years)", "direction": 1},
}

FEATURE_COLUMNS = list(INDICATORS)
COUNTRY_COLUMNS = ["country_code", "country_name", "year"]
