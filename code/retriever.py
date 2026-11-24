"""
retriever.py — Lightweight in-memory TF-IDF retrieval over the support corpus.

Architecture (thermal-safe, no neural models):
  1. Load and chunk the markdown corpus in data/ (corpus_loader.py);
     fall back to the curated knowledge_base.py if data/ is missing
  2. Build a TF-IDF sparse matrix in memory (a few seconds)
  3. Retrieve: Query → TF-IDF vector → cosine similarity → domain boost → top-k
"""
import logging
import re
from typing import List, Dict, Any, Optional

from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS, TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from config import (
    TOP_K_RETRIEVAL,
    DOMAIN_SCORE_BONUS, DOMAIN_UNKNOWN, MIN_RELEVANCE_SCORE, MAX_CHUNKS_PER_FILE,
)
from corpus_loader import load_corpus
from knowledge_base import KNOWLEDGE_BASE

logger = logging.getLogger(__name__)


_TOKEN_RE = re.compile(r"[a-z0-9]+")
_SUFFIXES = ("ations", "ation", "ings", "ing", "ed", "es", "s")


def _stem(tok: str) -> str:
    """Very light suffix stripping so 'removing'/'removed'/'removes' match 'remove'."""
    for suf in _SUFFIXES:
        if tok.endswith(suf) and len(tok) - len(suf) >= 4:
            tok = tok[: -len(suf)]
            break
    return tok[:-1] if tok.endswith("e") and len(tok) > 4 else tok


# Everyday wording -> the terms the help articles actually use. Applied to
# queries only, so the index itself is unchanged.
QUERY_SYNONYMS = {
    "employee": "user team member",
    "employees": "users team members",
    "colleague": "user team member",
    "teammate": "user team member",
    "staff": "user team member",
    "interviewer": "user team member",
    "hiring account": "team account",
    "leaves": "remove user",
    "left": "remove user",
}


def expand_query(query: str) -> str:
    """Append article-style synonyms for everyday words found in the query."""
    low = query.lower()
    extra = [
        words for key, words in QUERY_SYNONYMS.items()
        if re.search(r"(?<!\w)" + re.escape(key) + r"(?!\w)", low)
    ]
    return f"{query} {' '.join(extra)}" if extra else query


def analyze(text: str) -> List[str]:
    """Lowercase, tokenize, drop stop words, stem; add bigrams of the stemmed tokens."""
    toks = [_stem(t) for t in _TOKEN_RE.findall(text.lower()) if t not in ENGLISH_STOP_WORDS]
    return toks + [f"{a} {b}" for a, b in zip(toks, toks[1:])]


class CorpusRetriever:
    """
    In-memory TF-IDF retriever backed by a curated knowledge base.
    No file I/O, no neural models, no thermal issues.
    """

    def __init__(self):
        self.vectorizer: Optional[TfidfVectorizer] = None
        self.tfidf_matrix = None
        self.metadata: List[Dict[str, Any]] = []

    def build_index(self):
        """Build TF-IDF index from the hardcoded knowledge base — instant."""
        self.metadata = load_corpus()
        if not self.metadata:
            logger.warning("Corpus in data/ not found or empty — falling back to curated knowledge base")
            self.metadata = KNOWLEDGE_BASE

        texts = [c["text"] for c in self.metadata]
        logger.info(f"Building TF-IDF index over {len(texts)} chunks...")

        self.vectorizer = TfidfVectorizer(
            analyzer=analyze,
            max_features=100000,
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
        query_vec = self.vectorizer.transform([expand_query(query)])

        # Compute cosine similarity against all documents
        similarities = cosine_similarity(query_vec, self.tfidf_matrix).flatten()

        # Apply the domain bonus to every chunk BEFORE selecting top-k, so a
        # matching-domain chunk is never dropped by a pre-bonus cutoff.
        results = []
        for idx, raw in enumerate(similarities):
            raw = float(raw)
            # Drop chunks that aren't genuinely relevant (judged on the raw
            # score, so the domain bonus can't promote irrelevant text).
            if raw < MIN_RELEVANCE_SCORE:
                continue
            chunk = dict(self.metadata[idx])  # copy
            chunk["score"] = raw
            if domain and chunk.get("domain") == domain:
                chunk["score"] += DOMAIN_SCORE_BONUS
            results.append(chunk)

        results.sort(key=lambda x: x["score"], reverse=True)

        # Limit chunks per source article so one long page can't fill every slot
        selected, per_file = [], {}
        for chunk in results:
            src = chunk.get("source_file", "")
            if per_file.get(src, 0) >= MAX_CHUNKS_PER_FILE:
                continue
            per_file[src] = per_file.get(src, 0) + 1
            selected.append(chunk)
            if len(selected) == top_k:
                break
        return selected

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
