from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user_id, get_db
from app.core.exceptions import NotFoundException
from app.repositories.candidate_repo import CandidateRepository

router = APIRouter(prefix="/profile", tags=["profile"])


class ProfileResponse(BaseModel):
    candidate_id: int
    name: str | None
    email: str | None
    summary: str | None
    skills: list[str]
    experience: list[dict]
    projects: list[dict]
    education: list[dict]
    certifications: list[dict]


class UpdateProfileRequest(BaseModel):
    name: str | None = None
    summary: str | None = None


class SkillListRequest(BaseModel):
    skills: list[str]


class SkillResponse(BaseModel):
    id: int
    skill_name: str


@router.get("", response_model=ProfileResponse)
async def get_profile(
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    repo = CandidateRepository(db)
    candidate = await repo.get_by_user_id(int(user_id))
    if not candidate:
        raise NotFoundException("No profile found. Upload a CV first.")

    return ProfileResponse(
        candidate_id=candidate.id,
        name=candidate.name,
        email=candidate.email,
        summary=candidate.summary,
        skills=[s.skill_name for s in candidate.skills],
        experience=[
            {
                "id": e.id,
                "title": e.title,
                "company": e.company,
                "start_date": e.start_date,
                "end_date": e.end_date,
                "description": e.description,
            }
            for e in candidate.experiences
        ],
        projects=[
            {
                "id": p.id,
                "name": p.name,
                "description": p.description,
                "technologies": p.technologies,
            }
            for p in candidate.projects
        ],
        education=[
            {
                "id": e.id,
                "institution": e.institution,
                "degree": e.degree,
                "field": e.field,
                "start_date": e.start_date,
                "end_date": e.end_date,
            }
            for e in candidate.education
        ],
        certifications=[
            {
                "id": c.id,
                "name": c.name,
                "issuer": c.issuer,
                "date": c.date,
            }
            for c in candidate.certifications
        ],
    )


@router.put("", response_model=ProfileResponse)
async def update_profile(
    body: UpdateProfileRequest,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    repo = CandidateRepository(db)
    candidate = await repo.get_by_user_id(int(user_id))
    if not candidate:
        raise NotFoundException("No profile found. Upload a CV first.")

    update_data = body.model_dump(exclude_unset=True)
    if update_data:
        candidate = await repo.update(candidate, **update_data)

    candidate = await repo.get_by_id(candidate.id)

    return ProfileResponse(
        candidate_id=candidate.id,
        name=candidate.name,
        email=candidate.email,
        summary=candidate.summary,
        skills=[s.skill_name for s in candidate.skills],
        experience=[
            {
                "id": e.id,
                "title": e.title,
                "company": e.company,
                "start_date": e.start_date,
                "end_date": e.end_date,
                "description": e.description,
            }
            for e in candidate.experiences
        ],
        projects=[
            {
                "id": p.id,
                "name": p.name,
                "description": p.description,
                "technologies": p.technologies,
            }
            for p in candidate.projects
        ],
        education=[
            {
                "id": e.id,
                "institution": e.institution,
                "degree": e.degree,
                "field": e.field,
                "start_date": e.start_date,
                "end_date": e.end_date,
            }
            for e in candidate.education
        ],
        certifications=[
            {
                "id": c.id,
                "name": c.name,
                "issuer": c.issuer,
                "date": c.date,
            }
            for c in candidate.certifications
        ],
    )


@router.get("/skills", response_model=list[str])
async def get_skills(
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    repo = CandidateRepository(db)
    candidate = await repo.get_by_user_id(int(user_id))
    if not candidate:
        raise NotFoundException("No profile found. Upload a CV first.")
    return [s.skill_name for s in candidate.skills]


@router.post("/skills", response_model=list[SkillResponse])
async def add_skills(
    body: SkillListRequest,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    repo = CandidateRepository(db)
    candidate = await repo.get_by_user_id(int(user_id))
    if not candidate:
        raise NotFoundException("No profile found. Upload a CV first.")

    existing_skills = {s.skill_name for s in candidate.skills}
    new_skills = [s for s in body.skills if s not in existing_skills]

    if new_skills:
        await repo.add_skills(candidate.id, new_skills)

    candidate = await repo.get_by_id(candidate.id)
    return [SkillResponse(id=s.id, skill_name=s.skill_name) for s in candidate.skills]


@router.put("/skills", response_model=list[SkillResponse])
async def replace_skills(
    body: SkillListRequest,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    repo = CandidateRepository(db)
    candidate = await repo.get_by_user_id(int(user_id))
    if not candidate:
        raise NotFoundException("No profile found. Upload a CV first.")

    await repo.replace_skills(candidate.id, body.skills)
    candidate = await repo.get_by_id(candidate.id)
    return [SkillResponse(id=s.id, skill_name=s.skill_name) for s in candidate.skills]
