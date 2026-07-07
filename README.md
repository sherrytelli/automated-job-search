# AI Job Discovery Agent

An intelligent, multi-agent application that analyzes your CV, discovers the best job opportunities across multiple platforms, and provides personalized recommendations with skill gap analysis — all powered by LangGraph and LLMs.

---

## Table of Contents

- [Overview](#overview)
- [Features](#features)
- [Tech Stack](#tech-stack)
- [Architecture](#architecture)
- [Project Structure](#project-structure)
- [Getting Started](#getting-started)
  - [Prerequisites](#prerequisites)
  - [Clone the Repository](#clone-the-repository)
  - [Environment Variables](#environment-variables)
  - [Docker Setup (Recommended)](#docker-setup-recommended)
  - [Local Development Setup](#local-development-setup)
  - [Database Migrations](#database-migrations)
  - [Frontend Setup](#frontend-setup)
- [API Endpoints](#api-endpoints)
- [Agents](#agents)
- [Database Schema](#database-schema)
- [LangGraph Workflow](#langgraph-workflow)
- [Development](#development)
- [License](#license)

---

## Overview

This project automates the job search process by leveraging AI agents orchestrated through LangGraph. A user uploads their CV once, and the system:

1. Extracts structured information (skills, experience, education, projects, certifications).
2. Stores the profile as persistent long-term memory with vector embeddings.
3. Searches for relevant jobs across multiple sources (JSearch API via RapidAPI).
4. Ranks jobs based on compatibility with the candidate's profile.
5. Identifies missing skills and provides learning recommendations.
6. Generates detailed reports in Markdown, HTML, or JSON formats.

All job searches are currently restricted to **Karachi and Lahore, Pakistan** (configurable).

---

## Features

- **CV Parsing** — LLM-powered extraction of skills, experience, education, projects, and certifications from PDF resumes.
- **Persistent Memory** — Candidate profiles stored in PostgreSQL with pgvector embeddings for semantic search.
- **Multi-Source Job Search** — Integrates with JSearch API (which aggregates LinkedIn, Indeed, and more).
- **Intelligent Ranking** — LLM-based scoring considering skills match (40%), experience (30%), project relevance (15%), location (10%), and education (5%).
- **Skill Gap Analysis** — Identifies missing skills and recommends a learning path.
- **Report Generation** — Human-readable reports in Markdown, HTML, or JSON.
- **LangGraph Workflow** — Deterministic multi-agent pipeline with conditional routing and error handling.
- **JWT Authentication** — Secure user registration, login, and token refresh.
- **Full-Stack Application** — FastAPI backend + Next.js 16 frontend with shadcn/ui.

---

## Tech Stack

### Backend

| Category | Technology |
|---|---|
| Language | Python 3.12+ |
| Web Framework | FastAPI |
| ORM | SQLAlchemy (async) |
| Database | PostgreSQL 15 + pgvector |
| Migrations | Alembic |
| AI/Agent Framework | LangGraph + LangChain |
| LLM Provider | Google Gemini (gemini-3.1-flash-lite) |
| Embeddings | Google Gemini (gemini-embedding-2, 3072-dim) |
| PDF Parsing | pdfplumber |
| HTTP Client | httpx |
| Auth | JWT (python-jose) + bcrypt (passlib) |
| Config | pydantic-settings |

### Frontend

| Category | Technology |
|---|---|
| Framework | Next.js 16 (App Router) |
| Language | TypeScript |
| UI Library | shadcn/ui (base-nova) |
| State Management | Zustand (auth) |
| Data Fetching | TanStack React Query |
| Charts | Recharts |
| Toasts | Sonner |
| Markdown | react-markdown |

### Infrastructure

| Category | Technology |
|---|---|
| Containerization | Docker + Docker Compose |
| Database Image | pgvector/pgvector:pg15 |
| Linting | Ruff |
| Formatting | Black |
| Testing | Pytest + pytest-asyncio |

---

## Architecture

```
CV Upload
    │
    ▼
CV Analysis Agent ──► Extract skills, experience, education, projects
    │
    ▼
Memory Agent ──► Store profile + generate embeddings (pgvector)
    │
    ▼
Job Search Agent ──► Query JSearch API, normalize & deduplicate results
    │
    ▼
Job Ranking Agent ──► Score jobs against candidate profile (LLM)
    │
    ▼
Skill Gap Agent ──► Identify missing skills, recommend learning path
    │
    ▼
Report Agent ──► Generate Markdown/HTML/JSON report
    │
    ▼
User Dashboard ──► View recommendations, skill gaps, reports
```

Each agent is a single-responsibility module coordinated through a LangGraph `StateGraph` with typed state transitions and conditional routing.

---

## Project Structure

```
automated-job-search/
├── app/
│   ├── api/
│   │   ├── deps.py                    # Dependency injection
│   │   └── v1/
│   │       ├── auth.py                # Register, login, refresh
│   │       ├── cv.py                  # CV upload
│   │       ├── profile.py             # Profile CRUD + skills
│   │       ├── jobs.py                # Search, recommendations, analysis
│   │       ├── reports.py             # Report generation & retrieval
│   │       └── workflow.py            # Full pipeline execution
│   │
│   ├── agents/
│   │   ├── cv_agent/                  # CV parsing agent
│   │   ├── memory_agent/              # Embedding & storage agent
│   │   ├── search_agent/              # Job search agent
│   │   ├── ranking_agent/             # Job ranking agent
│   │   ├── gap_agent/                 # Skill gap agent
│   │   └── report_agent/              # Report generation agent
│   │
│   ├── core/
│   │   ├── config.py                  # Application settings
│   │   ├── security.py                # JWT & password hashing
│   │   ├── exceptions.py              # Custom HTTP exceptions
│   │   ├── llm_utils.py               # LLM response helpers
│   │   └── task_store.py              # Background task tracking
│   │
│   ├── db/
│   │   ├── base.py                    # SQLAlchemy declarative base
│   │   └── session.py                 # Async engine & session
│   │
│   ├── graph/
│   │   ├── state.py                   # AgentState TypedDict
│   │   └── workflow.py                # LangGraph workflow definition
│   │
│   ├── models/
│   │   └── all.py                     # SQLAlchemy models (11 tables)
│   │
│   ├── repositories/
│   │   ├── candidate_repo.py          # Candidate CRUD
│   │   ├── job_repo.py                # Job & match CRUD + vector search
│   │   ├── report_repo.py             # Report CRUD
│   │   └── user_repo.py               # User CRUD
│   │
│   ├── services/
│   │   ├── auth_service.py            # Auth business logic
│   │   └── embedding_service.py       # Gemini embedding generation
│   │
│   ├── tools/
│   │   ├── pdf_parser.py              # PDF text extraction
│   │   └── jsearch_client.py          # JSearch API client
│   │
│   ├── prompts/                       # Shared prompt templates
│   └── main.py                        # FastAPI app factory
│
├── alembic/                           # Database migrations
│   └── versions/
│       ├── 001_initial_tables.py
│       ├── 002_add_reports_table.py
│       └── ...
│
├── frontend/                          # Next.js 16 frontend
│   └── src/
│       ├── app/                       # App Router pages
│       ├── components/                # UI components (shadcn/ui)
│       ├── lib/                       # API client, hooks, utils
│       └── stores/                    # Zustand auth store
│
├── docker-compose.yml
├── Dockerfile
├── pyproject.toml
├── alembic.ini
└── .env.example
```

---

## Getting Started

### Prerequisites

- **Python** 3.12+
- **Node.js** 18+ (for frontend)
- **Docker** and **Docker Compose** (recommended)
- **Google API Key** — for Gemini LLM and embeddings ([Get one here](https://aistudio.google.com/apikey))
- **RapidAPI Key** — for JSearch job API ([Get one here](https://rapidapi.com/letscrape-6bRBa3QguO5/api/jsearch))

### Clone the Repository

```bash
git clone https://github.com/sherrytelli/automated-job-search.git
cd automated-job-search
```

### Environment Variables

Copy the example environment file and fill in your API keys:

```bash
cp .env.example .env
```

Edit `.env` with your values:

```env
DEBUG=false
DATABASE_URL=postgresql+asyncpg://jobsearch:jobsearch@127.0.0.1:5432/jobsearch
DATABASE_URL_SYNC=postgresql://jobsearch:jobsearch@127.0.0.1:5432/jobsearch
JWT_SECRET_KEY=your-secret-key-change-in-production
GOOGLE_API_KEY=your-google-api-key
RAPIDAPI_KEY=your-rapidapi-key
```

### Docker Setup (Recommended)

Start PostgreSQL with pgvector:

```bash
docker compose up -d db
```

Wait for the database to be healthy, then run migrations:

```bash
source env/bin/activate
alembic upgrade head
```

Start the backend:

```bash
fastapi dev app/main.py --host 0.0.0.0 --port 8000
```

### Local Development Setup

If you prefer running without Docker for the database, ensure PostgreSQL 15 with pgvector is running locally on port 5432.

```bash
python -m venv env
source env/bin/activate

pip install -e ".[dev]"
# or: pip install -r requirements.txt (if generated)

alembic upgrade head
fastapi dev app/main.py --host 0.0.0.0 --port 8000
```

The API will be available at `http://localhost:8000`.

### Database Migrations

```bash
# Apply all migrations
alembic upgrade head

# Check current revision
alembic current

# Rollback one step
alembic downgrade -1
```

### Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

The frontend will be available at `http://localhost:3000` and proxies API requests to `http://localhost:8000`.

---

## API Endpoints

All endpoints are prefixed with `/api/v1`.

### Authentication

| Method | Endpoint | Description |
|---|---|---|
| POST | `/auth/register` | Register a new user |
| POST | `/auth/login` | Login and receive tokens |
| POST | `/auth/refresh` | Refresh access token |

### CV & Profile

| Method | Endpoint | Description |
|---|---|---|
| POST | `/cv/upload` | Upload a CV (PDF) for analysis |
| GET | `/profile` | Get current candidate profile |
| PUT | `/profile` | Update candidate profile |
| GET | `/profile/skills` | List skills |
| POST | `/profile/skills` | Add a skill |
| PUT | `/profile/skills` | Update skills |

### Jobs

| Method | Endpoint | Description |
|---|---|---|
| POST | `/jobs/search` | Search for jobs |
| GET | `/jobs/recommendations` | Get ranked job recommendations |
| GET | `/jobs/{job_id}/analysis` | Get skill gap analysis for a job |

### Reports

| Method | Endpoint | Description |
|---|---|---|
| POST | `/reports/generate` | Generate a job search report |
| GET | `/reports` | List all reports |
| GET | `/reports/{report_id}` | Get a specific report |

### Workflow

| Method | Endpoint | Description |
|---|---|---|
| POST | `/workflow/run` | Run full pipeline (async background) |
| GET | `/workflow/status/{task_id}` | Poll background task status |
| POST | `/workflow/run-sync` | Run full pipeline synchronously |
| POST | `/workflow/run-with-cv` | Run pipeline with CV upload in one call |

### Health

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health` | Health check |

Interactive API docs are available at `http://localhost:8000/docs`.

---

## Agents

### 1. CV Analysis Agent

Parses uploaded PDF resumes using LLM extraction. Identifies skills, experience, projects, education, and certifications, returning a structured candidate summary.

### 2. Memory Agent

Persists candidate profiles and generates 3072-dimensional embeddings using Google Gemini. Supports semantic similarity search via pgvector.

### 3. Job Search Agent

Queries the JSearch API (aggregating LinkedIn, Indeed, and other sources), normalizes results, and deduplicates. Results are filtered to allowed locations (Karachi and Lahore).

### 4. Job Ranking Agent

Scores each job against the candidate profile using weighted factors: skills match (40%), experience match (30%), project relevance (15%), location preference (10%), education fit (5%).

### 5. Skill Gap Agent

Analyzes why a job is or isn't a good fit. Lists matched strengths, missing skills, and provides actionable learning recommendations.

### 6. Report Agent

Generates human-readable reports with sections for top matches, missing skills, emerging trends, and recommended learning paths. Supports Markdown, HTML, and JSON output.

---

## Database Schema

The application uses 11 PostgreSQL tables:

| Table | Description |
|---|---|
| `users` | User accounts (email, hashed password) |
| `candidates` | Candidate profiles with summary embeddings (Vector 3072) |
| `skills` | Candidate skills |
| `experience` | Work experience entries |
| `projects` | Project entries with technologies |
| `education` | Education history |
| `certifications` | Professional certifications |
| `jobs` | Job listings with description embeddings (Vector 3072) |
| `job_matches` | Scored matches between candidates and jobs |
| `search_history` | Search query history |
| `reports` | Generated reports (Markdown, HTML, JSON) |

---

## LangGraph Workflow

The pipeline is orchestrated as a `StateGraph` with typed state transitions:

```
START
  │
  ▼
cv_analysis ──────────────► Extract profile from CV
  │
  ▼
memory_update ─────────────► Store profile + embeddings
  │
  ▼
job_search ────────────────► Fetch jobs from JSearch API
  │
  ▼
job_ranking ───────────────► Score & rank jobs (LLM)
  │
  ▼
skill_gap_analysis ────────► Identify gaps (LLM)
  │
  ▼
report_generation ─────────► Generate report (LLM + heuristics)
  │
  ▼
END
```

Each node is wrapped with error handling. The workflow supports both synchronous and asynchronous (background task + polling) execution modes.

---

## Development

### Code Style

- **Linting:** Ruff (line-length 88, Python 3.12 target)
- **Formatting:** Black
- **Type hints:** Required throughout
- **Architecture:** Feature-based structure, repository pattern, dependency injection

### Running Linters

```bash
ruff check app/
ruff format app/
```

### Running Tests

```bash
pytest
```

Tests are located in `app/tests/`.

### Branch Workflow

Always create a new branch before making changes. Never edit directly on `main`.

```bash
git checkout -b feature/your-feature-name
```

---

## License

Refer to [LICENSE.md](LICENSE.md) for license information.
