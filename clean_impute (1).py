"""
clean and impute final merged dataset
Steps:
  1. Drop null player rows
  2. Drop players with no load data (100% missing)
  3. Drop players with >70% missing wellness/RPE
  4. Player median imputation for remaining missing values
  5. Outlier filtering on GPS features
Output: final-clean.csv
"""

import pandas as pd
import numpy as np

#config
INPUT_CSV  = r"D:\10033832\final-full-merged.csv"
OUTPUT_CSV = r"D:\10033832\final-clean-v2.csv"

WELLNESS_COLS = ['fatigue', 'mood', 'readiness', 'sleep_duration',
                 'sleep_quality', 'soreness', 'stress']
RPE_COLS      = ['rpe', 'srpe', 'duration_subj']
LOAD_COLS     = ['acwr', 'atl', 'ctl28', 'ctl42', 'daily_load',
                 'monotony', 'strain', 'weekly_load']
IMPUTE_COLS   = WELLNESS_COLS + RPE_COLS

MISSING_THRESHOLD = 0.70


df = pd.read_csv(INPUT_CSV)
df['session_date'] = pd.to_datetime(df['session_date'])
print(f"Starting shape: {df.shape}")

#step 1: drop null player rows
before = len(df)
df = df.dropna(subset=['player'])
print(f"Step 1 — Drop null players: {before} → {len(df)} rows")

#step 2: Drop players with no load data
load_missing    = df.groupby('player')['acwr'].apply(lambda x: x.isna().mean())
no_load_players = load_missing[load_missing == 1.0].index
df = df[~df['player'].isin(no_load_players)]
print(f"Step 2 — Drop {len(no_load_players)} untracked players: {len(df)} rows | "
      f"{df.player.nunique()} players")

#step 3: drop players with >70% missing wellness/RPE 
missing_pct  = df.groupby('player')[IMPUTE_COLS].apply(lambda x: x.isna().mean().mean())
high_missing = missing_pct[missing_pct > MISSING_THRESHOLD].index
df = df[~df['player'].isin(high_missing)]
print(f"Step 3 — Drop {len(high_missing)} high-missing players: {len(df)} rows | "
      f"{df.player.nunique()} players")
print(f"  Dropped: {list(high_missing)}")

#step 4: player median imputation
before_missing = df[IMPUTE_COLS].isna().sum().sum()
for col in IMPUTE_COLS:
    df[col] = df.groupby('player')[col].transform(lambda x: x.fillna(x.median()))
after_missing = df[IMPUTE_COLS].isna().sum().sum()
print(f"Step 4 — Imputed {before_missing - after_missing} values | "
      f"Remaining NaN: {after_missing}")

#step 5: outlier filtering on GPS features
before = len(df)
df = df[
    (df['max_speed_ms']     < 12) &
    (df['total_distance_m'] < 15000) &
    (df['sprint_pct']       < 20)
]
print(f"Step 5 — Outlier filter: {before} → {len(df)} rows "
      f"(removed {before - len(df)})")

#final summary
print(f"\nFinal shape:  {df.shape}")
print(f"Players:      {df.player.nunique()}")
print(f"Date range:   {df.session_date.min().date()} to {df.session_date.max().date()}")
print(f"\nMissing per column:")
missing = df.isna().sum()
print(missing[missing > 0].to_string() if missing.any() else "None")

df = df.sort_values(['player', 'session_date']).reset_index(drop=True)
df.to_csv(OUTPUT_CSV, index=False)
print(f"\nSaved: {OUTPUT_CSV}")
