import logging
from datetime import datetime

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.memory_agent.agent import store_candidate_embedding
from app.agents.report_agent.agent import format_report, generate_report_data
from app.api.deps import get_current_user_id, get_db
from app.core.exceptions import BadRequestException, NotFoundException
from app.repositories.candidate_repo import CandidateRepository
from app.repositories.job_repo import JobRepository, MatchRepository
from app.repositories.report_repo import ReportRepository

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/reports", tags=["reports"])


class ReportGenerateRequest(BaseModel):
    format: str = "markdown"
    title: str | None = None


class JobMatchSummaryResponse(BaseModel):
    job_id: int
    title: str
    company: str
    location: str | None
    match_score: int
    reasoning: str | None
    url: str | None


class MissingSkillResponse(BaseModel):
    skill: str
    frequency: int
    priority: str


class EmergingTrendResponse(BaseModel):
    skill: str
    count: int
    description: str | None


class LearningRecommendationResponse(BaseModel):
    skill: str
    priority: int
    reason: str
    estimated_effort: str | None


class ReportDataResponse(BaseModel):
    top_matches: list[JobMatchSummaryResponse]
    missing_skills: list[MissingSkillResponse]
    emerging_trends: list[EmergingTrendResponse]
    learning_path: list[LearningRecommendationResponse]
    summary: str


class ReportResponse(BaseModel):
    id: int
    title: str
    format: str
    content: str
    report_data: ReportDataResponse | None = None
    created_at: datetime


class ReportListResponse(BaseModel):
    reports: list[ReportResponse]
    total: int


@router.post("/generate", response_model=ReportResponse)
async def generate_report_endpoint(
    body: ReportGenerateRequest,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Generate a new job search report."""
    candidate_repo = CandidateRepository(db)
    candidate = await candidate_repo.get_by_user_id(int(user_id))
    if not candidate:
        raise NotFoundException("No profile found. Upload a CV first.")

    match_repo = MatchRepository(db)
    matches = await match_repo.get_candidate_matches(candidate.id, limit=50)

    if not matches:
        raise BadRequestException(
            "No job matches found. Search for jobs and get recommendations first."
        )

    job_repo = JobRepository(db)
    job_matches = []
    for match in matches:
        job = await job_repo.get_by_id(match.job_id)
        if job:
            job_matches.append((match, job))

    if not job_matches:
        raise BadRequestException("No valid job matches found in database.")

    await store_candidate_embedding(db, candidate.id)

    report_data = await generate_report_data(candidate, job_matches)

    content = await format_report(
        report_data,
        candidate.name or "Candidate",
        output_format=body.format,
    )

    title = body.title or f"Job Search Report - {datetime.now().strftime('%Y-%m-%d')}"

    report_repo = ReportRepository(db)
    report = await report_repo.create(
        candidate_id=candidate.id,
        title=title,
        content=content,
        output_format=body.format,
    )

    return ReportResponse(
        id=report.id,
        title=report.title,
        format=report.format,
        content=report.content,
        report_data=ReportDataResponse(
            top_matches=[
                JobMatchSummaryResponse(**m.model_dump())
                for m in report_data.top_matches
            ],
            missing_skills=[
                MissingSkillResponse(**s.model_dump())
                for s in report_data.missing_skills
            ],
            emerging_trends=[
                EmergingTrendResponse(**t.model_dump())
                for t in report_data.emerging_trends
            ],
            learning_path=[
                LearningRecommendationResponse(**r.model_dump())
                for r in report_data.learning_path
            ],
            summary=report_data.summary,
        ),
        created_at=report.created_at,
    )


@router.get("", response_model=ReportListResponse)
async def list_reports(
    limit: int = 50,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """List all reports for the current user."""
    candidate_repo = CandidateRepository(db)
    candidate = await candidate_repo.get_by_user_id(int(user_id))
    if not candidate:
        raise NotFoundException("No profile found. Upload a CV first.")

    report_repo = ReportRepository(db)
    reports = await report_repo.get_candidate_reports(candidate.id, limit=limit)

    return ReportListResponse(
        reports=[
            ReportResponse(
                id=r.id,
                title=r.title,
                format=r.format,
                content=r.content,
                created_at=r.created_at,
            )
            for r in reports
        ],
        total=len(reports),
    )


@router.get("/{report_id}", response_model=ReportResponse)
async def get_report(
    report_id: int,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Get a specific report by ID."""
    candidate_repo = CandidateRepository(db)
    candidate = await candidate_repo.get_by_user_id(int(user_id))
    if not candidate:
        raise NotFoundException("No profile found. Upload a CV first.")

    report_repo = ReportRepository(db)
    report = await report_repo.get_by_id(report_id)
    if not report:
        raise NotFoundException(f"Report {report_id} not found.")

    if report.candidate_id != candidate.id:
        raise NotFoundException(f"Report {report_id} not found.")

    return ReportResponse(
        id=report.id,
        title=report.title,
        format=report.format,
        content=report.content,
        created_at=report.created_at,
    )
