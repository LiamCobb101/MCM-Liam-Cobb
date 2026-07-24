"""
Merge wellness CSVs onto GPS/load dataset with 1-day offset
Yesterday's GPS + load → today's wellness

Output: final-full-merged.csv
"""

import pandas as pd
from pathlib import Path

#config
LOAD_MERGED  = r"D:\10033832\final-load-merged.csv"
WELLNESS_DIR = r"D:\10033832\subjective\subjective\wellness"
OUTPUT_CSV   = r"D:\10033832\final-full-merged.csv"

WELLNESS_FILES = {
    "fatigue":       "fatigue.csv",
    "mood":          "mood.csv",
    "readiness":     "readiness.csv",
    "sleep_duration":"sleep_duration.csv",
    "sleep_quality": "sleep_quality.csv",
    "soreness":      "soreness.csv",
    "stress":        "stress.csv",
}


def melt_wellness_csv(path, feature_name):
    """
    Read wide-format wellness CSV, melt to long format, shift date back 1 day
    so wellness on day T is paired with session on day T-1.
    """
    df = pd.read_csv(path)
    date_col = df.columns[0]
    df[date_col] = pd.to_datetime(df[date_col], dayfirst=True)
    df = df.rename(columns={date_col: "wellness_date"})
    df = df.melt(id_vars="wellness_date", var_name="player", value_name=feature_name)

    #shift: wellness on day T → assign to session on day T-1
    df["session_date"] = df["wellness_date"] - pd.Timedelta(days=1)
    df = df.drop(columns="wellness_date")

    return df


#load merged GPS/load dataset
merged = pd.read_csv(LOAD_MERGED)
merged["session_date"] = pd.to_datetime(merged["session_date"])
print(f"GPS/load base: {merged.shape}")

#melt and merge each wellness file
for feature_name, filename in WELLNESS_FILES.items():
    path = Path(WELLNESS_DIR) / filename
    if not path.exists():
        print(f"  Missing: {path}")
        continue
    w_df = melt_wellness_csv(path, feature_name)
    merged = merged.merge(w_df, on=["player", "session_date"], how="left")
    print(f"  Merged {feature_name}: {merged.shape}")

wellness_cols = list(WELLNESS_FILES.keys())

merged = merged.sort_values(["player", "session_date"]).reset_index(drop=True)

print(f"\nFinal shape:     {merged.shape}")
print(f"Players:         {merged.player.nunique()}")
print(f"Date range:      {merged.session_date.min().date()} to {merged.session_date.max().date()}")
print(f"Missing wellness:{merged[wellness_cols].isna().sum().to_dict()}")

merged.to_csv(OUTPUT_CSV, index=False)
print(f"Saved: {OUTPUT_CSV}")
