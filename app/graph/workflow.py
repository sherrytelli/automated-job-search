import json
import logging
from datetime import datetime
from typing import Any, Literal

from langgraph.graph import END, START, StateGraph
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.cv_agent.agent import parse_cv
from app.agents.gap_agent.agent import analyze_skill_gap
from app.agents.memory_agent.agent import (
    find_similar_jobs,
    store_candidate_embedding,
    store_job_embeddings,
)
from app.agents.ranking_agent.agent import rank_and_store
from app.agents.report_agent.agent import format_report, generate_report_data
from app.agents.search_agent.agent import generate_search_query
from app.core.config import settings
from app.graph.state import AgentState
from app.models.all import Job, JobMatch
from app.repositories.candidate_repo import CandidateRepository
from app.repositories.job_repo import (
    JobRepository,
    MatchRepository,
    SearchHistoryRepository,
)
from app.repositories.report_repo import ReportRepository
from app.tools.jsearch_client import JSearchAPIError, JSearchClient

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Node implementations
# ---------------------------------------------------------------------------


async def cv_analysis_node(state: AgentState, db: AsyncSession) -> dict[str, Any]:
    """Parse CV text and build candidate profile, or load existing profile.

    Skips parsing if the candidate already has a profile in the database.
    """
    candidate_id = state["candidate_id"]
    candidate_repo = CandidateRepository(db)

    candidate = await candidate_repo.get_by_id(candidate_id)

    # If profile already exists and no new CV text provided, skip parsing
    if candidate and not state.get("cv_text"):
        return {
            "candidate_profile": {
                "id": candidate.id,
                "name": candidate.name,
                "email": candidate.email,
                "summary": candidate.summary,
                "skills": [s.skill_name for s in candidate.skills],
                "experience": [
                    {
                        "title": e.title,
                        "company": e.company,
                        "start_date": e.start_date,
                        "end_date": e.end_date,
                        "description": e.description,
                    }
                    for e in candidate.experiences
                ],
                "projects": [
                    {
                        "name": p.name,
                        "description": p.description,
                        "technologies": p.technologies,
                    }
                    for p in candidate.projects
                ],
                "education": [
                    {
                        "institution": e.institution,
                        "degree": e.degree,
                        "field": e.field,
                        "start_date": e.start_date,
                        "end_date": e.end_date,
                    }
                    for e in candidate.education
                ],
                "certifications": [
                    {
                        "name": c.name,
                        "issuer": c.issuer,
                        "date": c.date,
                    }
                    for c in candidate.certifications
                ],
            },
        }

    # Parse new CV text
    cv_text = state.get("cv_text", "")
    if not cv_text:
        return {"error": "No CV text provided and no existing profile found."}

    extraction = await parse_cv(cv_text)

    # Store extracted data
    from app.repositories.user_repo import UserRepository

    user_repo = UserRepository(db)
    user = await user_repo.get_by_id(candidate_id)
    user_email = user.email if user else None

    if candidate:
        await candidate_repo.clear_submodels(candidate.id)
        candidate = await candidate_repo.update(
            candidate,
            name=extraction.name or (user_email.split("@")[0] if user_email else None),
            email=user_email,
            summary=extraction.summary,
        )
    else:
        candidate = await candidate_repo.create(
            user_id=candidate_id,
            name=extraction.name or (user_email.split("@")[0] if user_email else None),
            email=user_email,
            summary=extraction.summary,
        )

    await candidate_repo.add_skills(candidate.id, extraction.skills)

    await candidate_repo.add_experiences(
        candidate.id,
        [
            {
                "title": exp.title,
                "company": exp.company,
                "start_date": exp.start_date,
                "end_date": exp.end_date,
                "description": exp.description,
            }
            for exp in extraction.experience
        ],
    )

    await candidate_repo.add_projects(
        candidate.id,
        [
            {
                "name": proj.name,
                "description": proj.description,
                "technologies": proj.technologies,
            }
            for proj in extraction.projects
        ],
    )

    await candidate_repo.add_education(
        candidate.id,
        [
            {
                "institution": edu.institution,
                "degree": edu.degree,
                "field": edu.field,
                "start_date": edu.start_date,
                "end_date": edu.end_date,
            }
            for edu in extraction.education
        ],
    )

    await candidate_repo.add_certifications(
        candidate.id,
        [
            {
                "name": cert.name,
                "issuer": cert.issuer,
                "date": cert.date,
            }
            for cert in extraction.certifications
        ],
    )

    # Re-fetch to get full profile
    candidate = await candidate_repo.get_by_id(candidate.id)

    return {
        "candidate_id": candidate.id,
        "candidate_profile": {
            "id": candidate.id,
            "name": candidate.name,
            "email": candidate.email,
            "summary": candidate.summary,
            "skills": [s.skill_name for s in candidate.skills],
            "experience": [
                {
                    "title": e.title,
                    "company": e.company,
                    "start_date": e.start_date,
                    "end_date": e.end_date,
                    "description": e.description,
                }
                for e in candidate.experiences
            ],
            "projects": [
                {
                    "name": p.name,
                    "description": p.description,
                    "technologies": p.technologies,
                }
                for p in candidate.projects
            ],
            "education": [
                {
                    "institution": e.institution,
                    "degree": e.degree,
                    "field": e.field,
                    "start_date": e.start_date,
                    "end_date": e.end_date,
                }
                for e in candidate.education
            ],
            "certifications": [
                {
                    "name": c.name,
                    "issuer": c.issuer,
                    "date": c.date,
                }
                for c in candidate.certifications
            ],
        },
    }


