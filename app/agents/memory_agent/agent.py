import logging

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.all import Job
from app.repositories.candidate_repo import CandidateRepository
from app.repositories.job_repo import JobRepository
from app.services.embedding_service import (
    build_candidate_embedding_text,
    build_job_embedding_text,
    embed_text,
)

logger = logging.getLogger(__name__)


async def store_candidate_embedding(
    db: AsyncSession,
    candidate_id: int,
) -> list[float] | None:
    """Generate and store the candidate's profile embedding.

    Builds a text representation from summary, skills, experience, and projects,
    then generates an embedding and stores it on the candidate record.
    """
    repo = CandidateRepository(db)
    candidate = await repo.get_by_id(candidate_id)
    if not candidate:
        logger.warning("Candidate %d not found for embedding", candidate_id)
        return None

    text = build_candidate_embedding_text(
        summary=candidate.summary,
        skills=[s.skill_name for s in candidate.skills],
        experience_titles=[e.title for e in candidate.experiences],
        project_techs=[
            tech
            for p in candidate.projects
            for tech in (p.technologies or "").split(",")
            if tech.strip()
        ],
    )

    if not text:
        logger.info("No data to embed for candidate %d", candidate_id)
        return None

    embedding = await embed_text(text)
    candidate.summary_embedding = embedding
    await db.commit()
    logger.info("Stored embedding for candidate %d", candidate_id)
    return embedding


async def store_job_embeddings(
    db: AsyncSession,
    job_ids: list[int],
) -> int:
    """Generate and store embeddings for jobs that don't have them yet.

    Returns the number of jobs that received new embeddings.
    """
    repo = JobRepository(db)
    count = 0

    for job_id in job_ids:
        job = await repo.get_by_id(job_id)
        if not job or job.description_embedding is not None:
            continue

        text = build_job_embedding_text(
            title=job.title,
            company=job.company,
            description=job.description,
            location=job.location,
        )
        if not text:
            continue

        embedding = await embed_text(text)
        job.description_embedding = embedding
        count += 1

    if count > 0:
        await db.commit()
        logger.info("Stored embeddings for %d jobs", count)

    return count


async def find_similar_jobs(
    db: AsyncSession,
    candidate_id: int,
    limit: int = 20,
    similarity_threshold: float = 0.5,
) -> list[tuple[Job, float]]:
    """Find jobs semantically similar to the candidate's profile."""
    candidate_repo = CandidateRepository(db)
    job_repo = JobRepository(db)

    candidate = await candidate_repo.get_by_id(candidate_id)
    if not candidate or candidate.summary_embedding is None:
        logger.info(
            "No candidate embedding for %d, returning empty", candidate_id
        )
        return []

    results = await job_repo.search_by_embedding(
        embedding=candidate.summary_embedding,
        candidate_id=candidate_id,
        limit=limit,
        similarity_threshold=similarity_threshold,
    )
    return results
