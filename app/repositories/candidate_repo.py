from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.all import (
    Candidate,
    Certification,
    Education,
    Experience,
    Project,
    Skill,
)


class CandidateRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_by_user_id(self, user_id: int) -> Candidate | None:
        result = await self.session.execute(
            select(Candidate)
            .options(
                selectinload(Candidate.skills),
                selectinload(Candidate.experiences),
                selectinload(Candidate.projects),
                selectinload(Candidate.education),
                selectinload(Candidate.certifications),
            )
            .where(Candidate.user_id == user_id)
        )
        return result.scalar_one_or_none()

    async def get_by_id(self, candidate_id: int) -> Candidate | None:
        result = await self.session.execute(
            select(Candidate)
            .options(
                selectinload(Candidate.skills),
                selectinload(Candidate.experiences),
                selectinload(Candidate.projects),
                selectinload(Candidate.education),
                selectinload(Candidate.certifications),
            )
            .where(Candidate.id == candidate_id)
        )
        return result.scalar_one_or_none()

    async def create(self, user_id: int, **kwargs) -> Candidate:
        candidate = Candidate(user_id=user_id, **kwargs)
        self.session.add(candidate)
        await self.session.commit()
        await self.session.refresh(candidate)
        return candidate

    async def update(self, candidate: Candidate, **kwargs) -> Candidate:
        for key, value in kwargs.items():
            if hasattr(candidate, key) and value is not None:
                setattr(candidate, key, value)
        await self.session.commit()
        await self.session.refresh(candidate)
        return candidate

    async def add_skills(
        self, candidate_id: int, skill_names: list[str]
    ) -> list[Skill]:
        skills = []
        for name in skill_names:
            skill = Skill(candidate_id=candidate_id, skill_name=name)
            self.session.add(skill)
            skills.append(skill)
        await self.session.commit()
        for skill in skills:
            await self.session.refresh(skill)
        return skills

    async def replace_skills(
        self, candidate_id: int, skill_names: list[str]
    ) -> list[Skill]:
        existing = await self.session.execute(
            select(Skill).where(Skill.candidate_id == candidate_id)
        )
        for skill in existing.scalars().all():
            await self.session.delete(skill)
        await self.session.flush()
        return await self.add_skills(candidate_id, skill_names)

    async def add_experiences(
        self, candidate_id: int, items: list[dict]
    ) -> list[Experience]:
        experiences = []
        for item in items:
            exp = Experience(candidate_id=candidate_id, **item)
            self.session.add(exp)
            experiences.append(exp)
        await self.session.commit()
        for exp in experiences:
            await self.session.refresh(exp)
        return experiences

    async def add_projects(
        self, candidate_id: int, items: list[dict]
    ) -> list[Project]:
        projects = []
        for item in items:
            proj = Project(candidate_id=candidate_id, **item)
            self.session.add(proj)
            projects.append(proj)
        await self.session.commit()
        for proj in projects:
            await self.session.refresh(proj)
        return projects

    async def add_education(
        self, candidate_id: int, items: list[dict]
    ) -> list[Education]:
        education = []
        for item in items:
            edu = Education(candidate_id=candidate_id, **item)
            self.session.add(edu)
            education.append(edu)
        await self.session.commit()
        for edu in education:
            await self.session.refresh(edu)
        return education

    async def add_certifications(
        self, candidate_id: int, items: list[dict]
    ) -> list[Certification]:
        certs = []
        for item in items:
            cert = Certification(candidate_id=candidate_id, **item)
            self.session.add(cert)
            certs.append(cert)
        await self.session.commit()
        for cert in certs:
            await self.session.refresh(cert)
        return certs

    async def clear_submodels(self, candidate_id: int) -> None:
        for model in [Skill, Experience, Project, Education, Certification]:
            result = await self.session.execute(
                select(model).where(model.candidate_id == candidate_id)
            )
            for item in result.scalars().all():
                await self.session.delete(item)
        await self.session.flush()