async def memory_update_node(state: AgentState, db: AsyncSession) -> dict[str, Any]:
    """Generate and store the candidate's profile embedding."""
    candidate_id = state["candidate_id"]
    await store_candidate_embedding(db, candidate_id)
    return {}


async def job_search_node(state: AgentState, db: AsyncSession) -> dict[str, Any]:
    """Search for jobs via JSearch API and store them."""
    candidate_id = state["candidate_id"]
    candidate_repo = CandidateRepository(db)
    candidate = await candidate_repo.get_by_id(candidate_id)

    if not candidate:
        return {"error": "Candidate profile not found.", "jobs": []}

    # Determine search query
    search_query = state.get("search_query_override")
    if not search_query:
        skills = [s.skill_name for s in candidate.skills]
        titles = [e.title for e in candidate.experiences]
        search_query = await generate_search_query(
            skills=skills,
            experience_titles=titles,
            summary=candidate.summary,
            location=state.get("search_location"),
        )

    # Call JSearch API
    try:
        client = JSearchClient()
        search_location = state.get("search_location") or ""
        # If location matches default (multi-city), let client search each city separately
        if search_location and search_location.lower() == settings.DEFAULT_SEARCH_LOCATION.lower():
            search_location = ""
        raw_jobs = await client.search(
            query=search_query,
            location=search_location,
            num_pages=state.get("num_pages", 1),
        )
    except JSearchAPIError as e:
        logger.error("JSearch API error: %s", e)
        return {
            "error": f"Job search failed: {e}",
            "jobs": [],
            "search_query": search_query,
        }

    if not raw_jobs:
        return {"jobs": [], "search_query": search_query}

    # Store jobs
    job_repo = JobRepository(db)
    stored_jobs = await job_repo.upsert_many(raw_jobs)

    # Generate embeddings for new jobs
    await store_job_embeddings(db, [j.id for j in stored_jobs])

    # Log search history
    history_repo = SearchHistoryRepository(db)
    await history_repo.create(
        candidate_id=candidate_id,
        query=search_query,
        filters=json.dumps({"location": state.get("search_location")}),
    )

    jobs_data = [
        {
            "id": j.id,
            "external_id": j.external_id,
            "title": j.title,
            "company": j.company,
            "location": j.location,
            "salary_min": j.salary_min,
            "salary_max": j.salary_max,
            "description": j.description,
            "url": j.url,
            "source": j.source,
        }
        for j in stored_jobs
    ]

    return {"jobs": jobs_data, "search_query": search_query}


