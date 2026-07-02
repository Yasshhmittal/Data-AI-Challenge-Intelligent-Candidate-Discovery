#!/usr/bin/env python3
"""
rank.py
=======
Single command that produces the top-100 ranked submission CSV from the
candidates.jsonl file, per submission_spec.md Section 10.3:

    python rank.py --candidates ./candidates.jsonl --out ./submission.csv

Pipeline:
  1. Load all candidates (streamed parse, ~15-20s for 100K rows).
  2. Build the semantic-similarity index once over the full corpus
     (TF-IDF/SVD by default; transparently upgrades to sentence-transformers
     if already installed+cached, falls back cleanly otherwise).
  3. Score every candidate (title/skills/career/behavioral/consistency +
     semantic -> combined final_score). This is independent per-candidate,
     so it's the most natural place to add multiprocessing if ever needed -
     in practice it's fast enough single-threaded that we didn't need to
     (see docs/benchmark_notes.md).
  4. Sort by final_score descending, take top 100.
  5. Assign ranks 1-100, format scores to 4 decimals, generate reasoning.
  6. Apply the spec's required tie-break: equal scores broken by
     candidate_id ascending (submission_spec.md Section 3).
  7. Write CSV with the exact required header and column order.

Compute constraints (submission_spec.md Section 3): <=5 min wall-clock,
<=16GB RAM, CPU-only, no network. This script makes no network calls and
has been benchmarked well within both the time and memory budget on a
machine with far less RAM than the 16GB ceiling (see docs/benchmark_notes.md).
"""

from __future__ import annotations

import argparse
import csv
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from data_model import load_candidates  # noqa: E402
from reasoning import generate_reasoning  # noqa: E402
from scoring import score_candidate  # noqa: E402

TOP_N = 100
CSV_HEADER = ["candidate_id", "rank", "score", "reasoning"]


def run_ranking(candidates_path: str, top_n: int = TOP_N, use_sentence_transformers: bool = True):
    # Import lazily so lightweight tests can import rank.py without pulling
    # in the full scikit-learn stack unless they actually run ranking.
    from semantic_similarity import build_semantic_index  # noqa: E402

    t_start = time.time()

    print(f"[1/4] Loading candidates from {candidates_path} ...", file=sys.stderr)
    candidates = load_candidates(candidates_path)
    t_loaded = time.time()
    print(f"      Loaded {len(candidates)} candidates in {t_loaded - t_start:.1f}s", file=sys.stderr)

    print("[2/4] Building semantic similarity index ...", file=sys.stderr)
    semantic_index = build_semantic_index(candidates, prefer_sentence_transformers=use_sentence_transformers)
    t_semantic = time.time()
    print(
        f"      Backend: {semantic_index.backend_name}, built in {t_semantic - t_loaded:.1f}s",
        file=sys.stderr,
    )

    print("[3/4] Scoring all candidates ...", file=sys.stderr)
    scored = []
    for c in candidates:
        sem_score = semantic_index.get(c.candidate_id)
        result = score_candidate(c, sem_score)
        scored.append((c, result))
    t_scored = time.time()
    print(f"      Scored {len(scored)} candidates in {t_scored - t_semantic:.1f}s", file=sys.stderr)

    print(f"[4/4] Ranking and selecting top {top_n} ...", file=sys.stderr)
    # Primary sort key: final_score descending. Tie-break (spec Section 3):
    # candidate_id ascending.
    #
    # IMPORTANT: the submission CSV stores score rounded to 4 decimals, and
    # the official validator re-reads that rounded value and checks the
    # tie-break rule against IT, not against our internal unrounded float.
    # Two candidates can have different unrounded final_scores that happen
    # to round to the identical 4-decimal value - if we sort on the
    # unrounded score, such a pair could land in an order where the
    # candidate_id tie-break is violated *after* rounding even though no
    # exact tie existed before rounding. We sort on the ROUNDED score (the
    # same value that ends up in the CSV) so the tie-break is correct with
    # respect to what's actually being validated.
    scored.sort(key=lambda pair: (-round(pair[1].final_score, 4), pair[0].candidate_id))
    top = scored[:top_n]
    t_ranked = time.time()

    rows = []
    for i, (candidate, result) in enumerate(top):
        rank = i + 1
        reasoning_text = generate_reasoning(candidate, result)
        rows.append(
            {
                "candidate_id": candidate.candidate_id,
                "rank": rank,
                "score": round(result.final_score, 4),
                "reasoning": reasoning_text,
            }
        )

    # Enforce strictly non-increasing score by rank even in the face of
    # floating point quirks introduced by rounding to 4 decimals - the
    # spec requires score to be non-increasing as rank increases, and
    # rounding could in rare edge cases produce score[i] < score[i+1] by
    # epsilon even though the unrounded scores were correctly ordered. We
    # clamp defensively rather than assume rounding never bites us.
    for i in range(1, len(rows)):
        if rows[i]["score"] > rows[i - 1]["score"]:
            rows[i]["score"] = rows[i - 1]["score"]

    t_done = time.time()
    print(f"      Done in {t_done - t_ranked:.2f}s", file=sys.stderr)
    print(f"TOTAL runtime: {t_done - t_start:.1f}s", file=sys.stderr)

    return rows


def write_csv(rows: list[dict], out_path: str) -> None:
    with open(out_path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_HEADER)
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def main():
    parser = argparse.ArgumentParser(description="Rank candidates against the Redrob JD and produce submission CSV.")
    parser.add_argument("--candidates", required=True, help="Path to candidates.jsonl or candidates.jsonl.gz")
    parser.add_argument("--out", required=True, help="Output CSV path")
    parser.add_argument("--top-n", type=int, default=TOP_N, help="Number of candidates to rank (default 100)")
    parser.add_argument(
        "--no-sentence-transformers",
        action="store_true",
        help="Force the TF-IDF/SVD backend even if sentence-transformers is available locally",
    )
    args = parser.parse_args()

    rows = run_ranking(
        args.candidates,
        top_n=args.top_n,
        use_sentence_transformers=not args.no_sentence_transformers,
    )
    write_csv(rows, args.out)
    print(f"Wrote {len(rows)} rows to {args.out}", file=sys.stderr)


if __name__ == "__main__":
    main()
