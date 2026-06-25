import json
import logging

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.gap_agent.agent import analyze_job_gaps
from app.agents.memory_agent.agent import (
    find_similar_jobs,
    store_candidate_embedding,
    store_job_embeddings,
)
from app.agents.ranking_agent.agent import rank_and_store, rank_job
from app.agents.search_agent.agent import generate_search_query
from app.api.deps import get_current_user_id, get_db
from app.core.exceptions import BadRequestException, NotFoundException
from app.repositories.candidate_repo import CandidateRepository
from app.repositories.job_repo import JobRepository, SearchHistoryRepository
from app.tools.jsearch_client import JSearchAPIError, JSearchClient

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/jobs", tags=["jobs"])


class JobSearchRequest(BaseModel):
    query: str | None = None
    location: str | None = None
    num_pages: int = 1
    date_posted: str = "all"


class JobResponse(BaseModel):
    id: int
    external_id: str
    title: str
    company: str
    location: str | None
    salary_min: int | None
    salary_max: int | None
    description: str | None
    url: str | None
    source: str


class JobSearchResponse(BaseModel):
    jobs: list[JobResponse]
    total: int
    query_used: str


class RankingScoresResponse(BaseModel):
    skills_match: float
    experience_match: float
    project_relevance: float
    location_preference: float
    education_fit: float


class CandidateJobResponse(JobResponse):
    match_score: int | None = None
    reasoning: str | None = None
    scores: RankingScoresResponse | None = None


class CandidateJobsResponse(BaseModel):
    jobs: list[CandidateJobResponse]
    total: int


class SkillGapResponse(BaseModel):
    match_score: int
    strengths: list[str]
    missing_skills: list[str]
    recommendations: list[str]
    transferable_skills: list[str]


class JobAnalysisResponse(BaseModel):
    job: CandidateJobResponse
    skill_gap: SkillGapResponse


@router.post("/search", response_model=JobSearchResponse)
async def search_jobs(
    body: JobSearchRequest,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Search for jobs via JSearch API, store them, and generate embeddings."""
    candidate_repo = CandidateRepository(db)
    candidate = await candidate_repo.get_by_user_id(int(user_id))
    if not candidate:
        raise NotFoundException("No profile found. Upload a CV first.")

    search_query = body.query
    if not search_query:
        skills = [s.skill_name for s in candidate.skills]
        titles = [e.title for e in candidate.experiences]
        search_query = await generate_search_query(
            skills=skills,
            experience_titles=titles,
            summary=candidate.summary,
            location=body.location,
        )

    try:
        client = JSearchClient()
        raw_jobs = await client.search(
            query=search_query,
            location=body.location or "",
            num_pages=body.num_pages,
            date_posted=body.date_posted,
        )
    except JSearchAPIError as e:
        raise BadRequestException(f"Job search failed: {e}") from e

    if not raw_jobs:
        return JobSearchResponse(jobs=[], total=0, query_used=search_query)

    job_repo = JobRepository(db)
    stored_jobs = await job_repo.upsert_many(raw_jobs)

    await store_job_embeddings(db, [j.id for j in stored_jobs])

    history_repo = SearchHistoryRepository(db)
    await history_repo.create(
        candidate_id=candidate.id,
        query=search_query,
        filters=json.dumps(
            {
                "location": body.location,
                "num_pages": body.num_pages,
                "date_posted": body.date_posted,
            }
        ),
    )

    return JobSearchResponse(
        jobs=[
            JobResponse(
                id=j.id,
                external_id=j.external_id,
                title=j.title,
                company=j.company,
                location=j.location,
                salary_min=j.salary_min,
                salary_max=j.salary_max,
                description=j.description,
                url=j.url,
                source=j.source,
            )
            for j in stored_jobs
        ],
        total=len(stored_jobs),
        query_used=search_query,
    )


@router.get("/recommendations", response_model=CandidateJobsResponse)
async def get_recommendations(
    limit: int = 20,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Get ranked job recommendations using LLM-based scoring.

    First finds semantically similar jobs via pgvector, then ranks them
    with the ranking agent using weighted multi-factor scoring.
    """
    candidate_repo = CandidateRepository(db)
    candidate = await candidate_repo.get_by_user_id(int(user_id))
    if not candidate:
        raise NotFoundException("No profile found. Upload a CV first.")

    await store_candidate_embedding(db, candidate.id)

    similar = await find_similar_jobs(
        db, candidate.id, limit=limit, similarity_threshold=0.3
    )

    if not similar:
        return CandidateJobsResponse(jobs=[], total=0)

    jobs = [job for job, _ in similar]
    rankings = await rank_and_store(db, candidate, jobs)

    job_map = {job.id: job for job in jobs}
    return CandidateJobsResponse(
        jobs=[
            CandidateJobResponse(
                id=ranking.job_id,
                external_id=job_map[ranking.job_id].external_id,
                title=job_map[ranking.job_id].title,
                company=job_map[ranking.job_id].company,
                location=job_map[ranking.job_id].location,
                salary_min=job_map[ranking.job_id].salary_min,
                salary_max=job_map[ranking.job_id].salary_max,
                description=job_map[ranking.job_id].description,
                url=job_map[ranking.job_id].url,
                source=job_map[ranking.job_id].source,
                match_score=ranking.total_score,
                reasoning=ranking.reasoning,
                scores=RankingScoresResponse(
                    skills_match=ranking.scores.skills_match,
                    experience_match=ranking.scores.experience_match,
                    project_relevance=ranking.scores.project_relevance,
                    location_preference=ranking.scores.location_preference,
                    education_fit=ranking.scores.education_fit,
                ),
            )
            for ranking in rankings
        ],
        total=len(rankings),
    )


@router.get("/{job_id}/analysis", response_model=JobAnalysisResponse)
async def get_job_analysis(
    job_id: int,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Get detailed skill gap analysis for a specific job.

    Ranks the job against the candidate profile and generates a
    detailed analysis with strengths, missing skills, and recommendations.
    """
    candidate_repo = CandidateRepository(db)
    candidate = await candidate_repo.get_by_user_id(int(user_id))
    if not candidate:
        raise NotFoundException("No profile found. Upload a CV first.")

    job_repo = JobRepository(db)
    job = await job_repo.get_by_id(job_id)
    if not job:
        raise NotFoundException(f"Job {job_id} not found.")

    ranking = await rank_job(candidate, job)
    skill_gap = await analyze_job_gaps(
        db, candidate, job, ranking.total_score
    )

    return JobAnalysisResponse(
        job=CandidateJobResponse(
            id=job.id,
            external_id=job.external_id,
            title=job.title,
            company=job.company,
            location=job.location,
            salary_min=job.salary_min,
            salary_max=job.salary_max,
            description=job.description,
            url=job.url,
            source=job.source,
            match_score=ranking.total_score,
            reasoning=ranking.reasoning,
            scores=RankingScoresResponse(
                skills_match=ranking.scores.skills_match,
                experience_match=ranking.scores.experience_match,
                project_relevance=ranking.scores.project_relevance,
                location_preference=ranking.scores.location_preference,
                education_fit=ranking.scores.education_fit,
            ),
        ),
        skill_gap=SkillGapResponse(
            match_score=skill_gap.match_score,
            strengths=skill_gap.strengths,
            missing_skills=skill_gap.missing_skills,
            recommendations=skill_gap.recommendations,
            transferable_skills=skill_gap.transferable_skills,
        ),
    )
