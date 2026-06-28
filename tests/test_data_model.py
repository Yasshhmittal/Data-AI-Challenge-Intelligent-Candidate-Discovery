"""Quick sanity tests for data_model.py. Run with: python -m pytest tests/ -q"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from data_model import iter_candidates, parse_candidate

CANDIDATES_PATH = Path(__file__).resolve().parent.parent / "data" / "candidates.jsonl"


def test_parse_single_record():
    raw = {
        "candidate_id": "CAND_0000001",
        "profile": {
            "anonymized_name": "Test User", "headline": "Engineer", "summary": "x",
            "location": "Pune, Maharashtra", "country": "India", "years_of_experience": 6.5,
            "current_title": "ML Engineer", "current_company": "Acme", "current_company_size": "51-200",
            "current_industry": "AI/ML",
        },
        "career_history": [{
            "company": "Acme", "title": "ML Engineer", "start_date": "2020-01-01", "end_date": None,
            "duration_months": 60, "is_current": True, "industry": "AI/ML", "company_size": "51-200",
            "description": "Built things.",
        }],
        "education": [],
        "skills": [{"name": "PyTorch", "proficiency": "advanced", "endorsements": 5, "duration_months": 30}],
        "certifications": [],
        "languages": [],
        "redrob_signals": {
            "profile_completeness_score": 80, "signup_date": "2025-01-01", "last_active_date": "2026-05-01",
            "open_to_work_flag": True, "profile_views_received_30d": 10, "applications_submitted_30d": 1,
            "recruiter_response_rate": 0.5, "avg_response_time_hours": 10, "skill_assessment_scores": {},
            "connection_count": 100, "endorsements_received": 5, "notice_period_days": 30,
            "expected_salary_range_inr_lpa": {"min": 20, "max": 30}, "preferred_work_mode": "hybrid",
            "willing_to_relocate": True, "github_activity_score": 50, "search_appearance_30d": 5,
            "saved_by_recruiters_30d": 1, "interview_completion_rate": 0.8, "offer_acceptance_rate": -1,
            "verified_email": True, "verified_phone": True, "linkedin_connected": True,
        },
    }
    c = parse_candidate(raw)
    assert c.candidate_id == "CAND_0000001"
    assert c.years_of_experience == 6.5
    assert len(c.skills) == 1
    assert c.skills[0].name == "PyTorch"
    assert c.signals.expected_salary_min_lpa == 20


def test_stream_real_file_if_present():
    if not CANDIDATES_PATH.exists():
        return  # dataset not bundled in repo; skip in CI without data
    n = 0
    for c in iter_candidates(CANDIDATES_PATH):
        assert c.candidate_id.startswith("CAND_")
        n += 1
        if n >= 100:
            break
    assert n == 100