async def job_ranking_node(state: AgentState, db: AsyncSession) -> dict[str, Any]:
    """Rank jobs against the candidate profile using LLM-based scoring."""
    candidate_id = state["candidate_id"]
    candidate_repo = CandidateRepository(db)
    candidate = await candidate_repo.get_by_id(candidate_id)

    if not candidate:
        return {"error": "Candidate not found.", "ranked_jobs": []}

    # Find semantically similar jobs first
    similar = await find_similar_jobs(
        db, candidate_id, limit=20, similarity_threshold=0.3
    )

    if not similar:
        # Fallback: rank all jobs from state
        job_ids = [j["id"] for j in state.get("jobs", [])]
        if not job_ids:
            return {"ranked_jobs": []}

        job_repo = JobRepository(db)
        jobs = []
        for jid in job_ids:
            job = await job_repo.get_by_id(jid)
            if job:
                jobs.append(job)
    else:
        jobs = [job for job, _ in similar]

    if not jobs:
        return {"ranked_jobs": []}

    # Rank and store matches
    rankings = await rank_and_store(db, candidate, jobs)

    job_map = {job.id: job for job in jobs}
    ranked_jobs_data = [
        {
            "job_id": r.job_id,
            "title": job_map[r.job_id].title,
            "company": job_map[r.job_id].company,
            "location": job_map[r.job_id].location,
            "salary_min": job_map[r.job_id].salary_min,
            "salary_max": job_map[r.job_id].salary_max,
            "description": job_map[r.job_id].description,
            "url": job_map[r.job_id].url,
            "source": job_map[r.job_id].source,
            "match_score": r.total_score,
            "reasoning": r.reasoning,
            "scores": {
                "skills_match": r.scores.skills_match,
                "experience_match": r.scores.experience_match,
                "project_relevance": r.scores.project_relevance,
                "location_preference": r.scores.location_preference,
                "education_fit": r.scores.education_fit,
            },
        }
        for r in rankings
    ]

    return {"ranked_jobs": ranked_jobs_data}


async def skill_gap_node(state: AgentState, db: AsyncSession) -> dict[str, Any]:
    """Analyze skill gaps for the top-ranked jobs."""
    candidate_id = state["candidate_id"]
    candidate_repo = CandidateRepository(db)
    candidate = await candidate_repo.get_by_id(candidate_id)

    if not candidate:
        return {"error": "Candidate not found.", "skill_gaps": []}

    ranked_jobs = state.get("ranked_jobs", [])
    if not ranked_jobs:
        return {"skill_gaps": []}

    job_repo = JobRepository(db)
    skill_gaps = []

    # Analyze top 10 jobs
    for job_data in ranked_jobs[:10]:
        job = await job_repo.get_by_id(job_data["job_id"])
        if not job:
            continue

        analysis = await analyze_skill_gap(
            candidate, job, job_data["match_score"]
        )
        skill_gaps.append(
            {
                "job_id": job_data["job_id"],
                "title": job_data["title"],
                "company": job_data["company"],
                "match_score": analysis.match_score,
                "strengths": analysis.strengths,
                "missing_skills": analysis.missing_skills,
                "recommendations": analysis.recommendations,
                "transferable_skills": analysis.transferable_skills,
            }
        )

    return {"skill_gaps": skill_gaps}


