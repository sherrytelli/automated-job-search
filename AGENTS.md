# AI Job Discovery Agent

## Project Overview

Build a production-ready agentic application that helps a user discover the best job opportunities based on their CV.

The system should:

1. Accept a CV in PDF format.
2. Extract structured information from the CV.
3. Store the extracted information as long-term memory.
4. Search job sources (LinkedIn, Indeed, company career pages, job APIs).
5. Retrieve relevant job descriptions.
6. Compare each job against the user's profile.
7. Rank jobs based on compatibility.
8. Identify missing skills.
9. Generate a report of the best opportunities.
10. Continuously improve recommendations as the user updates their profile.

The application should be built using LangGraph and follow a multi-agent architecture.

---

# Tech Stack

## Backend

* Python 3.12+
* FastAPI
* LangGraph
* LangChain
* PostgreSQL
* pgvector
* SQLAlchemy
* Alembic

## LLM Providers

Support multiple providers:

* OpenAI
* Anthropic
* Google Gemini
* OpenRouter
* Ollama

Use a provider abstraction layer.

---

# Architecture

## High-Level Flow

CV Upload
→ CV Analysis Agent
→ Memory Storage
→ Job Search Agents
→ Job Ranking Agent
→ Skill Gap Agent
→ Report Agent
→ User Dashboard

---

# Core Design Principles

## Long-Term Memory First

The system must never repeatedly parse the same CV.

The CV should be parsed once and transformed into structured memory.

Store:

* Skills
* Experience
* Education
* Certifications
* Projects
* Preferred Roles
* Preferred Locations
* Preferred Industries

Memory must persist across sessions.

---

## Agent Separation

Each agent has a single responsibility.

Avoid giant agents.

Prefer multiple specialized agents coordinated through LangGraph.

---

## Deterministic Workflows

Use LangGraph state transitions.

Avoid agent loops unless explicitly required.

Every node should have a clearly defined input and output.

---

# Agent Definitions

## 1. CV Analysis Agent

### Purpose

Extract structured information from uploaded CVs.

### Input

PDF file

### Responsibilities

* Extract text
* Identify skills
* Identify projects
* Identify experience
* Identify education
* Identify certifications
* Generate candidate summary

### Output

```python
{
    "skills": [],
    "experience": [],
    "projects": [],
    "education": [],
    "certifications": [],
    "summary": ""
}
```

### Tools

* PDF Parser
* LLM Extraction Tool

---

## 2. Memory Agent

### Purpose

Persist candidate information.

### Responsibilities

Store:

* Candidate profile
* Skills
* Experience
* Projects
* Search history
* Previously recommended jobs

### Storage

PostgreSQL + pgvector in a docker container

### Required Features

* Upsert profile
* Update skills
* Semantic retrieval
* Historical tracking

---

## 3. Job Search Agent

### Purpose

Discover jobs from multiple sources.

### Sources

Preferred:

* Adzuna API
* Jooble API
* Greenhouse job boards
* Lever job boards

Optional:

* LinkedIn
* Indeed

### Location

All job searches are restricted to **Karachi and Lahore, Pakistan**.

Location is configured in `app/core/config.py` via:
* `DEFAULT_SEARCH_LOCATION`: Defaults to "Karachi and Lahore, Pakistan"
* `ALLOWED_LOCATIONS`: Defaults to ["Karachi", "Lahore", "Pakistan"]

The JSearch client automatically:
1. Appends the default location to search queries
2. Filters out results that don't match allowed locations

### Responsibilities

* Search jobs (restricted to Karachi and Lahore, Pakistan)
* Normalize job data
* Remove duplicates

### Output

```python
{
    "title": "",
    "company": "",
    "location": "",
    "salary": "",
    "description": "",
    "source": "",
    "url": ""
}
```

---

## 4. Job Ranking Agent

### Purpose

Score jobs against the candidate profile.

### Factors

Skills Match: 40%

Experience Match: 30%

Project Relevance: 15%

Location Preference: 10%

Education Fit: 5%

### Output

```python
{
    "job_id": "",
    "match_score": 92,
    "reasons": []
}
```

