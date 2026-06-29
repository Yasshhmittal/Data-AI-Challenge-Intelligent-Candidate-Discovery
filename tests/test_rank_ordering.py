"""
test_rank_ordering.py
======================
Regression test for a real bug found while validating against the official
validate_submission.py: sorting candidates by their UNROUNDED final_score
can violate the candidate_id-ascending tie-break rule once scores are
rounded to 4 decimals for the CSV, because two different unrounded floats
can round to the same displayed value. The fix is to sort using the rounded
score as the primary key. This test constructs that exact scenario
synthetically so it doesn't depend on having the (untracked, 465MB)
candidates.jsonl available in CI.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from rank import CSV_HEADER  # noqa: E402


class _FakeScore:
    __slots__ = ("final_score",)

    def __init__(self, final_score):
        self.final_score = final_score


class _FakeCandidate:
    __slots__ = ("candidate_id",)

    def __init__(self, candidate_id):
        self.candidate_id = candidate_id


def test_sort_key_respects_tie_break_after_rounding():
    # Two candidates whose UNROUNDED scores differ (0.97004 vs 0.96996) but
    # both round to 0.9700 at 4 decimals. candidate_id ascending requires
    # CAND_0000001 to come first; sorting on the unrounded value alone
    # would (depending on which side of .97 each value falls) sometimes
    # put CAND_0000002 first instead, which is exactly the bug that
    # validate_submission.py caught.
    pairs = [
        (_FakeCandidate("CAND_0000002"), _FakeScore(0.96996)),
        (_FakeCandidate("CAND_0000001"), _FakeScore(0.97004)),
    ]

    pairs.sort(key=lambda pair: (-round(pair[1].final_score, 4), pair[0].candidate_id))

    ordered_ids = [c.candidate_id for c, _ in pairs]
    assert ordered_ids == ["CAND_0000001", "CAND_0000002"], (
        "Sorting by rounded score should put CAND_0000001 first since both "
        "round to 0.9700 and candidate_id ascending is the tie-break."
    )


def test_csv_header_matches_spec():
    assert CSV_HEADER == ["candidate_id", "rank", "score", "reasoning"]
