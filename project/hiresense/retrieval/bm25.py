"""Okapi BM25 over a sparse document-term matrix (fast enough for 100K docs on CPU)."""

from __future__ import annotations

import re
from collections import Counter

import numpy as np
from scipy import sparse

_TOKEN = re.compile(r"[a-z0-9][a-z0-9+#.\-]*[a-z0-9+#]|[a-z0-9]")
STOPWORDS = frozenset("""
a an the and or of to in on at for with by from as is are was were be been being it its this that these those
we you they i our your their my me us them he she his her will would can could should may might must do does did
have has had not no but if then than so such into over under about across after before during within without
per via etc also more most very just only any all some each other who whom which what when where why how
""".split())


def tokenize(text: str) -> list[str]:
    return [t for t in _TOKEN.findall(text.lower()) if t not in STOPWORDS and len(t) > 1]


class BM25Index:
    def __init__(self, docs: list[list[str]], k1: float = 1.2, b: float = 0.75):
        self.k1, self.b = k1, b
        self.vocab: dict[str, int] = {}
        rows, cols, vals = [], [], []
        for i, toks in enumerate(docs):
            for t, n in Counter(toks).items():
                j = self.vocab.setdefault(t, len(self.vocab))
                rows.append(i)
                cols.append(j)
                vals.append(n)
        n_docs = len(docs)
        tf = sparse.csr_matrix((np.array(vals, dtype=np.float32), (rows, cols)),
                               shape=(n_docs, len(self.vocab)))
        dl = np.asarray(tf.sum(axis=1)).ravel()
        avgdl = dl.mean() if n_docs else 1.0
        df = np.bincount(tf.indices, minlength=len(self.vocab))
        self.idf = np.log((n_docs - df + 0.5) / (df + 0.5) + 1.0).astype(np.float32)
        # pre-compute the saturated tf part: tf*(k1+1) / (tf + k1*(1-b+b*dl/avgdl))
        norm = (k1 * (1 - b + b * dl / avgdl)).astype(np.float32)
        tf = tf.tocoo()
        w = tf.data * (k1 + 1) / (tf.data + norm[tf.row])
        self.W = sparse.csc_matrix((w.astype(np.float32), (tf.row, tf.col)), shape=tf.shape)
        self.n_docs = n_docs

    def query_vector(self, query_tokens: list[str], weights: dict[str, float] | None = None) -> np.ndarray:
        q = np.zeros(len(self.vocab), dtype=np.float32)
        for t, n in Counter(query_tokens).items():
            j = self.vocab.get(t)
            if j is not None:
                q[j] += n * (weights.get(t, 1.0) if weights else 1.0)
        return q * self.idf

    def score(self, query_tokens: list[str], weights: dict[str, float] | None = None) -> np.ndarray:
        q = self.query_vector(query_tokens, weights)
        nz = np.nonzero(q)[0]
        if len(nz) == 0:
            return np.zeros(self.n_docs, dtype=np.float32)
        return np.asarray(self.W[:, nz] @ q[nz]).ravel()
