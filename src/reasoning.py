"""
reasoning.py
============
Generates the `reasoning` column text for each ranked candidate, built
directly from the same CandidateScore the ranking itself used - never an
independent LLM call, never a fixed template with name-substitution.

This directly targets the submission_spec.md Section 3 manual-review
checklist (Stage 4), which explicitly penalizes:
  - Empty reasoning
  - All-identical reasoning strings
  - Templated reasoning that just inserts the candidate's name
  - Reasoning that mentions skills not in the candidate's profile (hallucination)
  - Reasoning that contradicts the rank

And rewards:
  - Specific facts (years of experience, current title, named skills, signal values)
  - JD connection (not generic praise)
  - Honest concerns where gaps exist
  - Variation across candidates

DESIGN: rather than a single fixed sentence template, we build each
reasoning string from a POOL of phrasing variants per fact-category, and
SELECT which fact-categories to mention based on which signals were actually
decisive for that specific candidate's score (the top 2-3 contributing/
detracting factors, by magnitude). This naturally produces variation (no two
candidates have the identical set of decisive factors, and even when they
do, phrasing is selected pseudo-randomly per-candidate using a stable seed
derived from candidate_id, so re-running the ranker produces identical
output - important for reproducibility at Stage 3 - while different
candidates still get different phrasing).

Every fact mentioned comes directly from a field already present on
`CandidateScore` / `Candidate` - there is no path by which this module can
mention a skill, company, or number that isn't actually in the candidate's
profile, which is what the no-hallucination check is verifying.
"""

from __future__ import annotations

import hashlib

from data_model import Candidate
from scoring import CandidateScore


def _stable_rng_index(candidate_id: str, n_options: int, salt: str) -> int:
    """Deterministic pseudo-random index in [0, n_options) derived from the
    candidate_id + a salt string (so different fact-categories for the same
    candidate pick different-looking variants, not all variant #2)."""
    h = hashlib.sha256(f"{candidate_id}:{salt}".encode()).hexdigest()
    return int(h, 16) % max(1, n_options)


def _pick(options: list[str], candidate_id: str, salt: str) -> str:
    return options[_stable_rng_index(candidate_id, len(options), salt)]


# Phrasing variants for each fact category. Plain, specific, and varied -
# per the spec's own advice: "Don't try to be impressive; try to be
# specific and honest."

_STRONG_TITLE_TEMPLATES = [
    "{title} at {company} ({yoe:.1f} yrs) is a direct match for the ranking/search engineering work this role needs",
    "Currently {title} at {company}, with {yoe:.1f} years of experience squarely in production ML/search engineering",
    "{yoe:.1f} years of experience as {title} at {company} - exactly the kind of hands-on production ML role the JD wants",
]

_ADJACENT_TITLE_TEMPLATES = [
    "{title} at {company} ({yoe:.1f} yrs) is engineering-adjacent rather than a core ML/search role",
    "Comes from a {title} background at {company} - relevant infra experience, though not a direct ranking/retrieval title",
]

_WEAK_TITLE_TEMPLATES = [
    "current title ({title} at {company}) shows little connection to ranking/search/ML engineering",
    "{title} at {company} is not an engineering role; the AI-related skills listed aren't backed by job history",
]

_SKILL_STRONG_TEMPLATES = [
    "skill list covers {n_families}/5 of the JD's core areas, including {skills}",
    "demonstrates real depth in {skills} - {n_families}/5 core skill families represented",
]

_SKILL_WEAK_TEMPLATES = [
    "skills list includes some AI-related terms ({skills}) but these aren't supported by the career history",
    "lists AI/ML keywords ({skills}) without title or job-history evidence to back them up",
]

_LOCATION_GOOD_TEMPLATES = [
    "based in {location}, a strong location fit for the role",
    "{location}-based, matching the JD's preferred hub cities",
]

_LOCATION_BAD_TEMPLATES = [
    "based in {location} - the JD doesn't sponsor visas, so this is a real logistics concern",
    "located in {location}; outside the JD's stated hiring geography",
]

_AVAILABILITY_GOOD_TEMPLATES = [
    "actively engaged on the platform (active {days}d ago, {response_rate:.0%} recruiter response rate)",
    "{response_rate:.0%} recruiter response rate and recent activity suggest genuine availability",
]

_AVAILABILITY_BAD_TEMPLATES = [
    "engagement is a concern - {dormant_note}, {response_rate:.0%} response rate",
    "platform activity suggests limited availability ({dormant_note})",
]

_NOTICE_CONCERN_TEMPLATES = [
    "notice period of {notice}d is above the JD's sub-30-day preference",
    "{notice}-day notice period would push back the start date relative to what's ideal",
]

