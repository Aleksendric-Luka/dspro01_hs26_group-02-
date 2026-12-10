"""Project-wide constants: paths, time zone, study periods, sites and colours."""

from pathlib import Path

import pandas as pd

# ---------------------------------------------------------------------------
# Paths (derived from this file, so they work from any working directory)
# ---------------------------------------------------------------------------
ROOT = Path(__file__).resolve().parents[1]

DATA_DIR = ROOT / "data"
RAW_DIR = DATA_DIR / "raw data"
INTERIM_DIR = DATA_DIR / "interim"
PROCESSED_DIR = DATA_DIR / "processed data"
MERGED_DIR = DATA_DIR / "merged data"
PREDICTIONS_DIR = DATA_DIR / "predictions"
FIGURES_DIR = ROOT / "figures"

RAW_ENERGY_CSV = RAW_DIR / "energy-data_2021-2025.csv"
RAW_WEATHER_JSON = RAW_DIR / "weather-data_2021-2025.json"
WEATHER_SITES_CSV = INTERIM_DIR / "weather-sites_2021-2025.csv"
ENERGY_CSV = PROCESSED_DIR / "energy-data_2021-2025.csv"
WEATHER_CSV = PROCESSED_DIR / "weather-data_2021-2025.csv"
MERGED_CSV = MERGED_DIR / "energy-weather_2021-2025.csv"
LOAD_TIMING_CHECK_CSV = INTERIM_DIR / "load_timing_check.csv"

# ---------------------------------------------------------------------------
# Time
# ---------------------------------------------------------------------------
ZONE = "Europe/Zurich"
STUDY_START = pd.Timestamp("2021-01-01", tz=ZONE)
TEST_START = pd.Timestamp("2025-01-01", tz=ZONE)  # chronological hold-out: test year 2025
STUDY_END = pd.Timestamp("2026-01-01", tz=ZONE)   # exclusive

# Blocks in which the Energy-Charts load series runs one hour early (start inclusive,
# end exclusive). Found and corrected in 02_data_preparation_energy.
LOAD_SHIFT_BLOCKS = [
    (pd.Timestamp("2023-01-01", tz=ZONE), pd.Timestamp("2023-08-30", tz=ZONE)),
    (pd.Timestamp("2025-01-01", tz=ZONE), STUDY_END),
]

# ---------------------------------------------------------------------------
# Weather sites: coordinates as returned by Open-Meteo for the requested cities
# ---------------------------------------------------------------------------
SITES = {
    (47.34622, 8.543372): "Zurich",
    (47.557117, 7.549342): "Basel",
    (46.924427, 7.439222): "Bern",
    (46.22144, 6.172249): "Geneva",
    (46.22144, 7.320574): "Sion",
    (46.010544, 8.857143): "Lugano",
    (46.85413, 9.46602): "Chur",
}
SITE_NAMES = list(SITES.values())
WEATHER_COLUMNS = ["temperature_2m", "shortwave_radiation"]


def site_column(site: str) -> str:
    """Column name of a site's aligned shortwave radiation in the prepared data."""
    return f"shortwave_radiation_{site.lower()}"


SITE_RADIATION_COLUMNS = [site_column(s) for s in SITE_NAMES]

# ---------------------------------------------------------------------------
# Modelling
# ---------------------------------------------------------------------------
TARGET = "residual_load"
RANDOM_SEED = 42
RANDOM_TEST_SHARE = 0.20
CAPACITY_WINDOW_DAYS = 28   # look-back for the PV capacity proxy
FORECAST_DELAY_HOURS = 48   # information must be at least this old at forecast time
BASELINE_LAG_HOURS = 168    # same hour one week earlier

# Duck-curve windows (local hours, inclusive) and the season they are scored in
TROUGH_HOURS = (10, 16)
EVENING_HOURS = (17, 22)
DUCK_MONTHS = (4, 9)        # April to September

MODEL_LABELS = {
    "baseline": "Baseline · same hour last week",
    "A_no_proxy": "A0 · weather, no proxy",
    "A": "A1 · weather + proxy",
    "A_sites": "A2 · weather + proxy, 7 sites",
    "B_no_proxy": "B0 · weather + calendar, no proxy",
    "B": "B1 · weather + calendar + proxy",
    "B_recal": "B1+R · B1 + recalibration on recent errors",
}
SPLIT_LABELS = {
    "chronological": "Chronological hold-out (train 2021–2024, test 2025)",
    "random": "Random hold-out (80/20 of all hours)",
    "random_2025": "Random hold-out, test hours in 2025 only",
}

# ---------------------------------------------------------------------------
# One colour code for notebooks, report figures and the dashboard
# ---------------------------------------------------------------------------
COLORS = {
    # Checked with a colour-vision-deficiency validator: the three model hues that
    # share a chart (forecast, weather, no_proxy) stay distinguishable. Light hues
    # are below 3:1 contrast on white, so every chart also carries a legend or labels.
    "actual": "#2B2B2B",     # observed residual load
    "forecast": "#1F6FEB",   # main model (Experiment B)
    "weather": "#6FA8F2",    # Experiment A (weather only)
    "baseline": "#9A9A9A",   # previous-week baseline (drawn dashed)
    "no_proxy": "#D9822B",   # model without capacity proxy
    "solar": "#D4A106",      # solar generation / radiation (own panels only)
    "recalibrated": "#0E8A6B",  # B1 + recalibration (evaluation); validated against forecast and no_proxy
    "grid": "#E6E6E6",
}

# Colour and line style of every series, shared by matplotlib and plotly
SERIES_STYLE = {
    "actual": {"color": COLORS["actual"], "dash": "solid", "width": 2.4},
    "baseline": {"color": COLORS["baseline"], "dash": "dash", "width": 1.6},
    "A_no_proxy": {"color": COLORS["no_proxy"], "dash": "dot", "width": 1.8},
    "A": {"color": COLORS["weather"], "dash": "solid", "width": 2.0},
    "A_sites": {"color": COLORS["weather"], "dash": "dashdot", "width": 1.6},
    "B_no_proxy": {"color": COLORS["no_proxy"], "dash": "solid", "width": 1.8},
    "B": {"color": COLORS["forecast"], "dash": "solid", "width": 2.4},
    "B_recal": {"color": COLORS["recalibrated"], "dash": "solid", "width": 2.0},
}
