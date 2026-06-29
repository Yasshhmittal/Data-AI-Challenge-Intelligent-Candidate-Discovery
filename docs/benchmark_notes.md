# Benchmark notes — semantic_similarity.py

Measured on the sandbox dev machine: 1 vCPU, ~3.9GB RAM (well below the
target 16GB/CPU-only grading environment, so these numbers are a
conservative upper bound, not an optimistic one).

## TF-IDF + SVD parameter sweep (full 100K candidate corpus)

| max_features | ngram_range | n_components | tfidf fit (s) | svd fit (s) | total (s) | golden sim | trap sim |
|---|---|---|---|---|---|---|---|
| 20000 | (1,2) | 100 | 26.8 | 22.5 | 60.8 (incl. text build) | 0.94-0.95 | 0.57 |
| 5000  | (1,2) | 50  | 27.5 | 11.3 | 38.7 | 0.93-0.94 | 0.64 |
| 8000  | (1,2) | 64  | 29.9 | 14.9 | 44.8 | 0.95-0.96 | 0.57 |
| 10000 | (1,2) | 80  | 28.1 | 18.2 | 46.4 | 0.95 | 0.57 |
| **8000** | **(1,1)** | **64** | **17.4** | **7.2** | **24.6** | **0.91-0.92** | **0.57** |

**Decision:** unigrams-only (ngram_range=(1,1)), max_features=8000,
n_components=64. Bigrams roughly doubled fit time for negligible gain in
golden-vs-trap separation (the thing that actually matters for ranking
quality). This is the configuration shipped in semantic_similarity.py.

"golden sim" / "trap sim" = average cosine similarity (rescaled to [0,1])
between the JD and two reference groups found during data exploration:
- golden: 8 candidates with senior AI/ML titles at strong companies, using
  paraphrased (non-buzzword) skill language - see docs/data_exploration_notes.md
- trap: candidates with non-technical titles (Operations Manager, Graphic
  Designer) padded with 5+ literal AI buzzwords in their skills list

## End-to-end pipeline timing (full 100K candidates, this sandbox's 1 CPU core)

- Load + parse candidates.jsonl: ~12-18s
- Build semantic similarity index (TF-IDF/SVD fit + score all 100K): ~25s
- (Other scoring modules: title/skills/career/behavioral/consistency are
  all <5s combined for 100K rows - see their individual module docstrings)

Total expected ranking runtime: well under the 5-minute (300s) budget, with
substantial headroom even on a single core. A 16GB/CPU-only grading machine
with more cores available should comfortably clear this with margin to
spare, including the sentence-transformers upgrade path if available.

## Peak memory (full 100K candidates, end-to-end `rank.py` run)

Measured via `resource.getrusage(RUSAGE_SELF).ru_maxrss` wrapping the full
`rank.main()` call (load -> semantic index -> score -> rank -> write CSV):

**Peak RSS: 1,764 MB (~1.76GB)** - against a 16GB budget, and on a sandbox
with only ~3.9GB total RAM available in the first place.