async def report_generation_node(state: AgentState, db: AsyncSession) -> dict[str, Any]:
    """Generate a formatted report from ranked jobs and skill gaps."""
    candidate_id = state["candidate_id"]
    candidate_repo = CandidateRepository(db)
    candidate = await candidate_repo.get_by_id(candidate_id)

    if not candidate:
        return {"error": "Candidate not found.", "report": "", "report_data": {}}

    # Get matches from DB (they were stored by rank_and_store)
    match_repo = MatchRepository(db)
    matches = await match_repo.get_candidate_matches(candidate_id, limit=50)

    if not matches:
        return {
            "report": "No job matches found. Please search for jobs first.",
            "report_data": {},
        }

    job_repo = JobRepository(db)
    job_matches: list[tuple[JobMatch, Job]] = []
    for match in matches:
        job = await job_repo.get_by_id(match.job_id)
        if job:
            job_matches.append((match, job))

    if not job_matches:
        return {
            "report": "No valid job matches found.",
            "report_data": {},
        }

    # Generate report data via LLM + heuristics
    report_data = await generate_report_data(candidate, job_matches)

    # Format report
    output_format = state.get("report_format", "markdown")
    report_content = await format_report(
        report_data,
        candidate.name or "Candidate",
        output_format=output_format,
    )

    # Store report in DB
    title = f"Job Search Report - {datetime.now().strftime('%Y-%m-%d %H:%M')}"
    report_repo = ReportRepository(db)
    await report_repo.create(
        candidate_id=candidate_id,
        title=title,
        content=report_content,
        output_format=output_format,
    )

    return {
        "report": report_content,
        "report_data": report_data.model_dump(),
    }


# ---------------------------------------------------------------------------
# Routing functions
# ---------------------------------------------------------------------------


def route_after_search(state: AgentState) -> Literal["job_ranking", "__end__"]:
    """Route based on whether jobs were found."""
    if state.get("error") or not state.get("jobs"):
        return END
    return "job_ranking"


def route_after_cv_analysis(state: AgentState) -> Literal["memory_update", "__end__"]:
    """Route based on whether CV analysis succeeded."""
    if state.get("error"):
        return END
    return "memory_update"


# ---------------------------------------------------------------------------
# Error-handling wrapper
# ---------------------------------------------------------------------------


def _make_safe_node(node_fn, db: AsyncSession):
    """Wrap a node function with error handling."""

    async def safe_node(state: AgentState) -> dict[str, Any]:
        try:
            return await node_fn(state, db)
        except Exception as e:
            logger.exception("Node %s failed", node_fn.__name__)
            return {"error": f"{node_fn.__name__} failed: {e}"}

    return safe_node


# ---------------------------------------------------------------------------
# Graph builder
# ---------------------------------------------------------------------------


def build_workflow(db: AsyncSession) -> StateGraph:
    """Build and compile the full LangGraph workflow.

    Each node is wrapped with error handling and given the DB session.
    """
    builder = StateGraph(AgentState)

    # Add nodes with DB session binding
    builder.add_node(
        "cv_analysis",
        _make_safe_node(cv_analysis_node, db),
    )
    builder.add_node(
        "memory_update",
        _make_safe_node(memory_update_node, db),
    )
    builder.add_node(
        "job_search",
        _make_safe_node(job_search_node, db),
    )
    builder.add_node(
        "job_ranking",
        _make_safe_node(job_ranking_node, db),
    )
    builder.add_node(
        "skill_gap",
        _make_safe_node(skill_gap_node, db),
    )
    builder.add_node(
        "report_generation",
        _make_safe_node(report_generation_node, db),
    )

    # Edges
    builder.add_edge(START, "cv_analysis")
    builder.add_conditional_edges(
        "cv_analysis",
        route_after_cv_analysis,
        {"memory_update": "memory_update", END: END},
    )
    builder.add_edge("memory_update", "job_search")
    builder.add_conditional_edges(
        "job_search",
        route_after_search,
        {"job_ranking": "job_ranking", END: END},
    )
    builder.add_edge("job_ranking", "skill_gap")
    builder.add_edge("skill_gap", "report_generation")
    builder.add_edge("report_generation", END)

    return builder.compile()


async def run_workflow(
    db: AsyncSession,
    candidate_id: int,
    cv_text: str | None = None,
    search_query: str | None = None,
    search_location: str | None = None,
    num_pages: int = 1,
    report_format: str = "markdown",
) -> AgentState:
    """Execute the full job discovery workflow for a candidate.

    This is the main entry point for running the end-to-end pipeline.
    """
    workflow = build_workflow(db)

    initial_state: AgentState = {
        "candidate_id": candidate_id,
        "cv_text": cv_text,
        "search_query_override": search_query,
        "search_location": search_location,
        "num_pages": num_pages,
        "report_format": report_format,
    }

    result = await workflow.ainvoke(initial_state)
    return result
