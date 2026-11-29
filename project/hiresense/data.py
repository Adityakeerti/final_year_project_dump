"""Dataset paths and cached loaders (pickle cache under dataset/cache/)."""

from __future__ import annotations

import pickle
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REDROB_DIR = ROOT / "dataset" / "[PUB] India_runs_data_and_ai_challenge" / "India_runs_data_and_ai_challenge"
REDROB_JSONL = REDROB_DIR / "candidates.jsonl"
REDROB_SAMPLE = REDROB_DIR / "sample_candidates.json"
KAGGLE_DIR = ROOT / "dataset" / "extracted" / "dataset2"
CACHE = ROOT / "dataset" / "cache"


def _cached(name: str, build):
    CACHE.mkdir(parents=True, exist_ok=True)
    p = CACHE / f"{name}.pkl"
    if p.exists():
        with open(p, "rb") as f:
            return pickle.load(f)
    obj = build()
    with open(p, "wb") as f:
        pickle.dump(obj, f, protocol=pickle.HIGHEST_PROTOCOL)
    return obj


def redrob_pool():
    from hiresense.adapters import redrob
    return _cached("redrob_100k", lambda: redrob.load(REDROB_JSONL))


def kaggle_pool():
    from hiresense.adapters import kaggle_structured
    return _cached("kaggle_dedup", lambda: kaggle_structured.load(KAGGLE_DIR))
