"""
jd_profile.py
=============
Structured encoding of the Redrob "Senior AI Engineer — Founding Team" job description.

Why this exists as a separate module (and not inline constants in the scorer):
the JD itself explicitly tells us NOT to keyword-match, but to reason about what
it actually needs. To make that reasoning auditable and defensible (Stage 5:
"defend your work"), every requirement, weight, and disqualifier below traces
directly to a sentence in job_description.md. Anyone reviewing this file can
check it against the JD line by line.

This module has NO logic — it is pure declarative data. All scoring logic lives
in scoring.py and consumes this as configuration.
"""

from dataclasses import dataclass, field


# ---------------------------------------------------------------------------
# Core skill taxonomy
# ---------------------------------------------------------------------------
# The JD says: "the specific tech doesn't matter; the operational experience
# does." So we don't treat these as a checklist to tick off — we treat them as
# a *vocabulary* for the semantic-similarity layer, and as input to the
# title-coherence check (does the person's actual job history involve this
# domain, or did they just list the words?).

MUST_HAVE_SKILL_FAMILIES = {
    "embeddings_retrieval": [
        "Embeddings", "Sentence Transformers", "Vector Search", "Semantic Search",
        "Hugging Face Transformers", "Vector Representations", "Text Encoders",
        "Information Retrieval", "Information Retrieval Systems",
    ],
    "vector_db_hybrid_search": [
        "FAISS", "Pinecone", "Qdrant", "Weaviate", "Milvus", "pgvector",
        "OpenSearch", "Elasticsearch", "BM25", "Search Infrastructure",
        "Search Backend", "Indexing Algorithms", "Search & Discovery",
    ],
    "ranking_eval": [
        "Learning to Rank", "Ranking Systems", "Recommendation Systems",
        "Content Matching", "NDCG", "MRR", "MAP",
    ],
    "llm_genai": [
        "LLMs", "RAG", "LangChain", "LlamaIndex", "Haystack", "Prompt Engineering",
        "Fine-tuning LLMs", "Model Adaptation", "Open-source ML libraries",
    ],
    "core_ml": [
        "Machine Learning", "Deep Learning", "PyTorch", "TensorFlow",
        "scikit-learn", "NLP", "Natural Language Processing",
    ],
}

# Flattened set for fast lookup.
ALL_CORE_AI_SKILLS = {s for fam in MUST_HAVE_SKILL_FAMILIES.values() for s in fam}

# JD: "Things we'd like you to have but won't reject you for"
NICE_TO_HAVE_SKILLS = [
    "LoRA", "QLoRA", "PEFT",                  # fine-tuning (LoRA/QLoRA/PEFT)
    "MLflow", "Kubeflow", "Weights & Biases", "BentoML", "MLOps",  # infra adjacency
]

PYTHON_SKILL_NAME = "Python"  # JD: "Strong Python. Yes really, we care about code quality."


# ---------------------------------------------------------------------------
# Title taxonomy — used for title/role coherence scoring
# ---------------------------------------------------------------------------
# This is the single most important signal in the whole system. The dataset's
# dominant trap (~5.7K candidates) is a non-technical/non-ML title padded with
# AI buzzwords in the skills list. The JD itself says this explicitly:
# "A candidate who has all the AI keywords listed as skills but whose title
# is 'Marketing Manager' is not a fit, no matter how perfect their skill list
# looks." Title coherence is therefore weighted heavily and multiplicatively,
# not just additively, in the final score.

TITLE_TIER_CORE_ML = [
    # Titles whose day job IS the thing the JD wants: ranking/retrieval/ML in prod.
    "ml engineer", "machine learning engineer", "applied ml engineer",
    "ai engineer", "ai research engineer", "senior ai engineer", "lead ai engineer",
    "junior ml engineer", "senior machine learning engineer",
    "staff machine learning engineer", "data scientist", "senior data scientist",
    "applied scientist", "senior applied scientist", "computer vision engineer",
    "recommendation systems engineer", "search engineer", "ai specialist",
]

TITLE_TIER_ADJACENT_ENG = [
    # Real software/data engineers — JD explicitly says backend/data-infra
    # experience with ML adjacency is plausible and worth a fair look, since
    # the JD wants people who "understood retrieval and ranking before it
    # became fashionable" — i.e., production engineering chops matter more
    # than the job title literally containing "AI".
    "backend engineer", "data engineer", "senior data engineer",
    "analytics engineer", "data analyst", "software engineer",
    "senior software engineer", "senior software engineer (ml)",
    "full stack developer", "devops engineer", "cloud engineer",
]

TITLE_TIER_UNRELATED = [
    # Titles with essentially zero engineering/ML substance regardless of
    # what's in the skills list. This is the trap-detection tier.
    "business analyst", "hr manager", "mechanical engineer", "accountant",
    "project manager", "customer support", "operations manager",
    "content writer", "sales executive", "civil engineer", "graphic designer",
    "marketing manager", "java developer", ".net developer", "mobile developer",
    "frontend engineer", "qa engineer", "frontend developer",
]

# JD disqualifier: "people whose primary expertise is computer vision, speech,
# or robotics without significant NLP/IR exposure" — handled at scoring time
# by checking for NLP/IR/ranking-family skills alongside a CV/speech title,
# not encoded as a separate static list.


# ---------------------------------------------------------------------------
# Explicit disqualifiers / negative signals from the JD text
# ---------------------------------------------------------------------------

