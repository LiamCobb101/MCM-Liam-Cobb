"""
Merge GPS daily KPIs with training load CSVs and session JSON (RPE/sRPE)
Output: final-load-merged.csv — one row per player per session date
"""

import json
import pandas as pd
from pathlib import Path

#config 
GPS_CSV      = r"D:\10033832\final.csv"
LOAD_DIR     = r"D:\10033832\subjective\subjective\training-load"
SESSION_JSON = r"D:\10033832\subjective\subjective\training-load\session.json"
OUTPUT_CSV   = r"D:\10033832\final-load-merged.csv"

LOAD_FILES = {
    "acwr":        "acwr.csv",
    "atl":         "atl.csv",
    "ctl28":       "ctl28.csv",
    "ctl42":       "ctl42.csv",
    "daily_load":  "daily_load.csv",
    "monotony":    "monotony.csv",
    "strain":      "strain.csv",
    "weekly_load": "weekly_load.csv",
}



def melt_load_csv(path, feature_name):
    df = pd.read_csv(path)
    date_col = df.columns[0]
    df[date_col] = pd.to_datetime(df[date_col], dayfirst=True)
    df = df.rename(columns={date_col: "session_date"})
    df = df.melt(id_vars="session_date", var_name="player", value_name=feature_name)
    return df


def load_session_json(path):
    with open(path) as f:
        s = json.load(f)
    records = []
    for player, sessions in s.items():
        for session in sessions:
            records.append({
                "player":        player,
                "session_date":  pd.to_datetime(session["date"], dayfirst=True),
                "rpe":           session.get("rpe"),
                "srpe":          session.get("srpe"),
                "duration_subj": session.get("duration"),
            })
    df = pd.DataFrame(records)
    #keep one entry per player-date in case of duplicates in JSON
    df = df.drop_duplicates(subset=["player", "session_date"], keep="first")
    return df


#load gps kpis
gps = pd.read_csv(GPS_CSV)
gps["session_date"] = pd.to_datetime(gps["session_date"])
print(f"GPS KPIs: {gps.shape}")

merged = gps.copy()

#melt and merge each load csv
for feature_name, filename in LOAD_FILES.items():
    path = Path(LOAD_DIR) / filename
    if not path.exists():
        print(f"  Missing: {path}")
        continue
    load_df = melt_load_csv(path, feature_name)
    merged = merged.merge(load_df, on=["player", "session_date"], how="left")
    print(f"  Merged {feature_name}: {merged.shape}")

#merge session JSON (RPE / sRPE)
session_df = load_session_json(SESSION_JSON)
merged = merged.merge(session_df, on=["player", "session_date"], how="left")
merged = merged.drop_duplicates(subset=["player", "session_date"], keep="first")
print(f"  Merged rpe/srpe: {merged.shape}")

#reorder colums
id_cols      = ["player", "session_date"]
gps_cols     = [c for c in gps.columns if c not in id_cols]
load_cols    = list(LOAD_FILES.keys())
session_cols = ["rpe", "srpe", "duration_subj"]

merged = merged[id_cols + gps_cols + load_cols + session_cols]
merged = merged.sort_values(["player", "session_date"]).reset_index(drop=True)

print(f"\nFinal shape:  {merged.shape}")
print(f"Players:      {merged.player.nunique()}")
print(f"Date range:   {merged.session_date.min().date()} to {merged.session_date.max().date()}")
print(f"Missing load: {merged[load_cols].isna().sum().to_dict()}")
print(f"Missing RPE:  {merged[session_cols].isna().sum().to_dict()}")

merged.to_csv(OUTPUT_CSV, index=False)
print(f"Saved: {OUTPUT_CSV}")
