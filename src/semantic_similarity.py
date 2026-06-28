"""
semantic_similarity.py
=======================
Computes semantic similarity between each candidate's career narrative text
and the JD, to catch cases where a candidate's substance matches the JD
without sharing literal keywords - the exact case the JD itself calls out:

    "A Tier 5 candidate may not use the words 'RAG' or 'Pinecone' in their
    profile, but if their career history shows they built a recommendation
    system at a product company, they're a fit."

This is precisely the golden-pool pattern found during data exploration:
8 candidates whose skills use paraphrases ("Vector Representations", "Search
Backend", "Ranking Systems") instead of the literal buzzwords, but whose
career_history descriptions are dense with the actual substance the JD wants.
Pure keyword/family matching (skills_scoring.py) would under-credit these
candidates on vocabulary alone; semantic similarity on the full narrative
text closes that gap.

Two backends, selected automatically:
  1. TF-IDF + truncated SVD (LSA) over career narrative text - always
     available (scikit-learn only), zero network calls, deterministic,
     fast even at 100K rows. This is the default and the one validated
     against the compute budget.
  2. sentence-transformers (e.g. all-MiniLM-L6-v2), used ONLY if the
     package is already installed AND the model is already cached locally
     (no network fetch attempted at ranking time - that would violate the
     no-network constraint). This is a pure quality upgrade path for
     environments where it's available; the system is fully correct and
     spec-compliant without it.

Both backends produce a single cosine-similarity-based score in [0, 1] per
candidate against the JD text, with the same interface, so scoring.py
doesn't need to know which backend is active.
"""

from __future__ import annotations

import os
from dataclasses import dataclass

import numpy as np
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import normalize

from data_model import Candidate
from jd_profile import JD


def _candidate_narrative_text(candidate: Candidate) -> str:
    """Build the text blob we semantically compare against the JD.

    Weighted by repetition rather than fancy weighting machinery: career
    history descriptions (the load-bearing evidence) are included, the
    current title is repeated for emphasis (it's the single strongest
    signal), and summary is included once since it's lower-trust
    self-framing (see title_coherence.py for why).
    """
    parts = [candidate.current_title, candidate.current_title]  # double weight
    parts.append(candidate.headline)
    for entry in candidate.career_history:
        parts.append(entry.title)
        parts.append(entry.description)
    parts.append(candidate.summary)
    return " ".join(p for p in parts if p)


class _TfidfBackend:
    """Default backend: TF-IDF + truncated SVD (LSA) cosine similarity."""

    name = "tfidf_svd"

    def __init__(self, n_components: int = 64):
        # Tuned for the 5-minute compute budget: benchmarked on the full
        # 100K corpus (see docs/benchmark_notes.md). Bigrams (ngram_range
        # (1,2)) roughly doubled fit time for negligible separation gain
        # between golden-pool and trap candidates, so unigrams-only is the
        # better speed/quality tradeoff here. max_features=8000 and
        # n_components=64 were likewise chosen as the point past which
        # increasing them stopped improving golden-vs-trap separation.
        self.n_components = n_components
        self.vectorizer = TfidfVectorizer(
            max_features=8000,
            ngram_range=(1, 1),
            stop_words="english",
            sublinear_tf=True,
            min_df=2,
        )
        self.svd: TruncatedSVD | None = None
        self.jd_vector: np.ndarray | None = None

    def fit(self, corpus_texts: list[str]) -> None:
        # Fit on the JD text plus the full candidate corpus, so the
        # vocabulary and IDF weights reflect the actual document
        # collection being ranked (standard LSA practice) rather than a
        # vocabulary fit on the JD alone, which would be too narrow.
        all_texts = [JD.jd_semantic_text] + corpus_texts
        tfidf_matrix = self.vectorizer.fit_transform(all_texts)

        n_components = min(self.n_components, tfidf_matrix.shape[1] - 1, tfidf_matrix.shape[0] - 1)
        n_components = max(n_components, 2)
        self.svd = TruncatedSVD(n_components=n_components, random_state=42)
        reduced = self.svd.fit_transform(tfidf_matrix)
        reduced = normalize(reduced)

        self.jd_vector = reduced[0]
        self._corpus_vectors = reduced[1:]

    def corpus_similarities(self) -> np.ndarray:
        """Cosine similarity of every fitted corpus document against the JD.
        Since both are L2-normalized, cosine similarity is just the dot
        product - this is a single fast matrix-vector multiply over all
        100K candidates at once rather than 100K separate calls."""
        sims = self._corpus_vectors @ self.jd_vector
        # Cosine similarity from LSA can be negative; rescale to [0, 1].
        return np.clip((sims + 1.0) / 2.0, 0.0, 1.0)


