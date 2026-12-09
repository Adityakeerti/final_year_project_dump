"""Dense encoder with a persistent unique-text cache.

Only unique strings are embedded (the synthetic pool has 100K candidates but only ~3.3K unique
summaries and 44 unique job descriptions), and embeddings are cached on disk per model, so
re-ranking for a new JD only needs to embed the JD's requirement sentences.
"""

from __future__ import annotations

import hashlib
import pickle
from pathlib import Path

import numpy as np

CACHE_DIR = Path(__file__).resolve().parent.parent.parent / "dataset" / "cache" / "dense"

# query/passage prefixes required by some model families
PREFIXES = {
    "intfloat/e5-small-v2": ("query: ", "passage: "),
    "intfloat/multilingual-e5-small": ("query: ", "passage: "),
    "BAAI/bge-small-en-v1.5": ("Represent this sentence for searching relevant passages: ", ""),
}


def _h(s: str) -> str:
    return hashlib.blake2b(s.encode(), digest_size=12).hexdigest()


class DenseEncoder:
    def __init__(self, model_name: str = "sentence-transformers/all-MiniLM-L6-v2", device: str = "cpu"):
        self.model_name = model_name
        self.device = device
        self._model = None
        self.q_prefix, self.p_prefix = PREFIXES.get(model_name, ("", ""))
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        self._path = CACHE_DIR / (model_name.replace("/", "__") + ".pkl")
        self._cache: dict[str, np.ndarray] = {}
        if self._path.exists():
            with open(self._path, "rb") as f:
                self._cache = pickle.load(f)
        self._dirty = False

    @property
    def model(self):
        if self._model is None:
            from sentence_transformers import SentenceTransformer
            self._model = SentenceTransformer(self.model_name, device=self.device)
        return self._model

    def encode(self, texts: list[str], kind: str = "passage", batch_size: int = 64) -> np.ndarray:
        prefix = self.q_prefix if kind == "query" else self.p_prefix
        keys = [_h(prefix + t) for t in texts]
        missing = sorted({(k, prefix + t) for k, t in zip(keys, texts) if k not in self._cache})
        if missing:
            vecs = self.model.encode([t for _, t in missing], batch_size=batch_size, normalize_embeddings=True,
                                     convert_to_numpy=True, show_progress_bar=len(missing) > 2000)
            for (k, _), v in zip(missing, vecs):
                self._cache[k] = v.astype(np.float16)
            self._dirty = True
        return np.stack([self._cache[k] for k in keys]).astype(np.float32) if keys else np.zeros((0, 1))

    def save(self):
        if self._dirty:
            tmp = self._path.with_suffix(".tmp")
            with open(tmp, "wb") as f:
                pickle.dump(self._cache, f, protocol=pickle.HIGHEST_PROTOCOL)
            tmp.replace(self._path)
            self._dirty = False
