<div align="center">

# Redrob Ranker

**Explainable, offline candidate ranking for large-scale hiring intelligence**

![Python](https://img.shields.io/badge/Python-3.12%2B-3776AB?logo=python&logoColor=white)
![Machine Learning](https://img.shields.io/badge/ML-scikit--learn-F7931E?logo=scikitlearn&logoColor=white)
![Inference](https://img.shields.io/badge/Inference-CPU%20Only-0A66C2)
![Network](https://img.shields.io/badge/Runtime-Offline-0A7F5A)
![Tests](https://img.shields.io/badge/Tests-pytest-0A9EDC?logo=pytest&logoColor=white)
![CI](https://img.shields.io/badge/CI-GitHub%20Actions-2088FF?logo=githubactions&logoColor=white)
![Architecture](https://img.shields.io/badge/Architecture-Deterministic%20%2B%20Explainable-5B2BE0)

</div>

Redrob Ranker is a production-style Python ranking pipeline built for the Redrob hiring-intelligence challenge. It evaluates up to 100,000 candidate profiles against a single job description and produces a **top-N shortlist with deterministic reasoning**, while staying fully local, CPU-only, reproducible, and free of runtime network calls.

This repository is especially relevant for teams and recruiters working on:

- candidate ranking
- retrieval and search relevance
- applied machine learning
- explainable scoring systems
- offline inference pipelines
- hiring intelligence and talent matching
- data quality and ranking integrity

> [!IMPORTANT]
> This repository is a **batch scoring engine**, not a multi-user SaaS application. There is **no REST API, no persistent database, and no runtime authentication layer** in the current implementation. The README documents the actual shipped architecture and clearly marks where a concept is intentionally not present.

## Table of Contents

- [Project Overview](#project-overview)
- [Problem Statement](#problem-statement)
- [Why This Design Works](#why-this-design-works)
- [Key Features](#key-features)
- [Tech Stack](#tech-stack)
- [System Architecture](#system-architecture)
- [Scoring Model](#scoring-model)
- [End-to-End Workflow](#end-to-end-workflow)
- [Repository Structure](#repository-structure)
- [Logical Data Schema](#logical-data-schema)
- [API Documentation](#api-documentation)
- [Authentication and Authorization](#authentication-and-authorization)
- [Installation and Setup](#installation-and-setup)
- [Environment Variables](#environment-variables)
- [Screenshots and Visual Assets](#screenshots-and-visual-assets)
- [Deployment Architecture](#deployment-architecture)
- [CI/CD Pipeline](#cicd-pipeline)
- [Security Features](#security-features)
- [Performance Optimizations](#performance-optimizations)
- [Testing](#testing)
- [Roadmap](#roadmap)
- [Contributing](#contributing)
- [License](#license)
- [Author](#author)
- [FAQ](#faq)
- [Troubleshooting](#troubleshooting)

## Project Overview

Redrob Ranker solves a very specific and very real ranking problem: **how do you identify genuinely strong AI/search candidates from a noisy profile corpus without rewarding keyword stuffing?**

Instead of treating the `skills` array as ground truth, the system scores each candidate through multiple independent lenses:

- title and role coherence
- skill-family coverage
- semantic similarity to the job description
- experience, education, location, and notice-period fit
- behavioral availability signals
- internal profile consistency

The project is deliberately optimized for **auditability** and **defensibility**. Every ranking decision is traceable to typed input fields and deterministic code paths. The `reasoning` column in the output CSV is generated from the same scored evidence used for ranking, so explanation and ranking cannot drift apart.

### Verified Outcomes

| Metric | Result |
| --- | --- |
| Input scale | 100,000 candidate profiles |
| Output | Top-100 ranked shortlist with reasoning |
| Runtime | ~41-70s end-to-end on 1 vCPU |
| Peak memory | ~1.76 GB RSS |
| Runtime mode | CPU-only, offline |
| Golden-pool recall | 8/8 planted high-quality candidates reached top 100 |
| Trap leakage | 0/5,688 keyword-stuffer candidates in top 100 |
| Honeypot leakage | 0/57 internally inconsistent candidates in top 100 |
| Output contract | `candidate_id, rank, score, reasoning` |

## Problem Statement

The challenge data contains a failure mode that breaks naive ranking systems:

- thousands of non-ML candidates list dense AI buzzwords in their `skills`
- the best real candidates sometimes avoid the exact buzzwords in the job description
- profile metadata such as endorsements and skill durations is not sufficient to separate genuine practitioners from keyword stuffers

In other words, **literal skill overlap is both too noisy and too brittle**.

The repository addresses this by making a core design decision:

> [!NOTE]
> **Title coherence is a gate, not just a feature.** The system reduces how much credit skills and semantic similarity can contribute when the candidate's actual job history does not support those claims.

That single decision is what makes the ranker robust against inflated skills lists while still recovering strong search/ranking engineers using paraphrased vocabulary such as `Vector Representations`, `Search Backend`, or `Content Matching`.

## Why This Design Works

| Design choice | Why it exists | Practical impact |
| --- | --- | --- |
| Title coherence gate | Prevent skill lists from overpowering obviously unrelated job histories | Blocks keyword-stuffer profiles from surfacing |
| Semantic similarity layer | Recover strong candidates who match the JD semantically but not lexically | Improves recall for high-quality paraphrased profiles |
| Behavioral modifier | Down-weight technically strong but inactive candidates | Better hiring realism |
| Consistency guard | Penalize impossible or suspicious profile combinations | Filters likely honeypots and low-trust records |
| Deterministic reasoning | Keep explanations grounded in actual scored evidence | No hallucinated justifications |
| Offline runtime | Satisfy strict compute and privacy constraints | No API keys, no remote dependencies during ranking |

## Key Features

- **Explainable multi-signal ranking** with explicit, auditable scoring modules
- **Offline semantic retrieval** using TF-IDF + SVD, with optional local sentence-transformers upgrade
- **Trap-resistant ranking** via title-coherence gating
- **Behavior-aware scoring** using recruiter response, activity recency, and trust signals
- **Integrity checks** for impossible experience/history and skill-duration mismatches
- **Deterministic reasoning generation** with stable pseudo-random phrasing variation
- **Strict CSV output compliance** with rank ordering and tie-break handling after score rounding
- **100K-scale local execution** on commodity CPU hardware
- **Test coverage for ranking correctness** including tie-break regressions and core scoring behavior
- **GitHub Actions CI** for repeatable validation on pushes and pull requests

## Tech Stack

| Layer | Technology | Purpose |
| --- | --- | --- |
| Language | Python 3.12+ | Main implementation language |
| Numerical computing | NumPy, SciPy | Vector math and supporting scientific routines |
| ML / IR | scikit-learn | TF-IDF, SVD, normalization |
| Optional embedding backend | sentence-transformers | Local-only semantic upgrade when model cache exists |
| Data formats | JSONL, CSV | Input corpus and output submission contract |
| Testing | pytest | Regression and unit-style validation |
| CI | GitHub Actions | Automated test execution |
| Documentation | Markdown, Mermaid | Repo-native architecture and workflow docs |
| Presentation assets | Node.js, PptxGenJS | Deck generation in `deck/` |

<details>
<summary><strong>Why there is no database, API gateway, or message queue</strong></summary>

This system is intentionally a **single-process batch ranker**. The source of truth is a local JSONL dataset, and the output is a generated CSV file. That makes the system easy to audit, easy to reproduce, and aligned with the challenge constraints:

- no network required during ranking
- no secrets required
- no long-running service to operate
- no persistence layer beyond the input dataset and generated output

</details>

## System Architecture

```mermaid
flowchart LR
    Input["Candidate dataset<br/>JSONL or JSONL.GZ"] --> Loader["data_model.py<br/>stream parse + typed dataclasses"]

    Loader --> Title["title_coherence.py"]
    Loader --> Skills["skills_scoring.py"]
    Loader --> Career["career_fit.py"]
    Loader --> Behavioral["behavioral_signals.py"]
    Loader --> Consistency["consistency_guard.py"]
    Loader --> Semantic["semantic_similarity.py<br/>TF-IDF + SVD<br/>optional local sentence-transformers"]

    Title --> Scoring["scoring.py<br/>weighted fusion + gating"]
    Skills --> Scoring
    Career --> Scoring
    Behavioral --> Scoring
    Consistency --> Scoring
    Semantic --> Scoring

    Scoring --> Reasoning["reasoning.py<br/>deterministic explanation synthesis"]
    Reasoning --> Output["submission.csv<br/>candidate_id, rank, score, reasoning"]
```

### Architectural Characteristics

| Characteristic | Implementation detail |
| --- | --- |
| Modular | Each scoring concern lives in its own module under `src/` |
| Deterministic | No online inference, no stochastic model calls, stable reasoning seed by `candidate_id` |
| Memory-aware | Slotted dataclasses and streaming parse reduce object overhead |
| Reproducible | Same inputs produce the same sorted outputs |
| Extensible | Semantic backend can upgrade without changing the scoring contract |
| Defensive | Ranking quality is protected by both trap resistance and consistency checks |

## Scoring Model

The final ranking is not a naive weighted sum. The project explicitly encodes the idea that **some evidence should only be trusted when earlier evidence makes it plausible**.

```text
coherence_gate = 0.15 + 0.85 * min(1.0, title_coherence_score ^ 0.6)

career_fit_score =
    0.40 * experience_score +
    0.25 * location_score +
    0.15 * education_score +
    0.20 * notice_period_score

fit_score =
    0.25 * title_coherence_score +
    0.30 * (skills_score * coherence_gate) +
    0.20 * (semantic_score * coherence_gate) +
    0.25 * career_fit_score

fit_score = fit_score * consistency_score
final_score = clamp(fit_score * behavioral_modifier, 0.0, 1.0)
```

### Module Responsibilities

| Module | Responsibility |
| --- | --- |
| [`src/jd_profile.py`](src/jd_profile.py) | Declarative job-description taxonomy and scoring configuration |
| [`src/data_model.py`](src/data_model.py) | Typed candidate dataclasses and JSONL streaming loader |
| [`src/title_coherence.py`](src/title_coherence.py) | Role plausibility and narrative evidence scoring |
| [`src/skills_scoring.py`](src/skills_scoring.py) | Skill-family matching with proficiency and duration weighting |
| [`src/semantic_similarity.py`](src/semantic_similarity.py) | Corpus-wide semantic matching against the job description |
| [`src/career_fit.py`](src/career_fit.py) | Experience, education, location, notice period, consulting, research flags |
| [`src/behavioral_signals.py`](src/behavioral_signals.py) | Availability, responsiveness, and trust modifier |
| [`src/consistency_guard.py`](src/consistency_guard.py) | Internal consistency checks for honeypot-like profiles |
| [`src/scoring.py`](src/scoring.py) | Final score fusion and ranking-ready score object |
| [`src/reasoning.py`](src/reasoning.py) | Explanation generation grounded in computed scores |
| [`rank.py`](rank.py) | CLI orchestration and CSV emission |

## End-to-End Workflow

### Execution Lifecycle

```mermaid
flowchart TD
    A["CLI invocation"] --> B["Validate arguments"]
    B --> C["Load and parse candidate records"]
    C --> D["Build semantic index once for full corpus"]
    D --> E["Score each candidate across all modules"]
    E --> F["Sort by rounded score desc, candidate_id asc"]
    F --> G["Generate deterministic reasoning"]
    G --> H["Write CSV with exact header order"]
```

### Sequence Diagram

```mermaid
sequenceDiagram
    actor Operator
    participant CLI as rank.py
    participant Loader as data_model.py
    participant Semantic as semantic_similarity.py
    participant Scorer as scoring.py
    participant Reasoner as reasoning.py
    participant CSV as submission.csv

    Operator->>CLI: python rank.py --candidates ... --out ...
    CLI->>Loader: load_candidates(path)
    Loader-->>CLI: list[Candidate]
    CLI->>Semantic: build_semantic_index(candidates)
    Semantic-->>CLI: candidate_id -> semantic_score

    loop each candidate
        CLI->>Scorer: score_candidate(candidate, semantic_score)
        Scorer-->>CLI: CandidateScore
        CLI->>Reasoner: generate_reasoning(candidate, score)
        Reasoner-->>CLI: reasoning string
    end

    CLI->>CSV: write header + ranked rows
    CSV-->>Operator: submission.csv
```

### Workflow Summary

1. Parse JSONL records into typed `Candidate` objects.
2. Build one corpus-wide semantic index across the full candidate set.
3. Score each candidate using title, skills, semantic, career, behavioral, and consistency signals.
4. Sort by the **rounded** score so downstream validator tie-breaks match the actual CSV payload.
5. Generate grounded reasoning text directly from the computed score breakdown.
6. Emit a submission-ready CSV in the exact contract expected by the challenge.

## Repository Structure

```text
.
|-- .github/
|   `-- workflows/
|       `-- ci.yml
|-- data/
|   `-- candidates_sample_200.jsonl
|-- deck/
|   |-- README.md
|   `-- build_deck.js
|-- docs/
|   |-- benchmark_notes.md
|   `-- data_exploration_notes.md
|-- src/
|   |-- behavioral_signals.py
|   |-- career_fit.py
|   |-- consistency_guard.py
|   |-- data_model.py
|   |-- jd_profile.py
|   |-- reasoning.py
|   |-- scoring.py
|   |-- semantic_similarity.py
|   |-- skills_scoring.py
|   `-- title_coherence.py
|-- tests/
|   |-- test_data_model.py
|   |-- test_rank_ordering.py
|   `-- test_scoring.py
|-- rank.py
|-- requirements.txt
|-- requirements-dev.txt
|-- submission.csv
`-- submission_metadata.yaml
```

### Folder and File Guide

| Path | Purpose | Notes |
| --- | --- | --- |
| [`rank.py`](rank.py) | Main CLI entrypoint | Orchestrates load, score, sort, and CSV output |
| [`src/`](src) | Core ranking engine | Each module maps to one scoring concern |
| [`tests/`](tests) | Regression and unit-style tests | Covers data parsing, sort-order correctness, and core scoring guards |
| [`docs/`](docs) | Benchmark and dataset-analysis notes | Explains why the architecture exists |
| [`data/candidates_sample_200.jsonl`](data/candidates_sample_200.jsonl) | Sample input file | Safe local smoke-test dataset |
| [`submission.csv`](submission.csv) | Example generated output | Demonstrates output schema and reasoning style |
| [`submission_metadata.yaml`](submission_metadata.yaml) | Hackathon handoff metadata | Still contains user-supplied placeholders |
| [`deck/`](deck) | Presentation source | Deck generator for submission material |
| [`.github/workflows/ci.yml`](.github/workflows/ci.yml) | CI workflow | Runs test suite on push and pull request |

## Logical Data Schema

> [!NOTE]
> There is **no persistent database** in this project. The diagram below documents the **logical schema** of the candidate dataset consumed from JSONL and represented in memory by the dataclasses in [`src/data_model.py`](src/data_model.py).

```mermaid
erDiagram
    CANDIDATE {
        string candidate_id PK
    }

    PROFILE {
        string anonymized_name
        string headline
        string summary
        string location
        string country
        float years_of_experience
        string current_title
        string current_company
        string current_company_size
        string current_industry
    }

    CAREER_ENTRY {
        string company
        string title
        date start_date
        date end_date
        int duration_months
        bool is_current
        string industry
        string company_size
        string description
    }

    EDUCATION_ENTRY {
        string institution
        string degree
        string field_of_study
        int start_year
        int end_year
        string grade
        string tier
    }

    SKILL_ENTRY {
        string name
        string proficiency
        int endorsements
        int duration_months
    }

    LANGUAGE_ENTRY {
        string language
        string proficiency
    }

    CERTIFICATION {
        string name
    }

    REDROB_SIGNALS {
        float profile_completeness_score
        date signup_date
        date last_active_date
        bool open_to_work_flag
        int profile_views_received_30d
        int applications_submitted_30d
        float recruiter_response_rate
        float avg_response_time_hours
        int connection_count
        int endorsements_received
        int notice_period_days
        float github_activity_score
        int search_appearance_30d
        int saved_by_recruiters_30d
        float interview_completion_rate
        float offer_acceptance_rate
        bool verified_email
        bool verified_phone
        bool linkedin_connected
    }

    SALARY_RANGE {
        float min
        float max
    }

    CANDIDATE ||--|| PROFILE : has
    CANDIDATE ||--o{ CAREER_ENTRY : has
    CANDIDATE ||--o{ EDUCATION_ENTRY : has
    CANDIDATE ||--o{ SKILL_ENTRY : has
    CANDIDATE ||--o{ LANGUAGE_ENTRY : has
    CANDIDATE ||--o{ CERTIFICATION : has
    CANDIDATE ||--|| REDROB_SIGNALS : includes
    REDROB_SIGNALS ||--|| SALARY_RANGE : contains
```

### Data Contract Notes

| Entity | How the ranker uses it |
| --- | --- |
| `profile.current_title` | Primary anti-trap signal |
| `career_history[].description` | Real work evidence and semantic narrative |
| `skills[]` | Family coverage, proficiency, and duration quality |
| `education[]` | Education tier and field relevance |
| `redrob_signals` | Availability and trust modifier |
| `candidate_id` | Stable identity and tie-break key |

## API Documentation

> [!IMPORTANT]
> The current repository exposes a **CLI API** and a **Python module API**. It does **not** expose an HTTP REST API, GraphQL API, or gRPC service.

### CLI API

```bash
python rank.py --candidates <path-to-jsonl-or-gz> --out <output-csv> [--top-n 100] [--no-sentence-transformers]
```

| Argument | Required | Type | Description |
| --- | --- | --- | --- |
| `--candidates` | Yes | `str` | Path to `candidates.jsonl` or `candidates.jsonl.gz` |
| `--out` | Yes | `str` | Output CSV path |
| `--top-n` | No | `int` | Number of ranked candidates to emit. Default: `100` |
| `--no-sentence-transformers` | No | flag | Force TF-IDF/SVD even if an offline sentence-transformers model is available |

### CLI Examples

```bash
# Smoke test on bundled sample data
python rank.py --candidates data/candidates_sample_200.jsonl --out /tmp/sample_submission.csv --top-n 20

# Full run against an external 100K dataset
python rank.py --candidates /path/to/candidates.jsonl --out submission.csv

# Force the deterministic TF-IDF/SVD backend
python rank.py --candidates /path/to/candidates.jsonl --out submission.csv --no-sentence-transformers
```

### Python Module API

| Function | Signature | Purpose |
| --- | --- | --- |
| `run_ranking` | `run_ranking(candidates_path: str, top_n: int = 100, use_sentence_transformers: bool = True) -> list[dict]` | Run the full pipeline and return ranked rows |
| `write_csv` | `write_csv(rows: list[dict], out_path: str) -> None` | Persist ranked rows to CSV |
| `load_candidates` | `load_candidates(path: str | Path) -> list[Candidate]` | Load all candidates into memory |
| `iter_candidates` | `iter_candidates(path: str | Path) -> Iterator[Candidate]` | Stream candidates one at a time |
| `build_semantic_index` | `build_semantic_index(candidates: list[Candidate], prefer_sentence_transformers: bool = True) -> SemanticSimilarityIndex` | Compute semantic similarity lookup for the full corpus |
| `score_candidate` | `score_candidate(candidate: Candidate, semantic_score: float) -> CandidateScore` | Produce the full scoring breakdown for one candidate |
| `generate_reasoning` | `generate_reasoning(candidate: Candidate, score: CandidateScore) -> str` | Generate grounded reasoning text |

### Input and Output Contract

| Contract | Shape |
| --- | --- |
| Input | One JSON object per line representing one candidate |
| Output header | `candidate_id,rank,score,reasoning` |
| Output score precision | Rounded to 4 decimals |
| Output rank ordering | Descending by rounded score, then ascending by `candidate_id` |

## Authentication and Authorization

> [!NOTE]
> The current implementation has **no application-level authentication or authorization flow** because it is a local batch process, not a remote service. The only security boundary at runtime is the **filesystem and OS user permissions** of the machine running the job.

### Current Access Model

| Concern | Current behavior |
| --- | --- |
| User authentication | Not applicable |
| API tokens | None required |
| Secrets management | None required |
| Authorization | Filesystem access controlled by the host OS |
| Network trust boundary | No runtime network calls during ranking |

### Current Runtime Access Flow

```mermaid
sequenceDiagram
    actor Operator
    participant CLI as rank.py
    participant FS as Local filesystem

    Operator->>CLI: Execute ranking command
    CLI->>FS: Read candidate dataset
    CLI->>FS: Write output CSV
    Note over Operator,FS: No login, session, JWT, OAuth, or RBAC layer exists in the shipped batch design
```

### If You Wrap This as a Service Later

If this engine is later exposed through FastAPI, Flask, or a job queue, put authentication and authorization **outside** the scorer:

- authenticate users at the API ingress layer
- authorize dataset access before job submission
- isolate job workspaces per tenant or request
- never let the scoring core own identity or session concerns

## Installation and Setup

### Prerequisites

| Requirement | Notes |
| --- | --- |
| Python 3.12+ | CI is pinned to Python 3.12 |
| CPU runtime | No GPU is required |
| Local filesystem access | Input dataset and output CSV are file-based |
| No API keys | Ranking is fully offline |

### 1. Clone the repository

```bash
git clone <your-repo-url>
cd redrob-ranker
```

### 2. Create a virtual environment

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install runtime dependencies

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### 4. Run the sample dataset

```bash
python rank.py \
  --candidates data/candidates_sample_200.jsonl \
  --out /tmp/sample_submission.csv \
  --top-n 20
```

### 5. Run the full dataset

```bash
python rank.py \
  --candidates /path/to/candidates.jsonl \
  --out submission.csv
```

### 6. Install developer dependencies

```bash
python -m pip install -r requirements-dev.txt
```

### 7. Run tests

```bash
python -m pytest tests -q
```

### Dependency-light smoke test

This is useful when you want to validate pure-Python logic without running the full ML stack:

```bash
python -c "import sys; sys.path += ['tests','src','.']; import test_rank_ordering as t; import test_data_model as d; import test_scoring as s; t.test_sort_key_respects_tie_break_after_rounding(); t.test_csv_header_matches_spec(); d.test_parse_single_record(); d.test_stream_real_file_if_present(); s.test_title_coherence_gate_rewards_real_ml_titles(); s.test_consistency_discount_penalizes_implausible_profiles()"
```

## Environment Variables

The project does **not** require a `.env` file and does **not** require any secrets to run.

| Variable | Required | Default | Used by | Purpose |
| --- | --- | --- | --- | --- |
| `HF_HUB_OFFLINE` | No | Automatically set to `1` if sentence-transformers backend is activated | `src/semantic_similarity.py` | Prevent remote model downloads |
| `TRANSFORMERS_OFFLINE` | No | Automatically set to `1` if sentence-transformers backend is activated | `src/semantic_similarity.py` | Force local-cache-only transformer loading |

> [!TIP]
> If you do not have a local sentence-transformers cache, simply use `--no-sentence-transformers`. The default TF-IDF/SVD backend is the validated production path for this repository.

## Screenshots and Visual Assets

The repository currently includes **source material for presentation**, but it does not currently ship rendered PNG screenshots in `docs/assets/`.

### Recommended screenshots for a polished public GitHub launch

| Suggested asset | What to capture | Why it helps |
| --- | --- | --- |
| `docs/assets/top-100-preview.png` | A spreadsheet or editor preview of the first rows of `submission.csv` | Shows explainability and output quality |
| `docs/assets/architecture-slide.png` | An exported slide or diagram from the deck | Gives recruiters and reviewers an immediate system view |
| `docs/assets/ci-pass.png` | A passing GitHub Actions run | Signals engineering quality and maintainability |

### Existing visual source

| Asset | Location | Notes |
| --- | --- | --- |
| Deck generator | [`deck/build_deck.js`](deck/build_deck.js) | Generates `deck/deck.pptx` locally |
| Deck instructions | [`deck/README.md`](deck/README.md) | Explains regeneration flow |

## Deployment Architecture

This project is designed for **batch execution**, not for always-on service hosting. The natural deployment unit is a Python runner with access to a local dataset and filesystem output path.

```mermaid
flowchart TB
    User["Developer, evaluator, or CI runner"] --> Runtime["Python 3.12 runtime"]
    Runtime --> Source["Redrob Ranker source code"]
    Runtime --> Dataset["Local candidate dataset"]
    Model["Optional local sentence-transformers cache"] --> Runtime
    Runtime --> Output["submission.csv"]
    Runtime --> Logs["stderr progress logs"]
```

### Deployment Modes

| Mode | Suitable for | Current support |
| --- | --- | --- |
| Local CLI | Development, benchmarking, submission generation | Fully supported |
| GitHub Actions | Automated tests | Supported via `.github/workflows/ci.yml` |
| Hosted notebook or Space | Demo-only evaluation against small sample inputs | Possible, described in `submission_metadata.yaml` |
| Multi-user API service | Production SaaS platform | Not implemented in this repository |

## CI/CD Pipeline

The repository includes a lightweight but solid CI baseline in [`.github/workflows/ci.yml`](.github/workflows/ci.yml).

```mermaid
flowchart LR
    Trigger["Push or pull request"] --> Checkout["Checkout repository"]
    Checkout --> Setup["Setup Python 3.12"]
    Setup --> Install["Install requirements-dev.txt"]
    Install --> Test["Run pytest"]
    Test --> Status["Publish pass or fail status"]
```

### Current Pipeline Stages

| Stage | Action |
| --- | --- |
| Source checkout | Pull repository contents into the runner |
| Runtime setup | Provision Python 3.12 |
| Dependency install | Install runtime and dev dependencies |
| Verification | Execute `pytest tests -q` |

### Recommended Next CI Enhancements

- add linting and formatting checks
- add benchmark regression checks for runtime and memory ceilings
- add artifact publishing for `submission.csv` examples on tagged releases
- add matrix testing for additional Python versions if long-term maintenance is expected

## Security Features

Security here is mostly about **data handling, execution isolation, and ranking integrity** rather than web perimeter controls.

### Current Security and Integrity Controls

| Control | What it protects |
| --- | --- |
| Offline runtime | Prevents accidental data exfiltration through model or API calls |
| No secrets required | Removes a common class of operational risk |
| Local-only file IO | Makes data movement explicit and auditable |
| Offline transformer guardrails | Blocks silent model downloads at runtime |
| Deterministic reasoning | Prevents hallucinated explanations detached from candidate data |
| Consistency guard | Detects improbable or adversarial profile combinations |
| Rounded-score tie-break sort | Prevents validator mismatch caused by float precision edge cases |

### Threat Model Boundaries

This project does **not** currently implement:

- request authentication
- row-level authorization
- encrypted secret storage
- audit logging for multi-user access
- malicious file sandboxing

Those controls belong in the platform layer if this scorer is later embedded in a larger hiring system.

## Performance Optimizations

| Optimization | Why it matters |
| --- | --- |
| Streaming JSONL parsing | Avoids loading raw text into giant intermediate structures |
| Slotted dataclasses | Reduces per-object memory overhead |
| Corpus-wide semantic fit | Builds the semantic index once instead of per candidate |
| Vectorized similarity computation | Uses one matrix-vector multiply rather than thousands of repeated calls |
| Conservative TF-IDF settings | Chosen from benchmark sweeps for quality-speed balance |
| Pure-Python orchestration around optimized libraries | Keeps control flow readable while pushing heavy math into optimized libs |
| Lazy semantic import in `rank.py` | Makes lightweight tests and CLI help work without full ML dependencies |

### Benchmarks

| Measurement | Value |
| --- | --- |
| Candidate loading | ~12-18s |
| Semantic index build | ~25s |
| Full pipeline runtime | ~41-70s |
| Peak memory | ~1.76 GB RSS |

<details>
<summary><strong>Why TF-IDF + SVD is the default production path</strong></summary>

The repository benchmarked multiple semantic configurations on the full 100K corpus. The chosen default, `max_features=8000`, `ngram_range=(1,1)`, and `n_components=64`, delivered the best quality-to-speed tradeoff. Bigrams improved similarity quality only marginally while materially increasing fit time.

See [`docs/benchmark_notes.md`](docs/benchmark_notes.md) for the full sweep table and rationale.

</details>

## Testing

### Test Suite

| Test file | What it validates |
| --- | --- |
| [`tests/test_data_model.py`](tests/test_data_model.py) | Candidate parsing and optional streaming over a real dataset |
| [`tests/test_rank_ordering.py`](tests/test_rank_ordering.py) | Sorting correctness after 4-decimal score rounding |
| [`tests/test_scoring.py`](tests/test_scoring.py) | Title-coherence gating and consistency-discount behavior |

### Commands

```bash
python -m pytest tests -q
```

### Quality Philosophy

The current tests focus on the most failure-prone and highest-leverage parts of the system:

- data contract correctness
- rank ordering correctness
- trap resistance
- consistency penalties

That is exactly where silent regressions would hurt submission quality the most.

## Roadmap

The current repository already solves the batch ranking problem well. The next meaningful improvements are clear and incremental.

- Package the scorer as an installable Python library with typed public interfaces
- Add a lightweight FastAPI wrapper for job submission and result retrieval
- Add Docker packaging for reproducible container execution
- Add benchmark regression tests with enforced runtime and memory budgets
- Expand scoring fixtures to cover more edge-case candidate archetypes
- Add machine-readable JSON output alongside CSV for downstream product integrations
- Add richer result reporting such as HTML summaries or notebook-ready diagnostics
- Introduce a learned title classifier while preserving the same gating architecture

## Contributing

Contributions are welcome, especially if they improve ranking quality, explainability, reproducibility, or operational clarity.

### Contribution Workflow

1. Fork the repository and create a feature branch.
2. Keep the scorer offline-compatible and CPU-friendly unless the change is explicitly optional.
3. Add or update tests for any scoring, sorting, or parsing behavior you modify.
4. Update relevant docs if you change the scoring contract, runtime profile, or output format.
5. Run `python -m pytest tests -q` before opening a pull request.

### Contribution Guidelines

- Prefer small, auditable modules over monolithic scoring logic.
- Preserve deterministic behavior wherever possible.
- Do not add network-dependent runtime behavior to the main ranking path.
- Treat output schema compatibility as a public contract.
- Avoid committing generated binaries when source assets are enough.

## License

This repository does **not** currently include a committed open-source license file.

That means the default legal state is effectively **all rights reserved** until a `LICENSE` file is added. If you plan to publish this publicly and accept outside contributions, add an explicit license such as MIT or Apache-2.0 before inviting reuse.

## Author

| Role | Value |
| --- | --- |
| Maintainer | `Redrob Ranker Team` |
| Project type | Applied ML / ranking engineering submission |
| Handoff metadata | [`submission_metadata.yaml`](submission_metadata.yaml) |

> [!TIP]
> Before publishing the repository, fill in the identity placeholders in `submission_metadata.yaml` so the README and repository metadata tell the same story.

## FAQ

<details>
<summary><strong>Is this an LLM-powered ranker?</strong></summary>

No. The ranking path is deterministic and local. There are no runtime LLM calls. The optional sentence-transformers backend is an offline embedding model path, not a hosted model call.

</details>

<details>
<summary><strong>Why not just rank by skills overlap?</strong></summary>

Because the dataset contains thousands of non-technical candidates with inflated AI skills lists. Skills alone are too easy to game and too noisy to trust as the primary signal.

</details>

<details>
<summary><strong>Why is title coherence so important?</strong></summary>

The candidate's current role and career narrative are the strongest evidence of whether they have actually done the work the job description asks for. That is why title coherence both contributes directly to the score and gates other evidence.

</details>

<details>
<summary><strong>Do I need sentence-transformers installed?</strong></summary>

No. The validated default path is TF-IDF + SVD using scikit-learn. The optional sentence-transformers backend only activates if it is already installed and cached locally.

</details>

<details>
<summary><strong>Does the project support compressed input?</strong></summary>

Yes. `rank.py` accepts both `.jsonl` and `.jsonl.gz` candidate files.

</details>

<details>
<summary><strong>Why is there no REST API or database?</strong></summary>

Because this repository solves a batch ranking problem under offline compute constraints. A service layer can be added later, but it is intentionally not part of the shipped design.

</details>

<details>
<summary><strong>How does the project avoid hallucinated reasoning?</strong></summary>

The `reasoning.py` module only uses facts that already exist on `Candidate` or `CandidateScore`. There is no generative free-form model step.

</details>

## Troubleshooting

| Symptom | Likely cause | Fix |
| --- | --- | --- |
| `No module named sklearn` | Runtime dependencies are not installed | Run `python -m pip install -r requirements.txt` |
| `No module named pytest` | Dev dependencies are not installed | Run `python -m pip install -r requirements-dev.txt` |
| Sentence-transformers backend does not load | Model not cached locally or package not installed | Use `--no-sentence-transformers` or pre-cache the model |
| Input file not found | Dataset path is wrong | Re-run with the correct `--candidates` path |
| Output differs after a scoring change | Regression in ordering or weighting | Re-run tests and inspect `tests/test_rank_ordering.py` and `tests/test_scoring.py` |
| Public repo lacks contact metadata | `submission_metadata.yaml` still has placeholders | Fill in team, GitHub repo, and sandbox fields before publishing |

---

If you are reviewing this repository as an engineer, recruiter, or hackathon evaluator, start with [`rank.py`](rank.py), then read [`src/scoring.py`](src/scoring.py), [`src/title_coherence.py`](src/title_coherence.py), and the design notes in [`docs/data_exploration_notes.md`](docs/data_exploration_notes.md). That path gives the fastest understanding of both the implementation and the reasoning behind it.
