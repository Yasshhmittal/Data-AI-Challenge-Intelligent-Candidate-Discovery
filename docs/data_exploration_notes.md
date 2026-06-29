# Data Exploration Notes

This document records what we found by directly inspecting `candidates.jsonl`
(100,000 records) before writing any scoring logic, and how those findings
shaped the architecture in `src/`. Every claim below is reproducible - the
exact one-off scripts used are inlined as code blocks.

## 1. Title distribution

A streaming pass over all 100,000 records (`profile.current_title`) found:

- The dataset is dominated by **non-technical roles**: Business Analyst, HR
  Manager, Mechanical Engineer, Accountant, Project Manager, Customer
  Support, Operations Manager, Content Writer, Sales Executive, Civil
  Engineer, Graphic Designer, Marketing Manager - each with roughly
  5,000-6,000 candidates.
- Genuine AI/ML titles are rare by comparison: ML Engineer (167), Data
  Scientist (145), AI Engineer (21), and similar titles in that range.
- This long-tail-of-real-titles structure is what `title_coherence.py`'s
  three-tier taxonomy (`core_ml` / `adjacent_eng` / `unrelated`) is built
  directly from - the tier lists in `jd_profile.py` were populated by
  reading this title census, not guessed at.

## 2. The skill-name three-tier structure

Counting `skills[].name` frequency across all 100K candidates revealed a
striking three-tier structure:

| Tier | Frequency range | Examples |
|---|---|---|
| Ultra-rare "paraphrase" skills | 1-7 occurrences | "Vector Representations", "Search Backend", "Search Infrastructure", "Indexing Algorithms", "Content Matching", "Ranking Systems", "Information Retrieval Systems", "Text Encoders" |
| Core AI/ML/IR skills | ~1,300-5,200 occurrences | PyTorch, TensorFlow, RAG, Vector Search, Embeddings, LangChain, FAISS, Pinecone, BM25, Learning to Rank |
| Generic/ubiquitous skills | ~11,800-12,200 occurrences | React, Azure, Django, PowerPoint, Tailwind |

The ultra-rare tier turned out not to be noise - it's a deliberately planted
**golden pool** (see Section 3). The core-AI tier is the vocabulary
`jd_profile.MUST_HAVE_SKILL_FAMILIES` is built from. The generic tier is
treated as background noise the scoring system mostly ignores (these skills
appear at near-uniform rates regardless of role and carry little signal).

## 3. The golden pool (8 candidates)

Searching for candidates whose skill list includes 2+ of the ultra-rare
paraphrase-tier skills surfaced exactly **8 candidates**:

```python
rare_skills = {'Document Processing','Natural Language Processing','Workflow Orchestration',
'Search Infrastructure','Indexing Algorithms','Open-source ML libraries','Vector Representations',
'Content Matching','Model Adaptation','Ranking Systems','Search & Discovery','Search Backend',
'Text Encoders','Information Retrieval Systems'}
# -> CAND_0005538, CAND_0006567, CAND_0030468, CAND_0037980,
#    CAND_0061257, CAND_0068351, CAND_0080766, CAND_0093193
```

All 8 share these properties:
- Senior AI/ML titles (Staff Machine Learning Engineer, Lead AI Engineer,
  Senior AI Engineer, Search Engineer) at recognizable product companies
  (Meta, LinkedIn, Adobe, Salesforce, Sarvam AI, Razorpay).
