import sys
import pandas as pd
import numpy as np
from sklearn.preprocessing import MinMaxScaler
from sklearn.metrics.pairwise import cosine_similarity

# Force UTF-8 output so non-Latin characters in song/artist names don't crash on Windows
sys.stdout.reconfigure(encoding="utf-8")

import os
# ─────────────────────────────────────────
# 1. LOAD DATA
# ─────────────────────────────────────────
# Use relative path for portability
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_PATH = os.path.join(BASE_DIR, "dataset_cleaned.csv")
df = pd.read_csv(DATA_PATH)

# ─────────────────────────────────────────
# 2. DEFINE AUDIO FEATURE COLUMNS
# ─────────────────────────────────────────
FEATURE_COLS = [
    "danceability", "energy", "loudness", "speechiness",
    "acousticness", "instrumentalness", "liveness",
    "valence", "tempo", "popularity"
]

# ─────────────────────────────────────────
# 3. NORMALIZE FEATURES (scale to 0-1)
# ─────────────────────────────────────────
scaler = MinMaxScaler()
df_scaled = df.copy()
df_scaled[FEATURE_COLS] = scaler.fit_transform(df[FEATURE_COLS])
feature_matrix = df_scaled[FEATURE_COLS].values


# ─────────────────────────────────────────
# 4. MODE 1 — Recommend by Song Name
# ─────────────────────────────────────────
def get_recommendations(song_name: str, artist_name: str = None, n: int = 10):
    """Find songs similar to a given song using cosine similarity."""
    mask = df["track_name"].str.lower() == song_name.lower()
    if artist_name:
        mask &= df["artists"].str.lower().str.contains(artist_name.lower())

    matches = df[mask]
    if matches.empty:
        return {"error": f"Song '{song_name}' not found in dataset."}

    song_idx    = matches.index[0]
    song_vector = feature_matrix[song_idx].reshape(1, -1)
    similarities = cosine_similarity(song_vector, feature_matrix)[0]

    similar_indices = np.argsort(similarities)[::-1]
    similar_indices = [i for i in similar_indices if i != song_idx][:n]

    results = []
    for idx in similar_indices:
        track = df.iloc[idx]
        results.append({
            "track_name"  : track["track_name"],
            "artists"     : track["artists"],
            "album_name"  : track["album_name"],
            "track_genre" : track["track_genre"],
            "popularity"  : int(track["popularity"]),
            "similarity"  : round(float(similarities[idx]), 4)
        })

    return {
        "based_on": {
            "track_name": df.iloc[song_idx]["track_name"],
            "artists"   : df.iloc[song_idx]["artists"],
            "genre"     : df.iloc[song_idx]["track_genre"]
        },
        "recommendations": results
    }


# ─────────────────────────────────────────
# 5. MODE 2 — Recommend by Vibe / Features
# ─────────────────────────────────────────
def get_available_genres():
    return sorted(df["track_genre"].unique().tolist())

def prompt_0_to_1(label, default=0.5):
    """Ask user for a 0.0-1.0 value with a default."""
    while True:
        raw = input(f"  {label} (0.0 - 1.0, default {default}): ").strip()
        if raw == "":
            return default
        try:
            val = float(raw)
            if 0.0 <= val <= 1.0:
                return val
            print("  Please enter a value between 0.0 and 1.0")
        except ValueError:
            print("  Invalid input, try again.")

