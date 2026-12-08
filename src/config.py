"""Shared paths and analysis dates."""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
DB_PATH = ROOT / "data" / "analytics.db"
SQL_DIR = ROOT / "sql"
OUTPUT_DIR = ROOT / "output"

# Simulation window
SIGNUP_START = pd.Timestamp("2026-06-01")
SIGNUP_DAYS = 92                          # signups from 1 June to 31 August
DATA_END = pd.Timestamp("2026-10-31")     # last day with activity (inclusive)

# Churn model: features use data before CUTOFF, the label uses the 30 days after it
CHURN_CUTOFF = pd.Timestamp("2026-10-01")
CHURN_LOOKBACK_DAYS = 30
CHURN_LABEL_DAYS = 30
