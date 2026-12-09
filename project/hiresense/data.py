"""Dataset paths and cached loaders (pickle cache under dataset/cache/)."""

from __future__ import annotations

import pickle
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SYNTHETIC_DIR = ROOT / "dataset" / "synthetic"
SYNTHETIC_JSONL = SYNTHETIC_DIR / "candidates.jsonl"
KAGGLE_DIR = ROOT / "dataset" / "resumes"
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


def synthetic_pool():
    from hiresense.adapters import synthetic
    return _cached("synthetic_100k", lambda: synthetic.load(SYNTHETIC_JSONL))


def kaggle_pool():
    from hiresense.adapters import kaggle_structured
    return _cached("kaggle_dedup", lambda: kaggle_structured.load(KAGGLE_DIR))