def get_recommendations_by_vibe(genre: str = None, danceability: float = 0.5,
                                 energy: float = 0.5, tempo_norm: float = 0.5,
                                 instrumentalness: float = 0.0, n: int = 10):
    """
    Find songs matching a custom audio vibe.
    All feature values should be 0.0 - 1.0 (already normalized scale).
    tempo_norm: 0=slow, 1=very fast
    """
    # Build a target feature vector (use dataset medians for unspecified features)
    medians = df_scaled[FEATURE_COLS].median()
    target  = medians.copy()

    target["danceability"]    = danceability
    target["energy"]          = energy
    target["tempo"]           = tempo_norm
    target["instrumentalness"] = instrumentalness

    target_vector = np.array(target[FEATURE_COLS]).reshape(1, -1)

    # Filter by genre if given
    if genre:
        pool = df_scaled[df["track_genre"].str.lower() == genre.lower()]
        pool_matrix = pool[FEATURE_COLS].values
        pool_indices = pool.index.tolist()
    else:
        pool        = df_scaled
        pool_matrix = feature_matrix
        pool_indices = list(range(len(df)))

    if len(pool_indices) == 0:
        return {"error": f"No songs found for genre '{genre}'."}

    similarities = cosine_similarity(target_vector, pool_matrix)[0]
    top_n        = np.argsort(similarities)[::-1][:n]

    results = []
    for rank_idx in top_n:
        real_idx = pool_indices[rank_idx]
        track    = df.iloc[real_idx]
        results.append({
            "track_name"  : track["track_name"],
            "artists"     : track["artists"],
            "album_name"  : track["album_name"],
            "track_genre" : track["track_genre"],
            "popularity"  : int(track["popularity"]),
            "similarity"  : round(float(similarities[rank_idx]), 4)
        })

    return {"recommendations": results}


# ─────────────────────────────────────────
# 6. HELPER — print results
# ─────────────────────────────────────────
def print_results(result):
    if "error" in result:
        print(f"\n  [!] {result['error']}")
        return
    if "based_on" in result:
        print(f"\nBased on : {result['based_on']['track_name']} by {result['based_on']['artists']}")
        print(f"Genre    : {result['based_on']['genre']}")
    print("-" * 62)
    for i, track in enumerate(result["recommendations"], 1):
        print(f"{i:>2}. {track['track_name']} - {track['artists']}")
        print(f"     Genre: {track['track_genre']} | Popularity: {track['popularity']} | Similarity: {track['similarity']}")
    print()


# ─────────────────────────────────────────
# 7. MAIN INTERACTIVE LOOP
# ─────────────────────────────────────────
if __name__ == "__main__":
    print("=" * 62)
    print("  Music Recommendation Engine")
    print("=" * 62)

    while True:
        print()
        print("  [1] Find songs similar to a song")
        print("  [2] Find songs by vibe (genre, energy, tempo, etc.)")
        print("  [q] Quit")
        print()
        choice = input("Choose an option: ").strip().lower()

        # ── MODE 1: by song name ──────────────────────────────────
        if choice == "1":
            song   = input("\nEnter song name                          : ").strip()
            artist = input("Enter artist name (or press Enter to skip): ").strip()
            try:
                n = int(input("How many recommendations? (default 10)    : ").strip() or 10)
            except ValueError:
                n = 10

            result = get_recommendations(song, artist if artist else None, n=n)
            print_results(result)

        # ── MODE 2: by vibe ──────────────────────────────────────
        elif choice == "2":
            genres = get_available_genres()
            print(f"\nAvailable genres ({len(genres)}):")
            for i in range(0, len(genres), 5):
                print("  " + "  |  ".join(genres[i:i+5]))

            genre = input("\nEnter genre (or press Enter for any genre): ").strip()
            print("\nSet your vibe (press Enter to use the default):")
            dance  = prompt_0_to_1("Danceability  (0=not danceable, 1=very danceable)", 0.5)
            energy = prompt_0_to_1("Energy        (0=calm, 1=intense)",                 0.5)
            tempo  = prompt_0_to_1("Tempo         (0=slow, 1=very fast)",               0.5)
            instr  = prompt_0_to_1("Instrumentalness (0=vocals, 1=no vocals)",          0.0)

            try:
                n = int(input("How many recommendations? (default 10): ").strip() or 10)
            except ValueError:
                n = 10

            result = get_recommendations_by_vibe(
                genre=genre if genre else None,
                danceability=dance,
                energy=energy,
                tempo_norm=tempo,
                instrumentalness=instr,
                n=n
            )
            print_results(result)

        elif choice in ("q", "quit", "exit"):
            print("\nGoodbye!")
            break
        else:
            print("  Invalid option, please enter 1, 2, or q.")

        again = input("Go again? (y/n): ").strip().lower()
        if again != "y":
            print("\nGoodbye!")
            break
