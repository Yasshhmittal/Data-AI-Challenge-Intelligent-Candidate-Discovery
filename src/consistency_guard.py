"""
consistency_guard.py
=====================
Detects internally-inconsistent / implausible profiles - the dataset's
honeypot candidates (~80 of them per the hackathon docs: "subtly impossible
profiles ... forced to relevance tier 0 in the ground truth").

The hackathon explicitly says "you don't need to special-case them" - a good
ranking system should naturally avoid honeypots because they fail on
ordinary signal grounds. We follow that spirit: rather than hand-coding
honeypot IDs, this module computes general internal-consistency checks that
would flag genuinely-impossible profiles as low quality regardless of
whether they're an official honeypot or not. This is a defensible, general-
purpose data-quality signal, not a "cheat code" tuned to a specific 80 IDs.

Two patterns were confirmed during data exploration
(docs/data_exploration_notes.md):
  1. years_of_experience is wildly inconsistent with the sum of
     career_history duration_months (e.g. "13.7 years experience" but
     career_history totals 0.9 years - or the reverse, 20+ years of summed
     job history against a stated 9.9 years experience).
  2. Multiple skills marked 'expert' proficiency with near-zero
     duration_months (claiming mastery of something used for 0-6 months).

Both patterns are continuous-valued checks (not hard yes/no honeypot flags)
so a candidate with one mildly-off data point isn't nuked, but a candidate
with multiple severe inconsistencies is heavily discounted.
"""

from __future__ import annotations

from dataclasses import dataclass

from data_model import Candidate


@dataclass(slots=True)
class ConsistencyResult:
    consistency_score: float    # 0-1, 1.0 = fully internally consistent
    yoe_career_ratio: float | None
    expert_zero_duration_count: int
    flags: list[str]


def _yoe_career_consistency(candidate: Candidate) -> tuple[float, float | None, str | None]:
    yoe = candidate.years_of_experience
    career = candidate.career_history
    if not career or yoe <= 0:
        return 1.0, None, None  # not enough data to judge - don't penalize

    total_years = sum(e.duration_months for e in career) / 12.0
    if total_years <= 0:
        return 1.0, None, None

    ratio = total_years / yoe

    # A healthy ratio is close to 1.0 (career history roughly accounts for
    # stated experience - some slack is normal for overlapping internships,
    # rounding, or freelance gaps not captured as separate entries).
    if 0.6 <= ratio <= 1.6:
        return 1.0, ratio, None
    if 0.4 <= ratio < 0.6 or 1.6 < ratio <= 2.0:
        return 0.6, ratio, f"years_of_experience ({yoe:.1f}) vs career_history total ({total_years:.1f}yrs) ratio is {ratio:.2f}, somewhat inconsistent"
    # Severe mismatch - this is the honeypot-grade pattern found in
    # exploration (ratios like 0.04-0.11 or 2.0+).
    return 0.1, ratio, f"years_of_experience ({yoe:.1f}) vs career_history total ({total_years:.1f}yrs) ratio is {ratio:.2f} - severely inconsistent"


def _expert_zero_duration(candidate: Candidate) -> tuple[float, int, str | None]:
    suspect = [s for s in candidate.skills if s.proficiency == "expert" and s.duration_months <= 6]
    count = len(suspect)
    if count == 0:
        return 1.0, 0, None
    if count <= 1:
        # A single skill could plausibly be "expert" quickly if it's
        # adjacent to deep existing expertise - don't over-penalize.
        return 0.85, count, None
    if count == 2:
        return 0.5, count, f"{count} skills claimed at 'expert' proficiency with <=6 months of use"
    return 0.15, count, f"{count} skills claimed at 'expert' proficiency with <=6 months of use - implausible"


def score_consistency(candidate: Candidate) -> ConsistencyResult:
    yoe_score, ratio, yoe_flag = _yoe_career_consistency(candidate)
    expert_score, expert_count, expert_flag = _expert_zero_duration(candidate)

    flags = [f for f in (yoe_flag, expert_flag) if f]

    # Combine as a product (not average) - either check failing severely
    # should drag the overall consistency score down hard, since these are
    # meant to catch "this profile cannot be real" cases, not soft quality
    # signals where averaging would be appropriate.
    consistency_score = yoe_score * expert_score

    return ConsistencyResult(
        consistency_score=consistency_score,
        yoe_career_ratio=ratio,
        expert_zero_duration_count=expert_count,
        flags=flags,
    )
