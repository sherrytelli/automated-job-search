from pydantic import BaseModel


class ExperienceItem(BaseModel):
    title: str
    company: str
    start_date: str
    end_date: str
    description: str


class ProjectItem(BaseModel):
    name: str
    description: str
    technologies: str


class EducationItem(BaseModel):
    institution: str
    degree: str
    field: str
    start_date: str
    end_date: str


class CertificationItem(BaseModel):
    name: str
    issuer: str
    date: str


class CVExtraction(BaseModel):
    name: str
    skills: list[str]
    experience: list[ExperienceItem]
    projects: list[ProjectItem]
    education: list[EducationItem]
    certifications: list[CertificationItem]
    summary: str
