"""
behavioral_signals.py
======================
Scores Redrob platform engagement/availability signals as a MULTIPLIER on top
of skill/career fit, per the JD's explicit instruction:

    "Your ranking system should also weigh behavioral signals - a perfect-on-
    paper candidate who hasn't logged in for 6 months and has a 5% recruiter
    response rate is, for hiring purposes, not actually available. Down-weight
    them appropriately."

This is deliberately a SEPARATE, bounded modifier (not folded additively into
the main fit score) so that a candidate's hire-ability signal can meaningfully
discount an otherwise-strong profile without ever being able to make a weak
profile look strong. A perfectly engaged Graphic Designer should never
outrank a dormant-but-excellent ML engineer - the modifier only scales an
already-computed fit score, it never substitutes for one.

The 23 redrob_signals fields are grouped into three sub-signals:
  - Availability: open_to_work_flag, recency of last_active_date, notice period
    (notice period is ALSO scored in career_fit.py for JD-band fit; here we
    care about it only as evidence of genuine job-seeking intent alongside
    other signals, with a much smaller weight, to avoid double-counting).
  - Responsiveness: recruiter_response_rate, avg_response_time_hours,
    interview_completion_rate.
  - Engagement/trust: profile_completeness_score, verified_email/phone,
    linkedin_connected, applications_submitted_30d.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime

from data_model import Candidate

# The dataset's last_active_date values top out around 2026-05 (see
# docs/data_exploration_notes.md). We use a reference date slightly after
# that observed max so "recency" is computed consistently regardless of the
# wall-clock date the ranker happens to run on. This is intentionally NOT
# datetime.now(): a candidate's recency relative to the dataset's own
# internal clock is the only thing that's meaningful here, since the dataset
# is synthetic and dated in mid-2026 regardless of when we run the ranker.
REFERENCE_DATE = date(2026, 6, 1)


def _parse_date(s: str) -> date | None:
    try:
        return datetime.strptime(s, "%Y-%m-%d").date()
    except (ValueError, TypeError):
        return None


@dataclass(slots=True)
class BehavioralSignalResult:
    modifier: float                 # multiplicative factor, roughly 0.4-1.15
    availability_score: float       # 0-1
    responsiveness_score: float     # 0-1
    trust_score: float              # 0-1
    days_since_active: int | None
    is_dormant: bool                # >90 days inactive
    explanation_fragments: list[str]


def _availability_score(candidate: Candidate) -> tuple[float, int | None, bool, str]:
    sig = candidate.signals
    last_active = _parse_date(sig.last_active_date)
    days_since_active = (REFERENCE_DATE - last_active).days if last_active else None

    if days_since_active is None:
        recency_score = 0.5  # unknown - neutral, don't punish missing data harshly
        recency_frag = "last-active date unavailable"
    elif days_since_active <= 14:
        recency_score = 1.0
        recency_frag = f"active on Redrob {days_since_active}d ago"
    elif days_since_active <= 30:
        recency_score = 0.9
        recency_frag = f"active on Redrob {days_since_active}d ago"
    elif days_since_active <= 60:
        recency_score = 0.7
        recency_frag = f"last active {days_since_active}d ago"
    elif days_since_active <= 90:
        recency_score = 0.5
        recency_frag = f"last active {days_since_active}d ago - slowing engagement"
    else:
        recency_score = 0.2
        recency_frag = f"dormant - last active {days_since_active}d ago"

    is_dormant = days_since_active is not None and days_since_active > 90

    open_flag_score = 1.0 if sig.open_to_work_flag else 0.5
    # Not actively flagged open-to-work isn't disqualifying (people get
    # approached passively too) but is a real, smaller signal than recency.

    score = 0.7 * recency_score + 0.3 * open_flag_score
    frag = recency_frag
    if not sig.open_to_work_flag:
        frag += "; not flagged open-to-work"
    return score, days_since_active, is_dormant, frag


def _responsiveness_score(candidate: Candidate) -> tuple[float, str]:
    sig = candidate.signals
    rr = sig.recruiter_response_rate  # 0-1
    # avg_response_time_hours: lower is better. Dataset observed range is
    # wide; treat <24h as excellent, >200h as poor, linear between.
    if sig.avg_response_time_hours <= 24:
        time_score = 1.0
    elif sig.avg_response_time_hours >= 200:
        time_score = 0.2
    else:
        time_score = 1.0 - 0.8 * (sig.avg_response_time_hours - 24) / (200 - 24)

    interview_score = sig.interview_completion_rate  # already 0-1

    score = 0.5 * rr + 0.25 * time_score + 0.25 * interview_score
    frag = f"recruiter response rate {rr:.0%}, avg reply time {sig.avg_response_time_hours:.0f}h"
    return max(0.0, min(1.0, score)), frag


def _trust_score(candidate: Candidate) -> tuple[float, str]:
    sig = candidate.signals
    completeness = sig.profile_completeness_score / 100.0
    verification = (int(sig.verified_email) + int(sig.verified_phone) + int(sig.linkedin_connected)) / 3.0
    score = 0.6 * completeness + 0.4 * verification
    frag = f"{sig.profile_completeness_score:.0f}% profile completeness"
    return max(0.0, min(1.0, score)), frag


def score_behavioral_signals(candidate: Candidate) -> BehavioralSignalResult:
    availability, days_since_active, is_dormant, avail_frag = _availability_score(candidate)
    responsiveness, resp_frag = _responsiveness_score(candidate)
    trust, trust_frag = _trust_score(candidate)

    combined = 0.45 * availability + 0.35 * responsiveness + 0.20 * trust

    # Map combined [0,1] signal quality to a multiplier roughly in
    # [0.55, 1.10]. We deliberately keep the floor well above zero - even a
    # disengaged candidate might still be the best technical fit available
    # and shouldn't be erased from the ranking entirely, just discounted,
    # matching the JD's "down-weight them appropriately" (not "exclude").
    modifier = 0.55 + 0.55 * combined

    fragments = [avail_frag, resp_frag, trust_frag]

    return BehavioralSignalResult(
        modifier=modifier,
        availability_score=availability,
        responsiveness_score=responsiveness,
        trust_score=trust,
        days_since_active=days_since_active,
        is_dormant=is_dormant,
        explanation_fragments=fragments,
    )
