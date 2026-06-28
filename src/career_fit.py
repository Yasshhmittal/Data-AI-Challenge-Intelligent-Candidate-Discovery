"""
career_fit.py
=============
Scores experience-band fit, education tier, location/logistics fit, and the
JD's explicit soft-disqualifiers (consulting-only career, pure-research-only
career, notice period).

Each sub-score is independent and returned separately so scoring.py can
combine them with explicit, auditable weights, and so the reasoning
generator can cite the specific factor that mattered for a given candidate
(e.g. "8.0 yrs experience, squarely in the 5-9 band" vs "14.9 yrs - outside
the JD's stated range but not disqualifying").
"""

from __future__ import annotations

from dataclasses import dataclass

from data_model import Candidate
from jd_profile import JD


@dataclass(slots=True)
class CareerFitResult:
    experience_score: float        # 0-1, fit within/near the 5-9yr band
    education_score: float         # 0-1, institution tier signal
    location_score: float          # 0-1, India + preferred-city fit
    consulting_only_flag: bool     # entire career at consulting firms
    pure_research_flag: bool       # title suggests academic/research-only
    notice_period_score: float     # 0-1, JD prefers <=30 days
    explanation_fragments: list[str]


def _experience_score(yoe: float) -> tuple[float, str]:
    lo, hi = JD.experience_band
    ideal_lo, ideal_hi = JD.ideal_band
    margin = JD.experience_band_soft_margin

    if ideal_lo <= yoe <= ideal_hi:
        return 1.0, f"{yoe:.1f} yrs experience is right in the JD's ideal 6-8yr sweet spot"
    if lo <= yoe <= hi:
        return 0.9, f"{yoe:.1f} yrs experience is within the JD's stated 5-9yr range"
    # Soft falloff outside the band - JD explicitly says it'll consider
    # candidates outside the band if other signals are strong, so this is
    # a smooth penalty, not a cliff.
    if yoe < lo:
        deficit = lo - yoe
        score = max(0.0, 0.9 - (deficit / margin) * 0.6)
        return score, f"{yoe:.1f} yrs experience is below the JD's 5-9yr range by {deficit:.1f} yrs"
    surplus = yoe - hi
    score = max(0.0, 0.9 - (surplus / margin) * 0.5)
    return score, f"{yoe:.1f} yrs experience exceeds the JD's 5-9yr range by {surplus:.1f} yrs"


_EDU_TIER_SCORE = {"tier_1": 1.0, "tier_2": 0.75, "tier_3": 0.5, "tier_4": 0.35, "unknown": 0.4}


def _education_score(candidate: Candidate) -> tuple[float, str]:
    if not candidate.education:
        return 0.4, "no education record on file"
    best = max(candidate.education, key=lambda e: _EDU_TIER_SCORE.get(e.tier, 0.4))
    score = _EDU_TIER_SCORE.get(best.tier, 0.4)
    field_lower = best.field_of_study.lower()
    relevant_field = any(
        kw in field_lower for kw in ["computer science", "artificial intelligence", "data science", "machine learning", "engineering", "mathematics", "statistics"]
    )
    if not relevant_field:
        score *= 0.85
    return score, f"{best.degree} in {best.field_of_study} ({best.tier.replace('_', ' ')})"


def _location_score(candidate: Candidate) -> tuple[float, str]:
    loc_lower = candidate.location.lower()
    country_lower = candidate.country.lower()

    if country_lower != "india":
        # JD: "Outside India: case-by-case, but we don't sponsor work visas."
        # Not a hard zero (case-by-case), but a meaningful penalty since
        # most outside-India candidates won't be pursued without visa
        # sponsorship, which the company has explicitly ruled out.
        return 0.15, f"based in {candidate.location}, {candidate.country} - JD doesn't sponsor visas, case-by-case only"

    if any(city in loc_lower for city in JD.preferred_locations):
        return 1.0, f"based in {candidate.location} - one of the JD's preferred hub cities"
    if any(city in loc_lower for city in JD.welcome_locations):
        return 0.85, f"based in {candidate.location} - a welcome city per the JD"
    return 0.6, f"based in {candidate.location}, India - not a named preferred city but in-country"


def _consulting_only(candidate: Candidate) -> bool:
    if not candidate.career_history:
        return False
    return all(
        any(firm in entry.company.lower() for firm in JD.consulting_firms)
        for entry in candidate.career_history
    )


def _pure_research_signal(candidate: Candidate) -> bool:
    title_lower = candidate.current_title.lower()
    if not any(term in title_lower for term in JD.pure_research_terms):
        return False
    # Only flag if there's also no production/deployment language anywhere
    # in their career history - a "Research Scientist" at a product company
    # shipping real systems is fine; the JD's objection is specifically to
    # academic-only, no-deployment backgrounds.
    career_text = " ".join(e.description.lower() for e in candidate.career_history)
    deployment_terms = ["production", "shipped", "deployed", "real users", "scale", "users"]
    return not any(term in career_text for term in deployment_terms)


def _notice_period_score(notice_days: int) -> tuple[float, str]:
    if notice_days <= JD.max_sensible_notice_days:
        return 1.0, f"{notice_days}-day notice period fits the JD's sub-30-day preference"
    # Soft linear falloff from 30 to 150 days (dataset's observed max).
    excess = notice_days - JD.max_sensible_notice_days
    score = max(0.3, 1.0 - excess / 150)
    return score, f"{notice_days}-day notice period exceeds the JD's sub-30-day preference"


def score_career_fit(candidate: Candidate) -> CareerFitResult:
    exp_score, exp_frag = _experience_score(candidate.years_of_experience)
    edu_score, edu_frag = _education_score(candidate)
    loc_score, loc_frag = _location_score(candidate)
    consulting_only = _consulting_only(candidate)
    pure_research = _pure_research_signal(candidate)
    notice_score, notice_frag = _notice_period_score(candidate.signals.notice_period_days)

    fragments = [exp_frag, edu_frag, loc_frag, notice_frag]
    if consulting_only:
        fragments.append("entire career has been at consulting/services firms (TCS/Infosys/Wipro-type)")
    if pure_research:
        fragments.append("title suggests academic/research-only background with no clear production deployment")

    return CareerFitResult(
        experience_score=exp_score,
        education_score=edu_score,
        location_score=loc_score,
        consulting_only_flag=consulting_only,
        pure_research_flag=pure_research,
        notice_period_score=notice_score,
        explanation_fragments=fragments,
    )
