"""Regression tests for scoring.py's most important ranking safeguards."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from data_model import parse_candidate
from scoring import score_candidate


def _candidate(
    *,
    candidate_id: str,
    current_title: str,
    current_company: str = "Acme Search",
    years_of_experience: float = 6.5,
    duration_months: int = 48,
    notice_period_days: int = 30,
    expert_skill_duration_months: int = 30,
):
    return parse_candidate(
        {
            "candidate_id": candidate_id,
            "profile": {
                "anonymized_name": "Test User",
                "headline": current_title,
                "summary": "Built retrieval systems and ranking models for production search.",
                "location": "Pune, Maharashtra",
                "country": "India",
                "years_of_experience": years_of_experience,
                "current_title": current_title,
                "current_company": current_company,
                "current_company_size": "51-200",
                "current_industry": "AI/ML",
            },
            "career_history": [
                {
                    "company": current_company,
                    "title": current_title,
                    "start_date": "2022-01-01",
                    "end_date": None,
                    "duration_months": duration_months,
                    "is_current": True,
                    "industry": "AI/ML",
                    "company_size": "51-200",
                    "description": (
                        "Shipped retrieval and ranking systems in production, "
                        "improved search relevance, and supported millions of users."
                    ),
                }
            ],
            "education": [
                {
                    "institution": "Test Institute",
                    "degree": "B.Tech",
                    "field_of_study": "Computer Science",
                    "start_year": 2014,
                    "end_year": 2018,
                    "grade": None,
                    "tier": "tier_1",
                }
            ],
            "skills": [
                {"name": "Python", "proficiency": "advanced", "endorsements": 5, "duration_months": 48},
                {"name": "Embeddings", "proficiency": "advanced", "endorsements": 4, "duration_months": 30},
                {"name": "Vector Search", "proficiency": "advanced", "endorsements": 4, "duration_months": 24},
                {"name": "Learning to Rank", "proficiency": "advanced", "endorsements": 3, "duration_months": 18},
                {"name": "LLMs", "proficiency": "intermediate", "endorsements": 2, "duration_months": 12},
                {
                    "name": "Machine Learning",
                    "proficiency": "expert",
                    "endorsements": 6,
                    "duration_months": expert_skill_duration_months,
                },
            ],
            "certifications": [],
            "languages": [],
            "redrob_signals": {
                "profile_completeness_score": 90,
                "signup_date": "2025-01-01",
                "last_active_date": "2026-05-25",
                "open_to_work_flag": True,
                "profile_views_received_30d": 10,
                "applications_submitted_30d": 2,
                "recruiter_response_rate": 0.8,
                "avg_response_time_hours": 12,
                "skill_assessment_scores": {},
                "connection_count": 100,
                "endorsements_received": 5,
                "notice_period_days": notice_period_days,
                "expected_salary_range_inr_lpa": {"min": 20, "max": 30},
                "preferred_work_mode": "hybrid",
                "willing_to_relocate": True,
                "github_activity_score": 50,
                "search_appearance_30d": 5,
                "saved_by_recruiters_30d": 1,
                "interview_completion_rate": 0.9,
                "offer_acceptance_rate": 0.8,
                "verified_email": True,
                "verified_phone": True,
                "linkedin_connected": True,
            },
        }
    )


def test_title_coherence_gate_rewards_real_ml_titles():
    strong_title = _candidate(candidate_id="CAND_STRONG", current_title="ML Engineer")
    weak_title = _candidate(candidate_id="CAND_WEAK", current_title="Operations Manager")

    strong_score = score_candidate(strong_title, semantic_score=0.8)
    weak_score = score_candidate(weak_title, semantic_score=0.8)

    assert strong_score.skills.score == weak_score.skills.score
    assert strong_score.coherence_gate > weak_score.coherence_gate
    assert strong_score.final_score > weak_score.final_score


def test_consistency_discount_penalizes_implausible_profiles():
    consistent = _candidate(candidate_id="CAND_OK", current_title="ML Engineer")
    inconsistent = _candidate(
        candidate_id="CAND_BAD",
        current_title="ML Engineer",
        years_of_experience=14.0,
        duration_months=10,
        expert_skill_duration_months=3,
    )

    consistent_score = score_candidate(consistent, semantic_score=0.8)
    inconsistent_score = score_candidate(inconsistent, semantic_score=0.8)

    assert inconsistent_score.consistency.consistency_score < consistent_score.consistency.consistency_score
    assert inconsistent_score.final_score < consistent_score.final_score