---

## 5. Skill Gap Agent

### Purpose

Explain why a job is or is not a good fit.

### Example

Match Score: 88%

Strengths:

* Python
* LangGraph
* FastAPI

Missing:

* Docker
* Kubernetes

Recommendations:

* Learn Docker
* Complete Kubernetes project

---

## 6. Report Agent

### Purpose

Generate human-readable reports.

### Output Formats

* Markdown
* HTML
* JSON

### Example Sections

* Top Matches
* Missing Skills
* Emerging Trends
* Recommended Learning Path

---

# LangGraph State

Use TypedDict.

```python
from typing import TypedDict

class AgentState(TypedDict):
    candidate_profile: dict
    jobs: list
    ranked_jobs: list
    skill_gaps: list
    report: str
```

---

# LangGraph Workflow

```text
START
  |
  v
CV_ANALYSIS
  |
  v
MEMORY_UPDATE
  |
  v
JOB_SEARCH
  |
  v
JOB_RANKING
  |
  v
SKILL_GAP_ANALYSIS
  |
  v
REPORT_GENERATION
  |
  v
END
```

---

# Database Design

## candidates

```sql
id
name
email
summary
created_at
updated_at
```

## skills

```sql
id
candidate_id
skill_name
```

## experience

```sql
id
candidate_id
title
company
start_date
end_date
description
```

## projects

```sql
id
candidate_id
name
description
technologies
```

## jobs

```sql
id
external_id
title
company
location
salary
description
url
source
```

## job_matches

```sql
id
candidate_id
job_id
score
reasoning
created_at
```

---

# Vector Memory

Store embeddings for:

* CV summary
* Experience
* Projects
* Job descriptions

Use pgvector.

Enable:

* semantic similarity search
* historical recommendation analysis
* profile retrieval

---

# API Endpoints

## Upload CV

POST

```text
/api/v1/cv/upload
```

---

## Get Profile

GET

```text
/ api/v1/profile
```

---

## Search Jobs

POST

```text
/api/v1/jobs/search
```

---

## Get Recommendations

GET

```text
/api/v1/jobs/recommendations
```

---

## Generate Report

POST

```text
/api/v1/reports/generate
```

---

# Frontend Requirements

Create a dashboard with:

## Profile Section

* CV Upload
* Candidate Summary
* Skills

## Job Recommendations

* Match Score
* Missing Skills
* Apply Link

## Analytics

* Top Skills
* Skill Gaps
* Recommendation History

---

# Code Standards

## Python

* Type hints required
* Ruff
* Black
* Pytest

## Architecture

* Feature-based structure
* Dependency injection
* Repository pattern

## Avoid

* Global state
* Massive files
* Business logic in routes

---

# Folder Structure

```text
app/

├── api/
├── agents/
│   ├── cv_agent/
│   ├── memory_agent/
│   ├── search_agent/
│   ├── ranking_agent/
│   ├── gap_agent/
│   └── report_agent/
│
├── graph/
│   ├── state.py
│   ├── workflow.py
│
├── db/
├── models/
├── repositories/
├── services/
├── tools/
├── prompts/
├── tests/
└── main.py
```

---

# Future Enhancements

Phase 2:

* Automatic job application drafting
* Cover letter generation
* Resume optimization
* Interview preparation agent

Phase 3:

* Multi-user support
* Team accounts
* Weekly email digests
* Job market trend analysis

---

# Success Criteria

The system is successful when:

1. A user uploads a CV once.
2. The profile is stored permanently.
3. Jobs can be discovered automatically.
4. Jobs are ranked accurately.
5. Missing skills are identified.
6. Reports are generated automatically.
7. The architecture remains modular and agent-based.

---

# IMPORTANT INSTRUCTIONS

- always create a new git branch before working. Never edit/create/delete in the `main` branch
- use the command `python` instead of `python3` as i am on arch linux and not debian
- use relevant skills when required
- to start the FastAPI server use the command `source env/bin/activate && fastapi dev app/main.py --host 0.0.0.0 --port 8000`
- no need to test the application. i will test it my self.
