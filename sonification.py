"""
Whale shark sighting sonification.
Sends normalized lat/lon as OSC messages, stepping day by day, 1 second per day.

Run from the folder containing the three cluster CSVs:
    python sonification.py

Expected files in the same directory as this script:
    cluster_1_whaleshark_with_clusters.csv
    cluster_2_whaleshark_with_clusters.csv
    cluster_3_whaleshark_with_clusters.csv

Each CSV must have columns: time, latitude, longitude
Dates should be in M/D/YYYY format (e.g. 4/13/2001).

OSC output per row:
    /shark/1/x  <longitude normalized -1 to +1>
    /shark/1/y  <latitude normalized -1 to +1>
    /shark/2/x  ...
    etc.

Install dependencies: pip install -r requirements.txt
"""

import sys
import subprocess
from pathlib import Path

# Install dependencies from requirements.txt before importing them
requirements = Path(__file__).parent / "requirements.txt"
subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", str(requirements), "-q"])

import time
import pandas as pd
from pythonosc import udp_client

# --- OSC config ---
OSC_IP   = "127.0.0.1"
OSC_PORT = 57120          # change to match your receiver (SuperCollider=57120, Max/MSP=default varies)

STEP_SECONDS = 1.0 / 6.0  # time per day

SCRIPT_DIR = Path(__file__).parent
FILENAMES = [
    SCRIPT_DIR / "cluster_1_whaleshark_with_clusters.csv",
    SCRIPT_DIR / "cluster_2_whaleshark_with_clusters.csv",
    SCRIPT_DIR / "cluster_3_whaleshark_with_clusters.csv",
]


def load_csv(filepath):
    df = pd.read_csv(filepath, usecols=lambda c: c in ['time', 'latitude', 'longitude'])
    df['time'] = pd.to_datetime(df['time'], format='mixed', dayfirst=False)
    df['date'] = df['time'].dt.normalize()
    df = df.dropna(subset=['latitude', 'longitude'])
    return df


def normalize(series, global_min, global_max):
    """Scale values to -1..+1 using global min/max."""
    if global_max == global_min:
        return series * 0.0
    return 2.0 * (series - global_min) / (global_max - global_min) - 1.0


def main():
    # Load all three datasets
    datasets = [load_csv(fp) for fp in FILENAMES]

    # Compute global lat/lon min/max across all three datasets
    all_lats = pd.concat([d['latitude'] for d in datasets])
    all_lons = pd.concat([d['longitude'] for d in datasets])
    lat_min, lat_max = all_lats.min(), all_lats.max()
    lon_min, lon_max = all_lons.min(), all_lons.max()

    print(f"Lat range:  [{lat_min:.4f}, {lat_max:.4f}]")
    print(f"Lon range:  [{lon_min:.4f}, {lon_max:.4f}]")

    # Normalize lat/lon in each dataset
    for i, df in enumerate(datasets):
        df['x'] = normalize(df['longitude'], lon_min, lon_max)
        df['y'] = normalize(df['latitude'],  lat_min, lat_max)

    # Build unified date range spanning all datasets
    all_dates = pd.concat([d['date'] for d in datasets])
    date_range = pd.date_range(all_dates.min(), all_dates.max(), freq='D')

    # Index each dataset by date for fast lookup
    indexed = [df.groupby('date') for df in datasets]

    # OSC client
    client = udp_client.SimpleUDPClient(OSC_IP, OSC_PORT)
    print(f"Sending OSC to {OSC_IP}:{OSC_PORT}")
    print(f"Date range: {date_range[0].date()} → {date_range[-1].date()} ({len(date_range)} days)")
    print("Starting in 2 seconds...")
    time.sleep(2)


    # Send first row of each cluster to /shark/(1|2|3)/(x|y)
    for i, df in enumerate(datasets):
        for _, row in df.iterrows():
            client.send_message(f"/shark/{i+1}/x", row['x'])
            client.send_message(f"/shark/{i+1}/y", row['y'])
            break  # send only the first row

    consecutive_empty = 0
    for date in date_range:
        has_sightings = any(date in groups.groups for groups in indexed)

        if not has_sightings:
            consecutive_empty += 1
            if consecutive_empty > 20:
                continue  # skip sleep, jump to next date
            time.sleep(STEP_SECONDS)
            continue

        consecutive_empty = 0
        for sheet_idx, groups in enumerate(indexed, start=1):
            # Calculate seconds until next sighting for this cluster
            sighting_dates = list(groups.groups.keys())
            future_dates = [d for d in sighting_dates if d > date]
            if future_dates:
                next_date = min(future_dates)
                days_until = (next_date - date).days
                seconds_until = days_until * STEP_SECONDS
                seconds_until = 20.0 if seconds_until > 20.0 else seconds_until
            else:
                seconds_until = -1.0  # no future sightings

            if date in groups.groups:
                rows = groups.get_group(date)
                df = datasets[sheet_idx - 1]
                for _, row in rows.iterrows():
                    next_idx = row.name + 1
                    if next_idx < len(df):
                        next_row = df.iloc[next_idx]
                        x = float(next_row['x'])
                        y = float(next_row['y'])
                        client.send_message(f"/shark/{sheet_idx}/x", x)
                        client.send_message(f"/shark/{sheet_idx}/y", y)
                        client.send_message(f"/shark/{sheet_idx}/next", 1000 * seconds_until)
                        print(f"{date.date()}  /shark/{sheet_idx}/x {x:+.4f}  /shark/{sheet_idx}/y {y:+.4f}  next {seconds_until:.1f}s")

        time.sleep(STEP_SECONDS)

    print("\nDone.")


if __name__ == "__main__":
    main()
