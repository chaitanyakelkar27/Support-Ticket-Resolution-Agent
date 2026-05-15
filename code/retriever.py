"""
retriever.py — Lightweight in-memory retrieval using hardcoded knowledge base.

Architecture (thermal-safe, zero file I/O):
  1. Load curated knowledge chunks from knowledge_base.py (instant)
  2. Build TF-IDF sparse matrix in memory (< 1 second, ~30 docs)
  3. Retrieve: Query → TF-IDF vector → cosine similarity → domain boost → top-k
"""
import logging
from typing import List, Dict, Any, Optional

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from config import (
    TOP_K_RETRIEVAL,
    DOMAIN_SCORE_BONUS, DOMAIN_UNKNOWN,
)
from knowledge_base import KNOWLEDGE_BASE

logger = logging.getLogger(__name__)


class CorpusRetriever:
    """
    In-memory TF-IDF retriever backed by a curated knowledge base.
    No file I/O, no neural models, no thermal issues.
    """

    def __init__(self):
        self.vectorizer: Optional[TfidfVectorizer] = None
        self.tfidf_matrix = None
        self.metadata: List[Dict[str, Any]] = []
        self.lightweight_mode: bool = False

    def build_or_load_index(self, force_rebuild: bool = False, lightweight: bool = False):
        """Build TF-IDF index from the hardcoded knowledge base — instant."""
        self.lightweight_mode = lightweight
        self.metadata = KNOWLEDGE_BASE

        texts = [c["text"] for c in self.metadata]
        logger.info(f"Building TF-IDF index over {len(texts)} curated knowledge chunks...")

        self.vectorizer = TfidfVectorizer(
            max_features=5000,
            stop_words="english",
            ngram_range=(1, 2),
            sublinear_tf=True,
        )
        self.tfidf_matrix = self.vectorizer.fit_transform(texts)

        logger.info(
            f"TF-IDF index ready: {self.tfidf_matrix.shape[0]} docs, "
            f"{self.tfidf_matrix.shape[1]} features"
        )

    def retrieve(
        self,
        query: str,
        domain: Optional[str] = None,
        top_k: int = TOP_K_RETRIEVAL,
    ) -> List[Dict[str, Any]]:
        """
        Retrieve the most relevant chunks for a query.

        Args:
            query:   The user's support issue text.
            domain:  If known, boost chunks from this domain.
            top_k:   Number of results to return.

        Returns:
            List of chunk dicts with added "score" field, sorted by relevance.
        """
        if self.tfidf_matrix is None or not self.metadata:
            raise RuntimeError("Index not loaded. Call build_or_load_index() first.")

        # Transform the query using the fitted vectorizer
        query_vec = self.vectorizer.transform([query])

        # Compute cosine similarity against all documents
        similarities = cosine_similarity(query_vec, self.tfidf_matrix).flatten()

        # Get top candidates (more than needed for re-ranking with domain boost)
        k_candidates = min(top_k * 4, len(self.metadata))
        top_indices = np.argsort(similarities)[-k_candidates:][::-1]

        results = []
        for idx in top_indices:
            score = float(similarities[idx])
            if score <= 0:
                continue
            chunk = dict(self.metadata[idx])  # copy
            chunk["score"] = score

            # Apply domain bonus for matching domain
            if domain and chunk.get("domain") == domain:
                chunk["score"] += DOMAIN_SCORE_BONUS

            results.append(chunk)

        # Re-rank by adjusted score and return top_k
        results.sort(key=lambda x: x["score"], reverse=True)
        return results[:top_k]

    def format_context(self, chunks: List[Dict[str, Any]]) -> str:
        """Format retrieved chunks into a readable context block for the LLM."""
        if not chunks:
            return "No relevant documentation found."

        parts = []
        for i, chunk in enumerate(chunks, 1):
            source = chunk.get("source_file", "unknown")
            domain = chunk.get("domain", "unknown")
            score = chunk.get("score", 0.0)
            parts.append(
                f"[Doc {i} | {domain} | {source} | relevance: {score:.3f}]\n{chunk['text']}"
            )
        return "\n\n---\n\n".join(parts)
