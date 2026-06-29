# Redrob Ranker

An AI candidate-ranking system built for the Redrob hiring-intelligence
hackathon. Given a job description and 100,000 candidate profiles, it
produces a ranked top-100 shortlist with per-candidate reasoning - entirely
locally, with no network calls and no LLM calls during ranking.

## Quick start

```bash
pip install -r requirements.txt
python rank.py --candidates /path/to/candidates.jsonl --out submission.csv
```

Runtime: ~40-70s end-to-end for the full 100,000-candidate dataset on a
single CPU core (benchmarked on hardware weaker than the 16GB/CPU-only
grading target - see `docs/benchmark_notes.md`). No GPU, no network, no API
keys required.

Try it on the bundled 200-row sample first:

```bash
python rank.py --candidates data/candidates_sample_200.jsonl --out /tmp/test.csv --top-n 20
```

## Why this approach

The job description explicitly says not to keyword-match - to evaluate
candidates the way a recruiter actually reads a resume: title and career
narrative first, skills list as supporting evidence trusted in proportion to
how plausible that narrative already is.

Data exploration (full notes in `docs/data_exploration_notes.md`) found this
dataset's dominant failure mode is exactly the trap the JD warns about:
**5,752 of 100,000 candidates** have non-technical titles (HR Manager,
Graphic Designer, Operations Manager...) padded with 5+ AI/ML buzzwords in
their skills list. Critically, skill-level metadata (duration, endorsements)
looks just as plausible on these trap profiles as on genuine candidates - the
only reliable signal is whether the person's actual job history involves
this work at all.

So the architecture makes **title/career coherence a gate**, not just one
weighted input among several: a candidate's skill-match and semantic-
similarity scores are scaled down in proportion to how implausible their
title is, before being combined with career fit. This single decision is
what separates a system that's resistant to keyword stuffing from one that
merely scores it slightly lower.

The same exploration found a deliberately planted **golden pool**: 8
candidates with senior AI/ML titles at strong companies whose skills
deliberately *avoid* the JD's literal vocabulary (e.g. "Vector
Representations" instead of "embeddings") - exactly the JD's own stated test
case for a real Tier-5 fit. A pure keyword/skill-family matcher under-credits
these candidates; a TF-IDF/SVD semantic-similarity layer over each
candidate's full career narrative closes that gap without needing any
network call or hosted model.

## Architecture

```
src/
  jd_profile.py          Structured JD requirements - pure declarative data,
                          every entry traceable to a line in the JD. No logic.
  data_model.py           Typed Candidate dataclass + streaming JSONL loader.
  title_coherence.py      Title-tier classification + career-narrative
                           evidence check. The primary anti-trap signal.
  skills_scoring.py        Skill-family match quality (proficiency + duration
                           weighted). Deliberately NOT gated here - gating
                           happens in scoring.py.
  semantic_similarity.py   TF-IDF/SVD cosine similarity between candidate
                           narrative and JD text. Optional sentence-
                           transformers upgrade path (auto-detected, offline-
                           only, falls back cleanly).
  career_fit.py            Experience band, education tier, location/visa fit,
                           notice period, consulting-only / pure-research
                           soft disqualifiers.
  behavioral_signals.py    Availability/responsiveness/trust multiplier from
                           redrob_signals - down-weights, never excludes.
  consistency_guard.py     Internal-consistency checks that catch honeypot-
                           pattern profiles generically (not by ID lookup).
  scoring.py               Combines everything: title coherence as both a
                           direct term AND a gate on skills/semantic credit;
                           consistency as a final multiplicative discount;
                           behavioral signal as the outermost modifier.
  reasoning.py             Builds the CSV's reasoning column from the actual
                           CandidateScore - no LLM call, no fixed template,
                           structurally unable to hallucinate a fact not on
                           the candidate's profile.

rank.py                   CLI entrypoint: candidates.jsonl -> submission.csv
docs/                     Data exploration notes, benchmark notes
tests/                    Unit + regression tests
```

## Verified results on the full 100,000-candidate dataset

- `validate_submission.py`: **passes with zero errors**
- **8/8** planted golden-pool candidates placed in the top 100 (ranks 2-83)
- **0/5,688** detected keyword-stuffer trap candidates leaked into the top 100
- **0/57** detected honeypot-pattern (internally inconsistent) candidates
  leaked into the top 100
- Score distribution across the top 100: 0.848 - 1.0, with 33 distinct
  companies represented (no single-source collapse)
- End-to-end runtime: 41-70s on a single CPU core, ~4GB RAM

See `docs/data_exploration_notes.md` for exactly how each of these numbers
was derived and verified.

## Testing

```bash
python -m pytest tests/ -q
# or, without pytest installed:
python -c "import sys; sys.path += ['tests','src','.']; import test_rank_ordering as t; t.test_sort_key_respects_tie_break_after_rounding(); t.test_csv_header_matches_spec()"
```

## Compute constraints compliance

- CPU-only: yes, no GPU code path exists.
- No network calls during ranking: yes. The optional sentence-transformers
  backend forces `HF_HUB_OFFLINE=1` / `TRANSFORMERS_OFFLINE=1` and falls back
  to the TF-IDF backend on any failure - it can never silently make a
  network call.
- Runtime: 41-70s measured, vs. 300s (5 min) budget.
- Memory: ~1.76GB peak measured on the full 100K dataset (this sandbox has
  only ~4GB total RAM available), vs. 16GB budget.
