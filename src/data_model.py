"""
data_model.py
=============
Typed candidate representation + a streaming JSONL loader.

We use slots-based dataclasses rather than raw dicts for two reasons:
1. Typos in field access become AttributeErrors immediately instead of silent
   None-returns from dict.get() three modules away.
2. At 100K rows x ~5KB of JSON each, raw dict-of-dicts in a list is fine
   memory-wise (~500MB), but slotted dataclasses cut per-object overhead
   noticeably, which matters under the 16GB ceiling once we also hold
   feature matrices, TF-IDF matrices, and embeddings in memory simultaneously.

The loader streams the JSONL file line-by-line rather than json.load()-ing the
whole array, since the raw file may be the 465MB candidates.jsonl OR the
52MB gzipped variant referenced in the README - we support both.
"""

from __future__ import annotations

import gzip
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterator


@dataclass(slots=True)
class CareerEntry:
    company: str
    title: str
    start_date: str | None
    end_date: str | None
    duration_months: int
    is_current: bool
    industry: str
    company_size: str
    description: str


@dataclass(slots=True)
class EducationEntry:
    institution: str
    degree: str
    field_of_study: str
    start_year: int
    end_year: int
    grade: str | None
    tier: str


@dataclass(slots=True)
class SkillEntry:
    name: str
    proficiency: str
    endorsements: int
    duration_months: int


@dataclass(slots=True)
class RedrobSignals:
    profile_completeness_score: float
    signup_date: str
    last_active_date: str
    open_to_work_flag: bool
    profile_views_received_30d: int
    applications_submitted_30d: int
    recruiter_response_rate: float
    avg_response_time_hours: float
    skill_assessment_scores: dict
    connection_count: int
    endorsements_received: int
    notice_period_days: int
    expected_salary_min_lpa: float
    expected_salary_max_lpa: float
    preferred_work_mode: str
    willing_to_relocate: bool
    github_activity_score: float
    search_appearance_30d: int
    saved_by_recruiters_30d: int
    interview_completion_rate: float
    offer_acceptance_rate: float
    verified_email: bool
    verified_phone: bool
    linkedin_connected: bool


@dataclass(slots=True)
class Candidate:
    candidate_id: str
    anonymized_name: str
    headline: str
    summary: str
    location: str
    country: str
    years_of_experience: float
    current_title: str
    current_company: str
    current_company_size: str
    current_industry: str
    career_history: list[CareerEntry]
    education: list[EducationEntry]
    skills: list[SkillEntry]
    certifications: list[dict]
    languages: list[dict]
    signals: RedrobSignals


def _parse_career(raw: list[dict]) -> list[CareerEntry]:
    return [
        CareerEntry(
            company=c.get("company", ""),
            title=c.get("title", ""),
            start_date=c.get("start_date"),
            end_date=c.get("end_date"),
            duration_months=int(c.get("duration_months", 0) or 0),
            is_current=bool(c.get("is_current", False)),
            industry=c.get("industry", ""),
            company_size=c.get("company_size", ""),
            description=c.get("description", "") or "",
        )
        for c in raw
    ]


def _parse_education(raw: list[dict]) -> list[EducationEntry]:
    return [
        EducationEntry(
            institution=e.get("institution", ""),
            degree=e.get("degree", ""),
            field_of_study=e.get("field_of_study", ""),
            start_year=int(e.get("start_year", 0) or 0),
            end_year=int(e.get("end_year", 0) or 0),
            grade=e.get("grade"),
            tier=e.get("tier", "unknown"),
        )
        for e in raw
    ]


def _parse_skills(raw: list[dict]) -> list[SkillEntry]:
    return [
        SkillEntry(
            name=s.get("name", ""),
            proficiency=s.get("proficiency", "beginner"),
            endorsements=int(s.get("endorsements", 0) or 0),
            duration_months=int(s.get("duration_months", 0) or 0),
        )
        for s in raw
    ]


def _parse_signals(raw: dict) -> RedrobSignals:
    sal = raw.get("expected_salary_range_inr_lpa", {}) or {}
    return RedrobSignals(
        profile_completeness_score=float(raw.get("profile_completeness_score", 0) or 0),
        signup_date=raw.get("signup_date", ""),
        last_active_date=raw.get("last_active_date", ""),
        open_to_work_flag=bool(raw.get("open_to_work_flag", False)),
        profile_views_received_30d=int(raw.get("profile_views_received_30d", 0) or 0),
        applications_submitted_30d=int(raw.get("applications_submitted_30d", 0) or 0),
        recruiter_response_rate=float(raw.get("recruiter_response_rate", 0) or 0),
        avg_response_time_hours=float(raw.get("avg_response_time_hours", 0) or 0),
        skill_assessment_scores=raw.get("skill_assessment_scores", {}) or {},
        connection_count=int(raw.get("connection_count", 0) or 0),
        endorsements_received=int(raw.get("endorsements_received", 0) or 0),
        notice_period_days=int(raw.get("notice_period_days", 0) or 0),
        expected_salary_min_lpa=float(sal.get("min", 0) or 0),
        expected_salary_max_lpa=float(sal.get("max", 0) or 0),
        preferred_work_mode=raw.get("preferred_work_mode", "flexible"),
        willing_to_relocate=bool(raw.get("willing_to_relocate", False)),
        github_activity_score=float(raw.get("github_activity_score", -1) or -1),
        search_appearance_30d=int(raw.get("search_appearance_30d", 0) or 0),
        saved_by_recruiters_30d=int(raw.get("saved_by_recruiters_30d", 0) or 0),
        interview_completion_rate=float(raw.get("interview_completion_rate", 0) or 0),
        offer_acceptance_rate=float(raw.get("offer_acceptance_rate", -1) or -1),
        verified_email=bool(raw.get("verified_email", False)),
        verified_phone=bool(raw.get("verified_phone", False)),
        linkedin_connected=bool(raw.get("linkedin_connected", False)),
    )


def parse_candidate(raw: dict) -> Candidate:
    p = raw["profile"]
    return Candidate(
        candidate_id=raw["candidate_id"],
        anonymized_name=p.get("anonymized_name", ""),
        headline=p.get("headline", ""),
        summary=p.get("summary", "") or "",
        location=p.get("location", ""),
        country=p.get("country", ""),
        years_of_experience=float(p.get("years_of_experience", 0) or 0),
        current_title=p.get("current_title", ""),
        current_company=p.get("current_company", ""),
        current_company_size=p.get("current_company_size", ""),
        current_industry=p.get("current_industry", ""),
        career_history=_parse_career(raw.get("career_history", [])),
        education=_parse_education(raw.get("education", [])),
        skills=_parse_skills(raw.get("skills", [])),
        certifications=raw.get("certifications", []) or [],
        languages=raw.get("languages", []) or [],
        signals=_parse_signals(raw.get("redrob_signals", {})),
    )


def _open_text(path: Path):
    if path.suffix == ".gz":
        return gzip.open(path, "rt", encoding="utf-8")
    return open(path, "r", encoding="utf-8")


def iter_candidates(path: str | Path) -> Iterator[Candidate]:
    """Stream candidates one at a time. Memory-safe for 100K+ rows."""
    path = Path(path)
    with _open_text(path) as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            yield parse_candidate(json.loads(line))


def load_candidates(path: str | Path) -> list[Candidate]:
    """Load all candidates into memory as a list. ~100K rows fits well
    within the 16GB budget with slotted dataclasses (tested: see tests/)."""
    return list(iter_candidates(path))
