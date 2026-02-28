import sys
import pandas as pd
import numpy as np
from sklearn.preprocessing import MinMaxScaler
from sklearn.metrics.pairwise import cosine_similarity
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Optional

from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
import os

# ─────────────────────────────────────────
# 1. LOAD & PREPARE DATA (runs once on startup)
# ─────────────────────────────────────────
# Use relative paths so it works on any machine
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_PATH = os.path.join(BASE_DIR, "dataset_cleaned.csv")

print("[api] Loading dataset...")
df = pd.read_csv(DATA_PATH)
print(f"[api] Loaded {len(df):,} songs.")

FEATURE_COLS = [
    "danceability", "energy", "loudness", "speechiness",
    "acousticness", "instrumentalness", "liveness",
    "valence", "tempo", "popularity"
]

scaler = MinMaxScaler()
df_scaled = df.copy()
df_scaled[FEATURE_COLS] = scaler.fit_transform(df[FEATURE_COLS])
feature_matrix = df_scaled[FEATURE_COLS].values
print("[api] Feature matrix ready.")

# ─────────────────────────────────────────
# 2. FASTAPI APP
# ─────────────────────────────────────────
app = FastAPI(title="Music Recommender API", version="1.0")

# Allow the frontend (any origin) to call this API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─────────────────────────────────────────
# 3. REQUEST MODELS
# ─────────────────────────────────────────
class SongRequest(BaseModel):
    song_name:   str
    artist_name: Optional[str] = None
    n:           int = Field(default=10, ge=1, le=50)

class VibeRequest(BaseModel):
    genre:            Optional[str] = None
    danceability:     float = Field(default=0.5, ge=0.0, le=1.0)
    energy:           float = Field(default=0.5, ge=0.0, le=1.0)
    tempo:            float = Field(default=0.5, ge=0.0, le=1.0)
    instrumentalness: float = Field(default=0.0, ge=0.0, le=1.0)
    n:                int   = Field(default=10,  ge=1,   le=50)

# ─────────────────────────────────────────
# 4. STATIC FILES & UI
# ─────────────────────────────────────────
# Serve index.html at the root
@app.get("/", include_in_schema=False)
async def serve_ui():
    return FileResponse(os.path.join(BASE_DIR, "index.html"))

# Mount the directory to serve style.css and app.js
app.mount("/", StaticFiles(directory=BASE_DIR), name="static")

# ─────────────────────────────────────────
# 5. GET ALL GENRES
# ─────────────────────────────────────────
@app.get("/genres")
def get_genres():
    genres = sorted(df["track_genre"].unique().tolist())
    return {"genres": genres}

# ─────────────────────────────────────────
# 6. ENDPOINT — Recommend by Song Name
# ─────────────────────────────────────────
@app.post("/recommend/by-song")
def recommend_by_song(req: SongRequest):
    mask = df["track_name"].str.lower() == req.song_name.lower()
    if req.artist_name:
        mask &= df["artists"].str.lower().str.contains(req.artist_name.lower(), na=False)

    matches = df[mask]
    if matches.empty:
        return {"error": f"Song '{req.song_name}' not found in dataset."}

    song_idx     = matches.index[0]
    song_vector  = feature_matrix[song_idx].reshape(1, -1)
    similarities = cosine_similarity(song_vector, feature_matrix)[0]

    similar_indices = np.argsort(similarities)[::-1]
    similar_indices = [i for i in similar_indices if i != song_idx][: req.n]

    results = []
    for idx in similar_indices:
        track = df.iloc[idx]
        results.append({
            "track_name"  : track["track_name"],
            "artists"     : track["artists"],
            "album_name"  : track["album_name"],
            "track_genre" : track["track_genre"],
            "popularity"  : int(track["popularity"]),
            "similarity"  : round(float(similarities[idx]), 4),
        })

    return {
        "based_on": {
            "track_name": df.iloc[song_idx]["track_name"],
            "artists"   : df.iloc[song_idx]["artists"],
            "genre"     : df.iloc[song_idx]["track_genre"],
        },
        "recommendations": results,
    }

# ─────────────────────────────────────────
# 7. ENDPOINT — Recommend by Vibe
# ─────────────────────────────────────────
@app.post("/recommend/by-vibe")
def recommend_by_vibe(req: VibeRequest):
    medians = df_scaled[FEATURE_COLS].median()
    target  = medians.copy()
    target["danceability"]     = req.danceability
    target["energy"]           = req.energy
    target["tempo"]            = req.tempo
    target["instrumentalness"] = req.instrumentalness

    target_vector = np.array(target[FEATURE_COLS]).reshape(1, -1)

    if req.genre:
        pool         = df_scaled[df["track_genre"].str.lower() == req.genre.lower()]
        pool_matrix  = pool[FEATURE_COLS].values
        pool_indices = pool.index.tolist()
    else:
        pool         = df_scaled
        pool_matrix  = feature_matrix
        pool_indices = list(range(len(df)))

    if len(pool_indices) == 0:
        return {"error": f"No songs found for genre '{req.genre}'."}

    similarities = cosine_similarity(target_vector, pool_matrix)[0]
    top_n        = np.argsort(similarities)[::-1][: req.n]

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
            "similarity"  : round(float(similarities[rank_idx]), 4),
        })

    return {"recommendations": results}
