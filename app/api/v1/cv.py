from fastapi import APIRouter, Depends, HTTPException, UploadFile, status
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.cv_agent.agent import parse_cv
from app.api.deps import get_current_user_id, get_db
from app.core.exceptions import BadRequestException, NotFoundException
from app.repositories.candidate_repo import CandidateRepository
from app.repositories.user_repo import UserRepository
from app.tools.pdf_parser import extract_text_from_bytes

router = APIRouter(prefix="/cv", tags=["cv"])


class CVUploadResponse(BaseModel):
    candidate_id: int
    name: str | None
    summary: str
    skills: list[str]
    experience_count: int
    projects_count: int
    education_count: int
    certifications_count: int


@router.post("/upload", response_model=CVUploadResponse)
async def upload_cv(
    file: UploadFile,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only PDF files are accepted",
        )

    pdf_bytes = await file.read()
    cv_text = extract_text_from_bytes(pdf_bytes)

    if not cv_text.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Could not extract text from PDF",
        )

    try:
        extraction = await parse_cv(cv_text)
    except Exception as e:
        raise BadRequestException(
            f"Failed to parse CV with AI model: {e}"
        ) from e

    user_repo = UserRepository(db)
    candidate_repo = CandidateRepository(db)

    user = await user_repo.get_by_id(int(user_id))
    if not user:
        raise NotFoundException("User not found")

    candidate = await candidate_repo.get_by_user_id(int(user_id))

    if candidate:
        await candidate_repo.clear_submodels(candidate.id)
        candidate = await candidate_repo.update(
            candidate,
            name=extraction.name or (user.email.split("@")[0] if user.email else None),
            email=user.email,
            summary=extraction.summary,
        )
    else:
        candidate = await candidate_repo.create(
            user_id=int(user_id),
            name=extraction.name or (user.email.split("@")[0] if user.email else None),
            email=user.email,
            summary=extraction.summary,
        )

    await candidate_repo.add_skills(candidate.id, extraction.skills)

    exp_items = [
        {
            "title": exp.title,
            "company": exp.company,
            "start_date": exp.start_date,
            "end_date": exp.end_date,
            "description": exp.description,
        }
        for exp in extraction.experience
    ]
    await candidate_repo.add_experiences(candidate.id, exp_items)

    proj_items = [
        {
            "name": proj.name,
            "description": proj.description,
            "technologies": proj.technologies,
        }
        for proj in extraction.projects
    ]
    await candidate_repo.add_projects(candidate.id, proj_items)

    edu_items = [
        {
            "institution": edu.institution,
            "degree": edu.degree,
            "field": edu.field,
            "start_date": edu.start_date,
            "end_date": edu.end_date,
        }
        for edu in extraction.education
    ]
    await candidate_repo.add_education(candidate.id, edu_items)

    cert_items = [
        {
            "name": cert.name,
            "issuer": cert.issuer,
            "date": cert.date,
        }
        for cert in extraction.certifications
    ]
    await candidate_repo.add_certifications(candidate.id, cert_items)

    candidate = await candidate_repo.get_by_id(candidate.id)

    return CVUploadResponse(
        candidate_id=candidate.id,
        name=candidate.name,
        summary=candidate.summary or "",
        skills=[s.skill_name for s in candidate.skills],
        experience_count=len(candidate.experiences),
        projects_count=len(candidate.projects),
        education_count=len(candidate.education),
        certifications_count=len(candidate.certifications),
    )