CONSULTING_FIRMS = [
    "tcs", "infosys", "wipro", "accenture", "cognizant", "capgemini",
    "tech mahindra", "hcl", "mindtree", "ltimindtree",
]
# JD: "People who have only worked at consulting firms ... in their entire
# career" are a soft no — BUT "if you're currently at one of these companies
# but have prior product-company experience, that's fine." So this is scored
# as: penalize only if EVERY career_history entry is at a firm in this list.

PURE_RESEARCH_SIGNAL_TERMS = ["research scientist", "research fellow", "postdoctoral", "academic"]
# JD: pure academic/research-only background with no production deployment
# is an explicit disqualifier. We don't have a "research lab" flag in the
# schema, so this is approximated via title text + absence of any
# production/deployment language in career_history descriptions.

LANGCHAIN_TUTORIAL_SIGNAL = [
    "langchain", "openai api", "online course", "side project", "exploring how",
    "experimenting with", "taking online courses",
]
# JD: "your 'AI experience' consists primarily of recent (<12mo) projects using
# LangChain to call OpenAI" is a soft disqualifier UNLESS backed by substantial
# pre-LLM-era ML production experience. We detect the *aspirational/learning*
# framing in summary/description text (see scoring.py) rather than penalizing
# LangChain usage itself, since genuine practitioners use LangChain too.


# ---------------------------------------------------------------------------
# Location / logistics fit
# ---------------------------------------------------------------------------

PREFERRED_LOCATIONS = ["pune", "noida"]
WELCOME_LOCATIONS = ["hyderabad", "pune", "mumbai", "delhi", "ncr", "noida", "gurgaon", "gurugram"]
# JD: "Candidates in Hyderabad, Pune, Mumbai, Delhi NCR welcome to apply.
# Outside India: case-by-case, but we don't sponsor work visas."

MAX_SENSIBLE_NOTICE_DAYS = 30
# JD: "We'd love sub-30-day notice. We can buy out up to 30 days. 30+ day
# notice candidates are still in scope but the bar gets higher." -> soft
# penalty above 30, not a hard cutoff.


# ---------------------------------------------------------------------------
# Experience band
# ---------------------------------------------------------------------------

EXPERIENCE_BAND = (5, 9)          # JD literal range
EXPERIENCE_BAND_SOFT_MARGIN = 2.0  # JD: "we'll seriously consider candidates
# outside the band if other signals are strong" -> soft falloff, not a cliff.

IDEAL_BAND = (6, 8)  # JD "how to read between the lines": "6-8 years total
# experience, of which 4-5 are in applied ML/AI roles"


# ---------------------------------------------------------------------------
# Job description text used for the semantic-similarity layer
# ---------------------------------------------------------------------------
# This is the natural-language core of the JD distilled to the requirements
# that should drive *semantic* (embedding/TF-IDF) similarity against a
# candidate's career narrative. We deliberately exclude the meta-commentary
# ("let's be honest about this role", culture-fit prose) since that's not
# something a candidate's profile could ever semantically match against —
# including it would just add noise to the similarity signal.

JD_SEMANTIC_TEXT = """
Senior AI Engineer owning the intelligence layer of a talent platform: ranking,
retrieval, and matching systems that decide what recruiters see when they search
for candidates and what candidates see when they search for roles. Production
experience with embeddings-based retrieval systems deployed to real users,
handling embedding drift, index refresh, and retrieval-quality regression in
production. Production experience with vector databases or hybrid search
infrastructure. Strong Python and code quality. Hands-on experience designing
evaluation frameworks for ranking systems: NDCG, MRR, MAP, offline-to-online
correlation, A/B test interpretation. Has shipped at least one end-to-end
ranking, search, or recommendation system to real users at meaningful scale.
Strong opinions about retrieval (hybrid vs dense), evaluation (offline vs
online), and LLM integration (when to fine-tune vs prompt), grounded in systems
actually built. Scrappy product-engineering attitude willing to ship a working
ranker quickly even when the underlying ML is suboptimal. Audits existing BM25
and rule-based scoring systems and identifies the highest-leverage improvements.
Mentors engineers and drives long-term architecture for candidate-JD matching
at scale.
""".strip()


@dataclass(frozen=True)
class JDProfile:
    """Single import surface for all JD-derived configuration."""
    must_have_skill_families: dict = field(default_factory=lambda: MUST_HAVE_SKILL_FAMILIES)
    all_core_ai_skills: frozenset = field(default_factory=lambda: frozenset(ALL_CORE_AI_SKILLS))
    nice_to_have_skills: list = field(default_factory=lambda: NICE_TO_HAVE_SKILLS)
    title_tier_core_ml: list = field(default_factory=lambda: TITLE_TIER_CORE_ML)
    title_tier_adjacent_eng: list = field(default_factory=lambda: TITLE_TIER_ADJACENT_ENG)
    title_tier_unrelated: list = field(default_factory=lambda: TITLE_TIER_UNRELATED)
    consulting_firms: list = field(default_factory=lambda: CONSULTING_FIRMS)
    pure_research_terms: list = field(default_factory=lambda: PURE_RESEARCH_SIGNAL_TERMS)
    langchain_tutorial_terms: list = field(default_factory=lambda: LANGCHAIN_TUTORIAL_SIGNAL)
    preferred_locations: list = field(default_factory=lambda: PREFERRED_LOCATIONS)
    welcome_locations: list = field(default_factory=lambda: WELCOME_LOCATIONS)
    max_sensible_notice_days: int = MAX_SENSIBLE_NOTICE_DAYS
    experience_band: tuple = EXPERIENCE_BAND
    experience_band_soft_margin: float = EXPERIENCE_BAND_SOFT_MARGIN
    ideal_band: tuple = IDEAL_BAND
    jd_semantic_text: str = JD_SEMANTIC_TEXT


JD = JDProfile()
