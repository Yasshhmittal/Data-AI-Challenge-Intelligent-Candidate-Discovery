"""
skills_scoring.py
==================
Scores how well a candidate's skills list matches the JD's required skill
families, with built-in resistance to keyword stuffing.

Key finding from data exploration that shapes this module: skill-level
metadata (duration_months, endorsements) does NOT reliably distinguish
keyword-stuffer trap candidates from genuine practitioners - both produce
plausible-looking numbers (e.g. a Graphic Designer's "RAG, advanced, 11
months, 3 endorsements" looks no less credible on paper than a real ML
engineer's). This means skill scoring CANNOT be the primary signal; it has
to be gated by title_coherence (see title_coherence.py) before it's allowed
to contribute much to the final score. That gating happens in scoring.py,
not here - this module just computes a clean, ungated "skill match quality"
number plus supporting detail for the reasoning column.

What we DO trust from skill metadata: proficiency level and duration_months
are still useful as a *relative* ordering signal among candidates who've
already cleared the title-coherence bar, and breadth-without-depth (many
distinct skill families touched only at 'beginner' for a handful of months)
is itself informative.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from data_model import Candidate, SkillEntry
from jd_profile import JD

_PROFICIENCY_WEIGHT = {
    "expert": 1.0,
    "advanced": 0.75,
    "intermediate": 0.45,
    "beginner": 0.2,
}


@dataclass(slots=True)
class SkillsScoreResult:
    score: float                       # 0-1 raw skill-match quality (ungated)
    families_covered: list[str]        # which MUST_HAVE families have >=1 hit
    family_count: int                  # how many distinct families covered
    matched_core_skills: list[str]     # actual core AI skill names found
    has_python: bool
    python_proficiency: str | None
    nice_to_have_hits: list[str]
    breadth_without_depth: bool        # many skills, none above 'intermediate'
    explanation: str


def _skill_lookup(skills: list[SkillEntry]) -> dict[str, SkillEntry]:
    # If a name appears twice (shouldn't, but defend anyway) keep the
    # higher-proficiency entry.
    out: dict[str, SkillEntry] = {}
    for s in skills:
        existing = out.get(s.name)
        if existing is None or _PROFICIENCY_WEIGHT.get(s.proficiency, 0) > _PROFICIENCY_WEIGHT.get(existing.proficiency, 0):
            out[s.name] = s
    return out


def score_skills(candidate: Candidate) -> SkillsScoreResult:
    lookup = _skill_lookup(candidate.skills)

    families_covered: list[str] = []
    matched_core_skills: list[str] = []
    family_weighted_scores: list[float] = []

    for family_name, family_skills in JD.must_have_skill_families.items():
        hits = [(name, lookup[name]) for name in family_skills if name in lookup]
        if not hits:
            continue
        families_covered.append(family_name)
        # Best (highest-proficiency) skill in this family represents the
        # candidate's strength in that family - we don't sum across a
        # family because listing 5 synonyms for "vector search" shouldn't
        # score 5x a candidate who lists just "Vector Search" once.
        best = max(hits, key=lambda kv: (_PROFICIENCY_WEIGHT.get(kv[1].proficiency, 0), kv[1].duration_months))
        matched_core_skills.append(best[0])
        prof_w = _PROFICIENCY_WEIGHT.get(best[1].proficiency, 0.2)
        # Duration adds a mild bonus - someone who's used a skill for 5+
        # years should edge out someone who just started, at the same
        # stated proficiency level.
        duration_bonus = min(0.15, best[1].duration_months / 240)  # caps at 36mo
        family_weighted_scores.append(min(1.0, prof_w + duration_bonus))

    family_count = len(JD.must_have_skill_families)
    if family_weighted_scores:
        # Average over families *covered*, but scale down by how many of
        # the total families were touched at all - covering 1 of 5 families
        # extremely well should not match covering 4 of 5 families well.
        coverage_fraction = len(family_weighted_scores) / family_count
        avg_quality = sum(family_weighted_scores) / len(family_weighted_scores)
        raw_score = avg_quality * (0.4 + 0.6 * coverage_fraction)
    else:
        raw_score = 0.0

    has_python = "Python" in lookup
    python_proficiency = lookup["Python"].proficiency if has_python else None
    if has_python:
        # JD: "Strong Python. Yes really, we care about code quality." -
        # treat weak Python as a real gap, not a checkbox.
        py_w = _PROFICIENCY_WEIGHT.get(python_proficiency, 0.2)
        raw_score = raw_score * 0.85 + py_w * 0.15
    else:
        raw_score *= 0.85  # no Python listed at all is a meaningful gap

    nice_to_have_hits = [s for s in JD.nice_to_have_skills if s in lookup]
    if nice_to_have_hits:
        raw_score = min(1.0, raw_score + 0.03 * len(nice_to_have_hits))

    # Breadth-without-depth detector: candidate lists many distinct skills
    # but essentially none above intermediate - a classic signature of
    # someone who added every buzzword they could think of without depth
    # in any of them. This doesn't penalize raw_score directly (title
    # coherence already does the heavy lifting there) but is surfaced for
    # the reasoning generator and as a minor tie-break signal.
    total_skills = len(candidate.skills)
    advanced_or_better = sum(1 for s in candidate.skills if _PROFICIENCY_WEIGHT.get(s.proficiency, 0) >= 0.75)
    breadth_without_depth = total_skills >= 10 and advanced_or_better <= 1

    score = max(0.0, min(1.0, raw_score))

    if family_count and len(families_covered) == family_count and score > 0.6:
        explanation = f"strong match across all {family_count} core skill families ({', '.join(matched_core_skills[:4])})"
    elif families_covered:
        explanation = f"covers {len(families_covered)}/{family_count} core skill families ({', '.join(matched_core_skills[:4])})"
    else:
        explanation = "no core embeddings/retrieval/ranking/LLM skills listed"

    if not has_python:
        explanation += "; no Python listed"
    elif python_proficiency in ("beginner", "intermediate"):
        explanation += f"; Python only at '{python_proficiency}' level"

    return SkillsScoreResult(
        score=score,
        families_covered=families_covered,
        family_count=len(families_covered),
        matched_core_skills=matched_core_skills,
        has_python=has_python,
        python_proficiency=python_proficiency,
        nice_to_have_hits=nice_to_have_hits,
        breadth_without_depth=breadth_without_depth,
        explanation=explanation,
    )