class _SentenceTransformerBackend:
    """Optional upgrade backend. Only activates if sentence-transformers is
    importable AND a model can be loaded without any network access (i.e.
    it's already cached). If anything about this fails, scoring.py falls
    back to the TF-IDF backend automatically - this backend never causes a
    hard failure of the pipeline."""

    name = "sentence_transformers"

    def __init__(self, model_name: str = "all-MiniLM-L6-v2"):
        self.model_name = model_name
        self.model = None
        self.jd_vector = None
        self._corpus_vectors = None

    @staticmethod
    def is_available() -> bool:
        try:
            import sentence_transformers  # noqa: F401
        except ImportError:
            return False
        return True

    def fit(self, corpus_texts: list[str]) -> None:
        # HF_HUB_OFFLINE forces a hard failure instead of a silent network
        # call if the model isn't already cached - this is what keeps us
        # honest about the no-network-during-ranking constraint even with
        # this optional backend enabled.
        os.environ.setdefault("HF_HUB_OFFLINE", "1")
        os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")
        from sentence_transformers import SentenceTransformer

        self.model = SentenceTransformer(self.model_name)
        jd_emb = self.model.encode([JD.jd_semantic_text], normalize_embeddings=True)
        self.jd_vector = jd_emb[0]
        self._corpus_vectors = self.model.encode(
            corpus_texts, normalize_embeddings=True, batch_size=64, show_progress_bar=False
        )

    def corpus_similarities(self) -> np.ndarray:
        sims = self._corpus_vectors @ self.jd_vector
        return np.clip((sims + 1.0) / 2.0, 0.0, 1.0)


@dataclass(slots=True)
class SemanticSimilarityIndex:
    """Holds fitted similarity backend + the candidate_id -> score lookup."""

    backend_name: str
    scores_by_candidate_id: dict[str, float]

    def get(self, candidate_id: str) -> float:
        return self.scores_by_candidate_id.get(candidate_id, 0.0)


def build_semantic_index(
    candidates: list[Candidate],
    prefer_sentence_transformers: bool = True,
) -> SemanticSimilarityIndex:
    """Fit a semantic backend over the full candidate corpus and return an
    index of candidate_id -> JD-similarity score.

    Fitting once over the whole corpus (rather than per-candidate) is what
    keeps this fast: TF-IDF/SVD fit + transform on 100K short documents
    takes seconds, not minutes. See docs/benchmark_notes.md.
    """
    corpus_texts = [_candidate_narrative_text(c) for c in candidates]

    backend = None
    if prefer_sentence_transformers and _SentenceTransformerBackend.is_available():
        try:
            backend = _SentenceTransformerBackend()
            backend.fit(corpus_texts)
        except Exception:
            # Any failure (no cached model, offline env, OOM, etc.) - fall
            # back cleanly. We never want the optional upgrade path to be
            # able to break the ranker.
            backend = None

    if backend is None:
        backend = _TfidfBackend()
        backend.fit(corpus_texts)

    sims = backend.corpus_similarities()
    scores_by_id = {c.candidate_id: float(sims[i]) for i, c in enumerate(candidates)}

    return SemanticSimilarityIndex(backend_name=backend.name, scores_by_candidate_id=scores_by_id)
