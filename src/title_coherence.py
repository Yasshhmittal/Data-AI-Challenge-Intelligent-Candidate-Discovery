"""
title_coherence.py
===================
Scores how much a candidate's *actual job* (current title + career history
narrative) aligns with the ranking/retrieval/ML engineering work the JD wants,
independent of what's listed in their skills array.

This is the most important module in the whole system. Data exploration
(see docs/data_exploration_notes.md) found 5,752 of 100,000 candidates have
non-technical titles (HR Manager, Graphic Designer, Operations Manager, etc.)
padded with 5+ AI/ML buzzwords in their skills list - the dataset's dominant
trap, called out explicitly in the JD itself:

    "A candidate who has all the AI keywords listed as skills but whose title
    is 'Marketing Manager' is not a fit, no matter how perfect their skill
    list looks."

Critically, skill-level metadata (duration_months, endorsements) does NOT
reliably distinguish trap candidates from genuine ones - trap candidates often
have plausible-looking endorsement/duration numbers on their padded skills.
The only reliable signal is whether the person's actual career narrative
involves doing this work. So title + career_history description text is
weighted far more heavily than the skills array for this component.
"""

from __future__ import annotations

from dataclasses import dataclass

from data_model import Candidate
from jd_profile import JD

# Phrases that show up in genuine production ML/search/ranking career
# narratives in this dataset (see docs/data_exploration_notes.md for the
# golden-pool examples these were extracted from). Used as a lightweight
# lexical signal on top of the semantic similarity score in scoring.py -
# this module only handles the *title tier* part of coherence.
_PRODUCTION_ML_NARRATIVE_TERMS = [
    "ranking", "retrieval", "search infrastructure", "recommendation",
    "embedding", "vector", "relevance", "matching layer", "production",
    "shipped", "scale", "millions of users", "millions of items",
    "evaluation framework", "offline metric", "online engagement",
    "a/b test", "indexing", "latency",
]

# Aspirational/learning framing that distinguishes "padding my resume with
# buzzwords I'm studying" from "I do this for a living". See the
# Operations-Manager example in docs/data_exploration_notes.md, whose own
# summary says "I've been taking online courses on RAG... experimenting with
# LangChain... for side projects."
_ASPIRATIONAL_LEARNING_TERMS = [
    "taking online courses", "online course", "side project", "side projects",
    "experimenting with", "exploring how", "self-directed", "kaggle competition",
    "building competence", "learning modern", "transitioning toward",
    "interested in transitioning", "hoping to move into", "want to break into",
]


def _normalize_title(title: str) -> str:
    return title.strip().lower()


def title_tier(title: str) -> str:
    """Classify a current_title into core_ml / adjacent_eng / unrelated / other."""
    t = _normalize_title(title)
    if t in JD.title_tier_core_ml:
        return "core_ml"
    if t in JD.title_tier_adjacent_eng:
        return "adjacent_eng"
    if t in JD.title_tier_unrelated:
        return "unrelated"
    return "other"  # title not in our observed taxonomy at all


_TIER_BASE_SCORE = {
    "core_ml": 1.0,
    "adjacent_eng": 0.55,
    "other": 0.30,
    "unrelated": 0.05,
}


@dataclass(slots=True)
class TitleCoherenceResult:
    score: float                 # 0-1, final coherence score
    tier: str                    # which title tier matched
    narrative_hits: int          # count of production-ML narrative terms found
    aspirational_hits: int       # count of "I'm studying this" terms found
    explanation: str             # human-readable fragment for the reasoning column


def score_title_coherence(candidate: Candidate) -> TitleCoherenceResult:
    tier = title_tier(candidate.current_title)
    base = _TIER_BASE_SCORE[tier]

    # Career-history descriptions (what they actually did at each job) are
    # treated as load-bearing evidence. The free-text `summary` field is
    # self-framing/aspirational talk ("interested in transitioning toward...")
    # and is informative but much weaker evidence - someone can honestly
    # narrate a career *plan* in their summary while their job history shows
    # zero, some, or substantial real ML/search substance. Conflating the two
    # was an early bug here: a genuine data engineer honestly describing an
    # ML-curious side interest in their summary was getting the same penalty
    # as a non-technical candidate whose entire AI story is "I took a course".
    career_text = " ".join(entry.description.lower() for entry in candidate.career_history)
    summary_text = candidate.summary.lower()

    narrative_hits = sum(1 for term in _PRODUCTION_ML_NARRATIVE_TERMS if term in career_text)
    aspirational_hits_career = sum(1 for term in _ASPIRATIONAL_LEARNING_TERMS if term in career_text)
    aspirational_hits_summary = sum(1 for term in _ASPIRATIONAL_LEARNING_TERMS if term in summary_text)
    aspirational_hits = aspirational_hits_career + aspirational_hits_summary

    score = base

    # Narrative evidence in actual job descriptions can lift a borderline
    # tier (adjacent_eng / other) toward core_ml - this is what correctly
    # credits genuine career-transitioners with real production substance,
    # and reinforces golden-pool candidates whose job descriptions are
    # dense with ranking/retrieval/embedding language even when their
    # skills list paraphrases the literal keywords.
    if tier in ("adjacent_eng", "other"):
        narrative_boost = min(0.35, narrative_hits * 0.06)
        score += narrative_boost

    # Aspirational language found IN THE ACTUAL JOB DESCRIPTIONS is a strong
    # negative signal: it means the "AI work" they're claiming credit for
    # was self-study bolted onto a day job, not the day job itself. This is
    # the core trap pattern (Operations Manager whose only career_history
    # entry is pure marketing/ops, with "experimenting with LangChain"
    # appearing in the *job description text itself* - a giveaway that
    # there's no real engineering substance backing the skills list).
    if aspirational_hits_career > 0:
        score -= min(0.5, aspirational_hits_career * 0.25)

    # Aspirational language found only in the summary (self-framing/career
    # goals) is a much milder signal - it's honest context, not evidence of
    # fabrication, especially when paired with a real adjacent_eng title.
    # We apply only a token penalty here, mainly to avoid rewarding
    # buzzword-dense summaries over plainly-worded ones.
    elif aspirational_hits_summary > 0 and tier not in ("adjacent_eng", "core_ml"):
        score -= min(0.3, aspirational_hits_summary * 0.08)

    # Unrelated titles get an extra hard ceiling regardless of narrative
    # boosts - a Graphic Designer's career_history describing AI work
    # would itself be incoherent (design work doesn't produce that
    # narrative), so this mostly just guards against degenerate inputs.
    if tier == "unrelated":
        score = min(score, 0.25)

    score = max(0.0, min(1.0, score))

    if tier == "core_ml":
        explanation = f"current title '{candidate.current_title}' is a direct production ML/search/ranking role"
    elif tier == "adjacent_eng":
        explanation = f"current title '{candidate.current_title}' is engineering-adjacent"
        if narrative_hits:
            explanation += f", with {narrative_hits} ranking/retrieval narrative signals in actual job history"
        elif aspirational_hits_summary:
            explanation += ", honestly framed as ML-curious in their summary but not yet reflected in job history"
    elif aspirational_hits_career:
        explanation = (
            f"title '{candidate.current_title}' is unrelated to ML/search engineering, and the job "
            f"description text itself frames AI exposure as self-study/side projects rather than real work"
        )
    else:
        explanation = f"title '{candidate.current_title}' shows little career evidence of ML/search/ranking work"

    return TitleCoherenceResult(
        score=score,
        tier=tier,
        narrative_hits=narrative_hits,
        aspirational_hits=aspirational_hits,
        explanation=explanation,
    )