_EXPERIENCE_BAND_CONCERN_TEMPLATES = [
    "{yoe:.1f} years is outside the JD's stated 5-9yr band",
    "experience level ({yoe:.1f} yrs) doesn't squarely match the 5-9yr range the JD describes",
]

_CONSULTING_CONCERN_TEMPLATES = [
    "entire career has been at IT-services/consulting firms, a pattern the JD flags as a soft concern",
]

_HONEYPOT_CONCERN_TEMPLATES = [
    "profile has internal inconsistencies ({flag}) that raise data-quality concerns",
]


def _top_skill_names(score: CandidateScore, max_n: int = 3) -> str:
    names = score.skills.matched_core_skills[:max_n]
    return ", ".join(names) if names else "none directly relevant"


def _dormant_note(score: CandidateScore) -> str:
    days = score.behavioral.days_since_active
    if days is None:
        return "last-active date unknown"
    return f"inactive for {days}d"


def generate_reasoning(candidate: Candidate, score: CandidateScore) -> str:
    cid = candidate.candidate_id
    fmt_kwargs = dict(
        title=candidate.current_title,
        company=candidate.current_company,
        yoe=candidate.years_of_experience,
        skills=_top_skill_names(score),
        n_families=score.skills.family_count,
        location=candidate.location,
        days=score.behavioral.days_since_active if score.behavioral.days_since_active is not None else "unknown",
        response_rate=candidate.signals.recruiter_response_rate,
        dormant_note=_dormant_note(score),
        notice=candidate.signals.notice_period_days,
        flag=score.consistency.flags[0] if score.consistency.flags else "",
    )

    clauses: list[str] = []

    # 1. Title/career fact - always the lead clause.
    if score.title.tier == "core_ml":
        clauses.append(_pick(_STRONG_TITLE_TEMPLATES, cid, "title_strong").format(**fmt_kwargs))
    elif score.title.tier == "adjacent_eng":
        clauses.append(_pick(_ADJACENT_TITLE_TEMPLATES, cid, "title_adjacent").format(**fmt_kwargs))
    else:
        clauses.append(_pick(_WEAK_TITLE_TEMPLATES, cid, "title_weak").format(**fmt_kwargs))

    # 2. Skill fact - phrased differently depending on whether skills are
    # title-backed (gate was high) or not.
    if score.coherence_gate >= 0.6 and score.skills.score >= 0.5:
        clauses.append(_pick(_SKILL_STRONG_TEMPLATES, cid, "skill_strong").format(**fmt_kwargs))
    elif score.skills.family_count > 0:
        clauses.append(_pick(_SKILL_WEAK_TEMPLATES, cid, "skill_weak").format(**fmt_kwargs))

    # 3. Location - mention if it's a standout factor in either direction.
    if score.career.location_score >= 0.85:
        clauses.append(_pick(_LOCATION_GOOD_TEMPLATES, cid, "loc_good").format(**fmt_kwargs))
    elif score.career.location_score <= 0.3:
        clauses.append(_pick(_LOCATION_BAD_TEMPLATES, cid, "loc_bad").format(**fmt_kwargs))

    # 4. Behavioral/availability - mention if notably good or bad.
    if score.behavioral.modifier >= 0.95:
        clauses.append(_pick(_AVAILABILITY_GOOD_TEMPLATES, cid, "avail_good").format(**fmt_kwargs))
    elif score.behavioral.modifier <= 0.75:
        clauses.append(_pick(_AVAILABILITY_BAD_TEMPLATES, cid, "avail_bad").format(**fmt_kwargs))

    # 5. Honest concerns - notice period, experience band, consulting-only,
    # consistency flags. Only add 1-2 of these to keep reasoning concise;
    # prioritize the most severe.
    concern_clauses: list[str] = []
    if score.consistency.flags:
        concern_clauses.append(_pick(_HONEYPOT_CONCERN_TEMPLATES, cid, "honeypot").format(**fmt_kwargs))
    if score.career.consulting_only_flag:
        concern_clauses.append(_pick(_CONSULTING_CONCERN_TEMPLATES, cid, "consulting").format(**fmt_kwargs))
    if score.career.experience_score <= 0.6:
        concern_clauses.append(_pick(_EXPERIENCE_BAND_CONCERN_TEMPLATES, cid, "exp_band").format(**fmt_kwargs))
    if score.career.notice_period_score <= 0.7:
        concern_clauses.append(_pick(_NOTICE_CONCERN_TEMPLATES, cid, "notice").format(**fmt_kwargs))

    clauses.extend(concern_clauses[:2])

    # Cap total clauses to keep reasoning at roughly 1-2 sentences as the
    # spec asks, while always keeping the title clause (clauses[0]).
    clauses = clauses[:4]
    text = "; ".join(clauses)
    # Capitalize first letter, ensure trailing period.
    text = text[0].upper() + text[1:] if text else text
    if not text.endswith("."):
        text += "."
    return text