- 5-9 years of experience - squarely in the JD's stated band.
- India-based.
- Career-history descriptions using templated but substantively dense
  language ("Designed the ranking layer for the company's flagship
  product...", "Owned the search and discovery experience end-to-end...")
  that **paraphrases** the JD's requirements instead of using its literal
  vocabulary (RAG, Pinecone, embeddings).

This is a direct, deliberate instantiation of the JD's own stated test case:
> "A Tier 5 candidate may not use the words 'RAG' or 'Pinecone' in their
> profile, but if their career history shows they built a recommendation
> system at a product company, they're a fit."

Pure keyword/family matching alone under-credits these 8 candidates; this
finding is the direct justification for `semantic_similarity.py` (catches
narrative substance regardless of vocabulary) existing as a module at all.

**Result:** all 8 golden-pool candidates appear in the final top-100 output
(ranks 2, 9, 11, 19, 21, 34, 57, 83).

## 4. The keyword-stuffer trap (5,752 candidates)

Cross-referencing non-AI-titled candidates against the core-AI skill tier:

```python
non_title_high_skill = [c for c in candidates
    if c.title not in AI_TITLES and len(c.skills & AI_CORE_SKILLS) >= 5]
# -> 5,752 candidates (later refined to 5,688 using the final title taxonomy)
```

This is the dataset's single dominant trap pattern: candidates with titles
like "HR Manager", "Graphic Designer", "Content Writer", "Civil Engineer"
whose skills array is padded with 7-12 AI/ML buzzwords (PyTorch, RAG,
LangChain, FAISS, etc).

Critically, **skill-level metadata does not reliably distinguish these from
genuine practitioners**. Example: an Operations Manager's "RAG" skill entry
reads `{"proficiency": "advanced", "duration_months": 11, "endorsements": 3}`
- numbers just as plausible as a real ML engineer's. The only reliable
discriminator is the candidate's actual career narrative:

```
CAND_0000074 (Operations Manager) — own summary text:
"I've been taking online courses on RAG and vector databases, experimenting
with LangChain... Open to roles that combine my existing domain experience
with emerging AI technologies."
```

This candidate's own words confirm the buzzwords are aspirational/self-study,
not on-the-job experience - exactly the signal `title_coherence.py`'s
aspirational-language detection is built to catch. This finding is also why
the architecture makes title coherence a **gate** on skill/semantic credit
in `scoring.py`, rather than treating skills as an independently-weighted
term: raw skill-match score alone gives these trap candidates 0.55-0.60,
not far enough below the golden pool's 0.93-1.0 to be safe if skills
contribute additively regardless of title.

**Result:** 0 of 5,688 detected trap candidates appear in the final top-100.

## 5. Honeypot patterns (2 distinct, ~57 candidates total, 0 overlap)

Two independent internal-consistency checks were tested against the full
dataset:

**Pattern A - years_of_experience vs. career_history mismatch.** Summing
`career_history[].duration_months` and comparing to the stated
`years_of_experience` revealed candidates with ratios as extreme as 0.07
(13.7 years claimed, 0.9 years of actual job history) or >2.0 (job history
summing to far more than the stated experience). Severe mismatches
(ratio <0.3 or >2.0): **33 candidates**.

**Pattern B - "expert" proficiency with near-zero duration.** Skills marked
`proficiency: "expert"` with `duration_months <= 6` clustered on **21
distinct candidates** (broadened threshold: candidates with 3+ such skills
simultaneously - e.g. claiming expert-level MLflow, Photoshop, and Content
Writing all used for 0 months).

These two patterns had **zero candidate overlap** - genuinely distinct
mechanisms, not two views of the same underlying anomaly. Combined: 54
unique candidates from these two checks alone; `consistency_guard.py`'s
final implementation (continuous-valued, multiplicatively combined) flags
**57 candidates** below the 0.2 consistency threshold on the full dataset -
closely matching the spec's documented ~80 honeypot count without being
tuned to any specific candidate ID list (the spec itself says this
shouldn't be necessary: "you don't need to special-case them").

**Result:** 0 of 57 flagged candidates appear in the final top-100.

## 6. Other distributional notes

- `redrob_signals.last_active_date` tops out around 2026-05 across the
  dataset, which is why `behavioral_signals.py` uses a fixed
  `REFERENCE_DATE = 2026-06-01` rather than the wall-clock date the ranker
  happens to run on.
- ~59% of a 20K-candidate sample qualifies as "dormant" (>90 days since
  last platform activity) under `behavioral_signals.py`'s definition -
  consistent with the dataset spanning many months of synthetic platform
  history.
- Consulting-only career histories (100% of career_history entries at
  TCS/Infosys/Wipro/etc) appear in ~9% of a 20K sample, matching the
  dataset's heavy representation of Indian IT-services employment.
- "AI Research Engineer" (153 occurrences) was deliberately excluded from
  `career_fit.py`'s pure-research disqualifier list, since that title
  describes applied research engineering, not the academic-only,
  no-deployment pattern the JD specifically objects to.
