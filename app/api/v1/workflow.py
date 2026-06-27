import logging

from fastapi import APIRouter, Depends, UploadFile
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user_id, get_db
from app.core.exceptions import BadRequestException, NotFoundException
from app.graph.workflow import run_workflow
from app.repositories.candidate_repo import CandidateRepository
from app.tools.pdf_parser import extract_text_from_bytes

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/workflow", tags=["workflow"])


class WorkflowRequest(BaseModel):
    search_query: str | None = None
    search_location: str | None = None
    num_pages: int = 1
    report_format: str = "markdown"


class WorkflowResponse(BaseModel):
    candidate_id: int
    search_query: str | None
    jobs_found: int
    ranked_jobs_count: int
    skill_gaps_count: int
    report: str
    report_data: dict | None
    error: str | None


@router.post("/run", response_model=WorkflowResponse)
async def run_full_workflow(
    body: WorkflowRequest,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Execute the full job discovery pipeline.

    Runs all agents in sequence: CV Analysis -> Memory Update -> Job Search
    -> Job Ranking -> Skill Gap Analysis -> Report Generation.
    """
    candidate_repo = CandidateRepository(db)
    candidate = await candidate_repo.get_by_user_id(int(user_id))
    if not candidate:
        raise NotFoundException("No profile found. Upload a CV first.")

    result = await run_workflow(
        db=db,
        candidate_id=candidate.id,
        search_query=body.search_query,
        search_location=body.search_location,
        num_pages=body.num_pages,
        report_format=body.report_format,
    )

    if result.get("error") and not result.get("report"):
        raise BadRequestException(result["error"])

    return WorkflowResponse(
        candidate_id=result.get("candidate_id", candidate.id),
        search_query=result.get("search_query"),
        jobs_found=len(result.get("jobs", [])),
        ranked_jobs_count=len(result.get("ranked_jobs", [])),
        skill_gaps_count=len(result.get("skill_gaps", [])),
        report=result.get("report", ""),
        report_data=result.get("report_data"),
        error=result.get("error"),
    )


@router.post("/run-with-cv", response_model=WorkflowResponse)
async def run_workflow_with_cv(
    file: UploadFile,
    search_query: str | None = None,
    search_location: str | None = None,
    num_pages: int = 1,
    report_format: str = "markdown",
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Upload a CV and run the full pipeline in one step.

    Parses the CV, updates the profile, then runs search -> ranking -> gaps -> report.
    """
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise BadRequestException("Only PDF files are accepted")

    pdf_bytes = await file.read()
    cv_text = extract_text_from_bytes(pdf_bytes)

    if not cv_text.strip():
        raise BadRequestException("Could not extract text from PDF")

    candidate_repo = CandidateRepository(db)
    candidate = await candidate_repo.get_by_user_id(int(user_id))

    result = await run_workflow(
        db=db,
        candidate_id=candidate.id if candidate else int(user_id),
        cv_text=cv_text,
        search_query=search_query,
        search_location=search_location,
        num_pages=num_pages,
        report_format=report_format,
    )

    if result.get("error") and not result.get("report"):
        raise BadRequestException(result["error"])

    return WorkflowResponse(
        candidate_id=result.get(
            "candidate_id", candidate.id if candidate else int(user_id)
        ),
        search_query=result.get("search_query"),
        jobs_found=len(result.get("jobs", [])),
        ranked_jobs_count=len(result.get("ranked_jobs", [])),
        skill_gaps_count=len(result.get("skill_gaps", [])),
        report=result.get("report", ""),
        report_data=result.get("report_data"),
        error=result.get("error"),
    )
