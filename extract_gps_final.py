import pandas as pd
import numpy as np
from pathlib import Path
from datetime import datetime

#config
BASE_FOLDERS = [
    r"D:\10033832\objective-TeamA-2020",
    r"D:\10033832\objective-TeamA-2021",
    r"D:\10033832\objective-TeamB-2020",
    r"D:\10033832\objective-TeamB-2021"
]
OUTPUT_CSV  = r"D:\10033832\final.csv"
COLS_NEEDED = ['player_name', 'lat', 'lon', 'time', 'speed', 'accl_x', 'accl_y', 'accl_z',
               'gyro_x', 'gyro_y', 'gyro_z']



def haversine(lat1, lon1, lat2, lon2):
    R = 6371000
    lat1, lon1, lat2, lon2 = map(np.radians, [lat1, lon1, lat2, lon2])
    dlat, dlon = lat2 - lat1, lon2 - lon1
    a = np.sin(dlat/2)**2 + np.cos(lat1) * np.cos(lat2) * np.sin(dlon/2)**2
    return R * 2 * np.arctan2(np.sqrt(a), np.sqrt(1 - a))


def extract_kpis(df):
    first_active = df[df['speed'] > 0].index.min()
    if pd.isna(first_active):
        return None

    session_df = df.loc[first_active:].copy()

    if len(session_df) < 100:
        return None

    total_secs = (session_df['time_dt'].max() - session_df['time_dt'].min()).total_seconds()

    #distance via Haversine 
    lat  = session_df['lat'].values
    lon  = session_df['lon'].values
    dist = np.zeros(len(session_df))
    dist[1:] = haversine(lat[:-1], lon[:-1], lat[1:], lon[1:])
    dist[dist > 50] = 0
    total_distance_m = dist.sum()

    session_df['accel_mag'] = np.sqrt(
        session_df['accl_x']**2 + session_df['accl_y']**2 + session_df['accl_z']**2
    )
    session_df['gyro_mag'] = np.sqrt(
        session_df['gyro_x']**2 + session_df['gyro_y']**2 + session_df['gyro_z']**2
    )

    n      = len(session_df)
    active = session_df[session_df['speed'] > 0]

    return {
        'session_duration_min': total_secs / 60,
        'total_distance_m':     round(total_distance_m, 1),
        'stationary_pct':       len(session_df[session_df['speed'] == 0]) / n * 100,
        'max_speed_ms':         active['speed'].max()  if len(active) > 0 else 0,
        'avg_speed_ms':         active['speed'].mean() if len(active) > 0 else 0,
        'high_intensity_pct':   len(session_df[session_df['speed'] > 4]) / n * 100,
        'sprint_pct':           len(session_df[session_df['speed'] > 5]) / n * 100,
        'avg_accel_magnitude':  session_df['accel_mag'].mean(),
        'max_accel_magnitude':  session_df['accel_mag'].max(),
        'avg_gyro_magnitude':   session_df['gyro_mag'].mean(),
        'max_gyro_magnitude':   session_df['gyro_mag'].max(),
    }


def process_date_dir(date_dir, session_date):
    player_dfs = {}
    for pf in date_dir.glob('*.parquet'):
        try:
            df = pd.read_parquet(pf, columns=COLS_NEEDED)
            df['time_dt'] = pd.to_timedelta(df['time'].astype(str))
            player = df['player_name'].iloc[0]
            player_dfs[player] = df.sort_values('time_dt').reset_index(drop=True)
        except Exception:
            continue

    if not player_dfs:
        return []

    print(f"  {date_dir.name} | {len(player_dfs)} players")

    results = []
    for player, df in player_dfs.items():
        kpis = extract_kpis(df)
        if kpis:
            kpis['player']       = player
            kpis['session_date'] = session_date
            results.append(kpis)
    return results


if __name__ == "__main__":
    all_kpis       = []
    total_sessions = 0

    for folder in BASE_FOLDERS:
        folder_path = Path(folder)
        if not folder_path.exists():
            print(f"Folder not found: {folder}")
            continue

        print(f"\nProcessing {folder}...")
        for year_dir in sorted(folder_path.iterdir()):
            if not year_dir.is_dir(): continue
            for month_dir in sorted(year_dir.iterdir()):
                if not month_dir.is_dir(): continue
                for date_dir in sorted(month_dir.iterdir()):
                    if not date_dir.is_dir(): continue
                    try:
                        session_date = datetime.strptime(date_dir.name, '%Y-%m-%d')
                    except ValueError:
                        continue

                    rows = process_date_dir(date_dir, session_date)
                    if rows:
                        all_kpis.extend(rows)
                        total_sessions += 1

    df = pd.DataFrame(all_kpis)
    df.to_csv(OUTPUT_CSV, index=False)
    print(f"\nDone.")
    print(f"Sessions processed: {total_sessions}")
    print(f"Total rows:         {len(df)}")
    print(f"Players:            {df['player'].nunique()}")
    print(f"Dates:              {df['session_date'].nunique()}")
    print(f"Avg session duration: {df['session_duration_min'].mean():.1f} min")
    print(f"Output:             {OUTPUT_CSV}")
''