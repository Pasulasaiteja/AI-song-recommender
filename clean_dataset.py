import os
import pandas as pd

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
INPUT_FILE = os.path.join(BASE_DIR, "dataset.csv")
OUTPUT_FILE = os.path.join(BASE_DIR, "dataset_cleaned.csv")

print("Loading dataset...")
df = pd.read_csv(INPUT_FILE)
print(f"  Original shape: {df.shape[0]:,} rows x {df.shape[1]} columns")

# 1. Drop useless columns
COLUMNS_TO_DROP = ["Unnamed: 0", "duration_ms", "explicit", "key", "mode", "time_signature"]
existing_to_drop = [c for c in COLUMNS_TO_DROP if c in df.columns]
df.drop(columns=existing_to_drop, inplace=True)
print(f"  Dropped columns: {existing_to_drop}")

# 2. Drop null rows (artists / album_name / track_name)
before = len(df)
df.dropna(subset=["artists", "album_name", "track_name"], inplace=True)
dropped_nulls = before - len(df)
print(f"  Null rows removed: {dropped_nulls}")

# 3. Remove duplicate songs (same track_id, keep first occurrence)
before = len(df)
df.drop_duplicates(subset=["track_id"], keep="first", inplace=True)
dropped_dups = before - len(df)
print(f"  Duplicate rows removed: {dropped_dups:,}")

# 4. Final columns check
print(f"  Final columns ({len(df.columns)}): {list(df.columns)}")

# 5. Save
df.to_csv(OUTPUT_FILE, index=False)
print(f"\nDone! Cleaned dataset saved -> {OUTPUT_FILE}")
print(f"Final shape: {df.shape[0]:,} rows x {df.shape[1]} columns")
