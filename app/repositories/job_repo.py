from sqlalchemy import select, or_
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.all import Job, JobMatch, SearchHistory
from app.core.config import settings


class JobRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def upsert(self, job_data: dict) -> Job:
        """Insert or update a job by external_id. Returns the Job record."""
        stmt = (
            pg_insert(Job)
            .values(**job_data)
            .on_conflict_do_update(
                index_elements=["external_id"],
                set_={
                    "title": job_data["title"],
                    "company": job_data["company"],
                    "location": job_data.get("location"),
                    "salary_min": job_data.get("salary_min"),
                    "salary_max": job_data.get("salary_max"),
                    "description": job_data.get("description"),
                    "url": job_data.get("url"),
                },
            )
            .returning(Job)
        )
        result = await self.session.execute(stmt)
        await self.session.commit()
        return result.scalar_one()

    async def upsert_many(self, jobs_data: list[dict]) -> list[Job]:
        """Upsert multiple jobs. Returns list of Job records."""
        jobs = []
        for data in jobs_data:
            job = await self.upsert(data)
            jobs.append(job)
        return jobs

    async def get_by_external_id(self, external_id: str) -> Job | None:
        result = await self.session.execute(
            select(Job).where(Job.external_id == external_id)
        )
        return result.scalar_one_or_none()

    async def get_by_id(self, job_id: int) -> Job | None:
        result = await self.session.execute(
            select(Job).where(Job.id == job_id)
        )
        return result.scalar_one_or_none()

    async def get_or_upsert(self, job_data: dict) -> Job:
        existing = await self.get_by_external_id(job_data["external_id"])
        if existing:
            return existing
        return await self.upsert(job_data)

    async def update_embedding(
        self, job_id: int, embedding: list[float]
    ) -> None:
        job = await self.get_by_id(job_id)
        if job:
            job.description_embedding = embedding
            await self.session.commit()

    async def search_by_embedding(
        self,
        embedding: list[float],
        candidate_id: int,
        limit: int = 20,
        similarity_threshold: float = 0.5,
    ) -> list[tuple[Job, float]]:
        """Find jobs similar to the given embedding using cosine similarity."""
        # Build location filter conditions
        allowed_locations = settings.ALLOWED_LOCATIONS
        location_filters = []
        for loc in allowed_locations:
            location_filters.append(Job.location.ilike(f"%{loc}%"))
        
        query = (
            select(
                Job,
                Job.description_embedding.cosine_distance(embedding).label(
                    "similarity"
                ),
            )
            .where(Job.description_embedding.isnot(None))
            .where(
                Job.description_embedding.cosine_distance(embedding)
                < (1 - similarity_threshold)
            )
            .where(or_(*location_filters))
            .order_by("similarity")
            .limit(limit)
        )
        result = await self.session.execute(query)
        return [(row[0], 1 - row[1]) for row in result.all()]

    async def get_all_with_embeddings(
        self, limit: int = 100
    ) -> list[Job]:
        result = await self.session.execute(
            select(Job)
            .where(Job.description_embedding.isnot(None))
            .limit(limit)
        )
        return list(result.scalars().all())


class MatchRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def upsert_match(
        self,
        candidate_id: int,
        job_id: int,
        score: int,
        reasoning: str | None = None,
    ) -> JobMatch:
        """Create or update a job match."""
        result = await self.session.execute(
            select(JobMatch).where(
                JobMatch.candidate_id == candidate_id,
                JobMatch.job_id == job_id,
            )
        )
        existing = result.scalar_one_or_none()
        if existing:
            existing.score = score
            existing.reasoning = reasoning
            await self.session.commit()
            await self.session.refresh(existing)
            return existing

        match = JobMatch(
            candidate_id=candidate_id,
            job_id=job_id,
            score=score,
            reasoning=reasoning,
        )
        self.session.add(match)
        await self.session.commit()
        await self.session.refresh(match)
        return match

    async def get_candidate_matches(
        self, candidate_id: int, limit: int = 50
    ) -> list[JobMatch]:
        result = await self.session.execute(
            select(JobMatch)
            .where(JobMatch.candidate_id == candidate_id)
            .order_by(JobMatch.score.desc())
            .limit(limit)
        )
        return list(result.scalars().all())

    async def get_match_with_job(
        self, candidate_id: int, job_id: int
    ) -> JobMatch | None:
        result = await self.session.execute(
            select(JobMatch).where(
                JobMatch.candidate_id == candidate_id,
                JobMatch.job_id == job_id,
            )
        )
        return result.scalar_one_or_none()


class SearchHistoryRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(
        self,
        candidate_id: int,
        query: str,
        filters: str | None = None,
    ) -> SearchHistory:
        entry = SearchHistory(
            candidate_id=candidate_id,
            query=query,
            filters=filters,
        )
        self.session.add(entry)
        await self.session.commit()
        await self.session.refresh(entry)
        return entry

    async def get_recent(
        self, candidate_id: int, limit: int = 10
    ) -> list[SearchHistory]:
        result = await self.session.execute(
            select(SearchHistory)
            .where(SearchHistory.candidate_id == candidate_id)
            .order_by(SearchHistory.created_at.desc())
            .limit(limit)
        )
        return list(result.scalars().all())
