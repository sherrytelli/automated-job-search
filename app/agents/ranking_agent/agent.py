import logging
from dataclasses import dataclass

from langchain_core.prompts import ChatPromptTemplate
from langchain_google_genai import ChatGoogleGenerativeAI
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.ranking_agent.models import RankingResult, RankingScore
from app.agents.ranking_agent.prompts import RANKING_PROMPT
from app.core.config import settings
from app.core.llm_utils import extract_llm_text
from app.models.all import Candidate, Job
from app.repositories.job_repo import MatchRepository

logger = logging.getLogger(__name__)

# Weights from the implementation plan
WEIGHT_SKILLS = 0.40
WEIGHT_EXPERIENCE = 0.30
WEIGHT_PROJECTS = 0.15
WEIGHT_LOCATION = 0.10
WEIGHT_EDUCATION = 0.05


def get_llm() -> ChatGoogleGenerativeAI:
    return ChatGoogleGenerativeAI(
        model="gemini-3.1-flash-lite",
        google_api_key=settings.GOOGLE_API_KEY,
        temperature=0,
    )


@dataclass
class CandidateContext:
    """Flattened candidate data for prompt rendering."""

    name: str | None
    summary: str | None
    skills: str
    experience: str
    projects: str
    education: str
    location: str | None


@dataclass
class JobContext:
    """Flattened job data for prompt rendering."""

    job_id: int
    title: str
    company: str
    location: str | None
    salary: str
    description: str | None


def _build_candidate_context(candidate: Candidate) -> CandidateContext:
    skills = ", ".join(s.skill_name for s in candidate.skills) or "None"
    experience = (
        "; ".join(
            f"{e.title} at {e.company} ({e.start_date or '?'} - {e.end_date or '?'})"
            for e in candidate.experiences
        )
        or "None"
    )
    projects = (
        "; ".join(
            f"{p.name}: {p.description or ''} [Tech: {p.technologies or ''}]"
            for p in candidate.projects
        )
        or "None"
    )
    education = (
        "; ".join(
            f"{e.degree or ''} in {e.field or ''} from {e.institution}"
            for e in candidate.education
        )
        or "None"
    )

    return CandidateContext(
        name=candidate.name,
        summary=candidate.summary,
        skills=skills,
        experience=experience,
        projects=projects,
        education=education,
        location=None,
    )


def _build_job_context(job: Job) -> JobContext:
    salary = "Not specified"
    if job.salary_min and job.salary_max:
        salary = f"${job.salary_min:,} - ${job.salary_max:,}"
    elif job.salary_min:
        salary = f"From ${job.salary_min:,}"
    elif job.salary_max:
        salary = f"Up to ${job.salary_max:,}"

    return JobContext(
        job_id=job.id,
        title=job.title,
        company=job.company,
        location=job.location,
        salary=salary,
        description=job.description[:3000] if job.description else None,
    )


async def _llm_rank(
    candidate_ctx: CandidateContext,
    job_ctx: JobContext,
) -> tuple[int, str, RankingScore]:
    """Use LLM to produce a nuanced ranking for a single job."""
    llm = get_llm()
    prompt = ChatPromptTemplate.from_template(RANKING_PROMPT)
    chain = prompt | llm

    result = await chain.ainvoke(
        {
            "candidate_name": candidate_ctx.name or "Not specified",
            "candidate_summary": candidate_ctx.summary or "Not specified",
            "candidate_skills": candidate_ctx.skills,
            "candidate_experience": candidate_ctx.experience,
            "candidate_projects": candidate_ctx.projects,
            "candidate_education": candidate_ctx.education,
            "candidate_location": candidate_ctx.location or "Not specified",
            "job_title": job_ctx.title,
            "job_company": job_ctx.company,
            "job_location": job_ctx.location or "Not specified",
            "job_salary": job_ctx.salary,
            "job_description": job_ctx.description or "Not available",
        }
    )

    raw = extract_llm_text(result.content)
    return _parse_ranking_response(raw, job_ctx.job_id)


