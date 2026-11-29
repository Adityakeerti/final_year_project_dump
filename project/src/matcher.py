"""
src/matcher.py - Hybrid Retrieval Matching (Semantic Dense Embedding + Lexical BM25).
"""

from __future__ import annotations
import math
import re
from typing import List
import numpy as np


class SemanticMatcher:
    """
    Computes dense semantic embeddings using all-MiniLM-L6-v2.
    Supports both sentence-transformers and direct HuggingFace transformers.
    """
    def __init__(self, model_name: str = "sentence-transformers/all-MiniLM-L6-v2"):
        self.model_name = model_name
        self._use_st = False

        try:
            from sentence_transformers import SentenceTransformer
            self.model = SentenceTransformer(self.model_name)
            self._use_st = True
        except ImportError:
            # Fallback to direct transformers + torch
            import torch
            from transformers import AutoTokenizer, AutoModel
            self.tokenizer = AutoTokenizer.from_pretrained(self.model_name)
            self.hf_model = AutoModel.from_pretrained(self.model_name)
            self.hf_model.eval()

    def encode(self, texts: List[str]) -> np.ndarray:
        """Encodes a list of texts into normalized embedding vectors (N, 384)."""
        if self._use_st:
            return self.model.encode(texts, normalize_embeddings=True, convert_to_numpy=True)

        import torch
        inputs = self.tokenizer(texts, padding=True, truncation=True, max_length=512, return_tensors="pt")
        with torch.no_grad():
            outputs = self.hf_model(**inputs)
            token_embeddings = outputs[0]
            mask = inputs["attention_mask"].unsqueeze(-1).expand(token_embeddings.size()).float()
            embeddings = torch.sum(token_embeddings * mask, 1) / torch.clamp(mask.sum(1), min=1e-9)
            embeddings = torch.nn.functional.normalize(embeddings, p=2, dim=1)
            return embeddings.cpu().numpy()

    def compute_similarity(self, jd_text: str, candidate_texts: List[str]) -> np.ndarray:
        """Returns cosine similarity array of shape (N,) clipped to [0, 1]."""
        jd_vec = self.encode([jd_text])[0]               # (D,)
        cand_vecs = self.encode(candidate_texts)          # (N, D)
        cos_sims = cand_vecs @ jd_vec                     # Dot product on unit vectors = cosine sim
        return np.clip(cos_sims, 0.0, 1.0).astype(np.float32)


class LexicalBM25Matcher:
    """
    BM25 Lexical Keyword Scorer to catch exact technical acronyms (e.g. Qdrant, Docker, PyTorch).
    """
    def __init__(self):
        self.stopwords = {
            "a", "an", "the", "and", "or", "in", "on", "at", "to", "for", "with",
            "is", "are", "was", "were", "of", "as", "by", "that", "this", "it"
        }

    def tokenize(self, text: str) -> List[str]:
        tokens = re.findall(r"\b[a-zA-Z0-9_\-\.]{2,}\b", text.lower())
        return [t for t in tokens if t not in self.stopwords]

    def score(self, jd_text: str, candidate_texts: List[str]) -> np.ndarray:
        query_tokens = self.tokenize(jd_text)
        corpus_tokens = [self.tokenize(t) for t in candidate_texts]

        try:
            from rank_bm25 import BM25Okapi
            bm25 = BM25Okapi(corpus_tokens)
            raw_scores = np.array(bm25.get_scores(query_tokens), dtype=np.float32)
        except ImportError:
            # Pure Python BM25 fallback
            raw_scores = self._pure_bm25(query_tokens, corpus_tokens)

        # Min-max normalization to [0, 1]
        max_s = np.max(raw_scores) if len(raw_scores) > 0 else 0
        min_s = np.min(raw_scores) if len(raw_scores) > 0 else 0
        if max_s > min_s:
            return ((raw_scores - min_s) / (max_s - min_s)).astype(np.float32)
        return np.zeros(len(candidate_texts), dtype=np.float32)

    def _pure_bm25(self, query: List[str], corpus: List[List[str]], k1: float = 1.5, b: float = 0.75) -> np.ndarray:
        N = len(corpus)
        avgdl = sum(len(doc) for doc in corpus) / max(N, 1)

        # Calculate IDF for query terms
        idf = {}
        for q in set(query):
            doc_count = sum(1 for doc in corpus if q in doc)
            idf[q] = math.log((N - doc_count + 0.5) / (doc_count + 0.5) + 1.0)

        scores = []
        for doc in corpus:
            doc_len = len(doc)
            doc_score = 0.0
            doc_term_freqs = {}
            for t in doc:
                doc_term_freqs[t] = doc_term_freqs.get(t, 0) + 1

            for q in query:
                if q in doc_term_freqs:
                    freq = doc_term_freqs[q]
                    denom = freq + k1 * (1 - b + b * (doc_len / max(avgdl, 1e-6)))
                    doc_score += idf.get(q, 0.0) * (freq * (k1 + 1)) / denom
            scores.append(doc_score)

        return np.array(scores, dtype=np.float32)
