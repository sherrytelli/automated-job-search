import asyncio
import logging

from fastapi import APIRouter, Depends, UploadFile
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user_id, get_db
from app.core.exceptions import BadRequestException, NotFoundException
from app.core.task_store import TaskStatus, task_store
from app.db.session import async_session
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


class WorkflowTaskStartResponse(BaseModel):
    task_id: str
    message: str


class WorkflowTaskStatusResponse(BaseModel):
    task_id: str
    status: str
    result: WorkflowResponse | None
    error: str | None


async def _run_workflow_background(
    task_id: str,
    candidate_id: int,
    search_query: str | None,
    search_location: str | None,
    num_pages: int,
    report_format: str,
    cv_text: str | None = None,
) -> None:
    """Run the workflow in the background with its own DB session."""
    task_store.update_task(task_id, status=TaskStatus.RUNNING)
    try:
        async with async_session() as db:
            result = await run_workflow(
                db=db,
                candidate_id=candidate_id,
                cv_text=cv_text,
                search_query=search_query,
                search_location=search_location,
                num_pages=num_pages,
                report_format=report_format,
            )

            if result.get("error") and not result.get("report"):
                task_store.update_task(
                    task_id,
                    status=TaskStatus.FAILED,
                    error=result["error"],
                )
                return

            task_store.update_task(
                task_id,
                status=TaskStatus.COMPLETED,
                result={
                    "candidate_id": result.get("candidate_id", candidate_id),
                    "search_query": result.get("search_query"),
                    "jobs_found": len(result.get("jobs", [])),
                    "ranked_jobs_count": len(result.get("ranked_jobs", [])),
                    "skill_gaps_count": len(result.get("skill_gaps", [])),
                    "report": result.get("report", ""),
                    "report_data": result.get("report_data"),
                    "error": result.get("error"),
                },
            )
    except Exception as e:
        logger.exception("Background workflow failed for task %s", task_id)
        task_store.update_task(task_id, status=TaskStatus.FAILED, error=str(e))


@router.post("/run", response_model=WorkflowTaskStartResponse)
async def start_workflow(
    body: WorkflowRequest,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Start the full job discovery pipeline as a background task.

    Returns a task_id immediately. Poll GET /workflow/status/{task_id} for progress.
    """
    candidate_repo = CandidateRepository(db)
    candidate = await candidate_repo.get_by_user_id(int(user_id))
    if not candidate:
        raise NotFoundException("No profile found. Upload a CV first.")

    task_id = task_store.create_task()

    asyncio.create_task(
        _run_workflow_background(
            task_id=task_id,
            candidate_id=candidate.id,
            search_query=body.search_query,
            search_location=body.search_location,
            num_pages=body.num_pages,
            report_format=body.report_format,
        )
    )

    return WorkflowTaskStartResponse(
        task_id=task_id,
        message="Workflow started. Poll /workflow/status/{task_id} for progress.",
    )


@router.get("/status/{task_id}", response_model=WorkflowTaskStatusResponse)
async def get_workflow_status(
    task_id: str,
    user_id: str = Depends(get_current_user_id),
):
    """Get the status of a running or completed workflow task."""
    task = task_store.get_task(task_id)
    if not task:
        raise NotFoundException("Task not found")

    result = None
    if task.result:
        result = WorkflowResponse(**task.result)

    return WorkflowTaskStatusResponse(
        task_id=task.task_id,
        status=task.status.value,
        result=result,
        error=task.error,
    )


@router.post("/run-sync", response_model=WorkflowResponse)
async def run_full_workflow_sync(
    body: WorkflowRequest,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Execute the full job discovery pipeline synchronously.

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


@router.post("/run-with-cv", response_model=WorkflowTaskStartResponse)
async def run_workflow_with_cv(
    file: UploadFile,
    search_query: str | None = None,
    search_location: str | None = None,
    num_pages: int = 1,
    report_format: str = "markdown",
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Upload a CV and run the full pipeline in the background.

    Parses the CV, updates the profile, then runs search -> ranking -> gaps -> report.
    Returns a task_id immediately. Poll GET /workflow/status/{task_id} for progress.
    """
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise BadRequestException("Only PDF files are accepted")

    pdf_bytes = await file.read()
    cv_text = extract_text_from_bytes(pdf_bytes)

    if not cv_text.strip():
        raise BadRequestException("Could not extract text from PDF")

    candidate_repo = CandidateRepository(db)
    candidate = await candidate_repo.get_by_user_id(int(user_id))

    task_id = task_store.create_task()

    asyncio.create_task(
        _run_workflow_background(
            task_id=task_id,
            candidate_id=candidate.id if candidate else int(user_id),
            cv_text=cv_text,
            search_query=search_query,
            search_location=search_location,
            num_pages=num_pages,
            report_format=report_format,
        )
    )

    return WorkflowTaskStartResponse(
        task_id=task_id,
        message="Workflow started. Poll /workflow/status/{task_id} for progress.",
    )