def _parse_ranking_response(raw: str, job_id: int) -> tuple[int, str, RankingScore]:
    """Parse LLM response into structured ranking.

    Attempts JSON parsing first, falls back to heuristic extraction.
    Strips markdown code fences and control characters if present.
    """
    import json
    import re

    cleaned = raw.strip()
    # Strip markdown code fences: ```json ... ``` or ``` ... ```
    match = re.search(r"```(?:json)?\s*\n?(.*?)\n?\s*```", cleaned, re.DOTALL)
    if match:
        cleaned = match.group(1).strip()

    # Remove control characters except newlines and tabs
    cleaned = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", cleaned)

    try:
        data = json.loads(cleaned)
        total = int(data.get("total_score", 0))
        reasoning = data.get("reasoning", "")
        scores_raw = data.get("scores", {})
        scores = RankingScore(
            skills_match=float(scores_raw.get("skills_match", 0)),
            experience_match=float(scores_raw.get("experience_match", 0)),
            project_relevance=float(scores_raw.get("project_relevance", 0)),
            location_preference=float(scores_raw.get("location_preference", 0)),
            education_fit=float(scores_raw.get("education_fit", 0)),
        )
        return total, reasoning, scores
    except (json.JSONDecodeError, KeyError, ValueError):
        logger.warning(
            "Failed to parse LLM ranking response for job %d, using fallback",
            job_id,
        )
        return (
            50,
            raw,
            RankingScore(
                skills_match=50,
                experience_match=50,
                project_relevance=50,
                location_preference=50,
                education_fit=50,
            ),
        )


def _compute_weighted_score(scores: RankingScore) -> int:
    """Compute the weighted total score from individual factor scores."""
    total = (
        scores.skills_match * WEIGHT_SKILLS
        + scores.experience_match * WEIGHT_EXPERIENCE
        + scores.project_relevance * WEIGHT_PROJECTS
        + scores.location_preference * WEIGHT_LOCATION
        + scores.education_fit * WEIGHT_EDUCATION
    )
    return round(total)


async def rank_job(
    candidate: Candidate,
    job: Job,
) -> RankingResult:
    """Rank a single job against the candidate profile."""
    candidate_ctx = _build_candidate_context(candidate)
    job_ctx = _build_job_context(job)

    total_llm, reasoning, llm_scores = await _llm_rank(candidate_ctx, job_ctx)

    weighted = _compute_weighted_score(llm_scores)
    # Blend LLM total with weighted calculation for balance
    final_score = round((total_llm + weighted) / 2)

    return RankingResult(
        job_id=job.id,
        total_score=final_score,
        reasoning=reasoning,
        scores=llm_scores,
    )


async def rank_jobs(
    candidate: Candidate,
    jobs: list[Job],
) -> list[RankingResult]:
    """Rank multiple jobs against the candidate profile.

    Returns results sorted by score descending.
    """
    results: list[RankingResult] = []
    for job in jobs:
        try:
            result = await rank_job(candidate, job)
            results.append(result)
        except Exception:
            logger.exception("Failed to rank job %d", job.id)
            results.append(
                RankingResult(
                    job_id=job.id,
                    total_score=0,
                    reasoning="Ranking failed due to an error.",
                    scores=RankingScore(
                        skills_match=0,
                        experience_match=0,
                        project_relevance=0,
                        location_preference=0,
                        education_fit=0,
                    ),
                )
            )

    results.sort(key=lambda r: r.total_score, reverse=True)
    return results


async def rank_and_store(
    db: AsyncSession,
    candidate: Candidate,
    jobs: list[Job],
) -> list[RankingResult]:
    """Rank jobs and persist matches in the database."""
    results = await rank_jobs(candidate, jobs)
    match_repo = MatchRepository(db)

    for result in results:
        await match_repo.upsert_match(
            candidate_id=candidate.id,
            job_id=result.job_id,
            score=result.total_score,
            reasoning=result.reasoning,
        )

    logger.info(
        "Ranked and stored %d matches for candidate %d",
        len(results),
        candidate.id,
    )
    return results
