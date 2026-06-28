"""
scoring.py
==========
Combines all signal modules into a single final score per candidate, plus a
structured breakdown used by reasoning.py to generate the CSV's `reasoning`
column.

ARCHITECTURE RATIONALE (why combination is NOT a simple weighted sum):

Data exploration (docs/data_exploration_notes.md) found that the dataset's
dominant trap pattern - 5,752 of 100,000 candidates with non-technical
titles padded with 5+ AI buzzwords - defeats simple additive scoring. Raw
skill-match score alone gave trap candidates 0.55-0.60 against golden-pool
candidates' 0.93-1.0: real separation, but not enough if skills are just
one weighted term among several, because a high score on 2-3 other
dimensions can still push a trap candidate into the top 100.

The fix is to make TITLE COHERENCE A GATE, not just a weighted input:
skill-match and semantic-similarity contributions are scaled by a function
of title_coherence_score before being summed with career-fit. This means a
candidate with a perfect skill list but an unrelated title can contribute
at most a small fraction of what that skill list would be "worth" to a
candidate whose title actually matches. This mirrors how a human recruiter
actually reads a resume: they look at the title and current role FIRST, and
treat the skills list as supporting evidence to be trusted only in
proportion to how plausible the title already is.

FINAL SCORE STRUCTURE:

    fit_score = (
        0.25 * title_coherence_score
      + 0.30 * gated_skill_score          (skill_score * coherence_gate)
      + 0.20 * gated_semantic_score       (semantic_score * coherence_gate)
      + 0.25 * career_fit_score           (experience/education/location/notice)
    )
    fit_score *= consistency_score        (honeypot/internal-consistency discount)
    final_score = fit_score * behavioral_modifier   (availability/responsiveness/trust)

Weights are deliberately conservative (no single term dominates) and were
checked end-to-end against the golden-pool / trap / honest-transitioner
reference cases throughout development - see tests/test_scoring.py.
"""

from __future__ import annotations

from dataclasses import dataclass

from behavioral_signals import BehavioralSignalResult, score_behavioral_signals
from career_fit import CareerFitResult, score_career_fit
from consistency_guard import ConsistencyResult, score_consistency
from data_model import Candidate
from skills_scoring import SkillsScoreResult, score_skills
from title_coherence import TitleCoherenceResult, score_title_coherence

# Top-level weights for the four fit-score components. Title coherence gets
# its own direct weight AND acts as a gate on skills/semantic - this double
# role is intentional: a strong title is good evidence on its own, and it
# also calibrates how much to trust the other evidence.
W_TITLE = 0.25
W_SKILLS = 0.30
W_SEMANTIC = 0.20
W_CAREER = 0.25

# The "coherence gate" maps title_coherence_score [0,1] to a multiplier
# applied to the skills and semantic contributions. We don't use the raw
# coherence score directly as the gate because that would make the gate
# and the direct title weight redundant; instead the gate has a floor (a
# completely unrelated title can still let SOME skill evidence through,
# since the dataset's honest-transitioner case deserves partial credit)
# and saturates faster than linear, since a moderately coherent title
# should already unlock most of the skill credit.
def _coherence_gate(coherence_score: float) -> float:
    floor = 0.15
    return floor + (1 - floor) * min(1.0, coherence_score ** 0.6)


@dataclass(slots=True)
class CandidateScore:
    candidate_id: str
    final_score: float
    fit_score: float                # before behavioral modifier
    title: TitleCoherenceResult
    skills: SkillsScoreResult
    career: CareerFitResult
    behavioral: BehavioralSignalResult
    consistency: ConsistencyResult
    semantic_score: float
    coherence_gate: float


def score_candidate(candidate: Candidate, semantic_score: float) -> CandidateScore:
    title_result = score_title_coherence(candidate)
    skills_result = score_skills(candidate)
    career_result = score_career_fit(candidate)
    behavioral_result = score_behavioral_signals(candidate)
    consistency_result = score_consistency(candidate)

    gate = _coherence_gate(title_result.score)
    gated_skills = skills_result.score * gate
    gated_semantic = semantic_score * gate

    # career_fit_score combines its four sub-scores. Experience and
    # location/logistics matter most (direct JD requirements); education
    # and notice period are real but secondary factors.
    career_fit_score = (
        0.40 * career_result.experience_score
        + 0.25 * career_result.location_score
        + 0.15 * career_result.education_score
        + 0.20 * career_result.notice_period_score
    )
    # Soft disqualifiers apply as discounts on the career component, not
    # hard zeros, per the JD's own framing ("we will probably not move
    # forward" / "case-by-case" - not "automatic rejection").
    if career_result.consulting_only_flag:
        career_fit_score *= 0.6
    if career_result.pure_research_flag:
        career_fit_score *= 0.5

    fit_score = (
        W_TITLE * title_result.score
        + W_SKILLS * gated_skills
        + W_SEMANTIC * gated_semantic
        + W_CAREER * career_fit_score
    )

    # Consistency guard: multiplicative discount, can crush an otherwise
    # high-scoring but internally-impossible profile (honeypots).
    fit_score *= consistency_result.consistency_score

    final_score = fit_score * behavioral_result.modifier
    final_score = max(0.0, min(1.0, final_score))

    return CandidateScore(
        candidate_id=candidate.candidate_id,
        final_score=final_score,
        fit_score=fit_score,
        title=title_result,
        skills=skills_result,
        career=career_result,
        behavioral=behavioral_result,
        consistency=consistency_result,
        semantic_score=semantic_score,
        coherence_gate=gate,
    )
