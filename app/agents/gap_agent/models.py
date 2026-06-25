from pydantic import BaseModel, Field


class SkillGapAnalysis(BaseModel):
    """Detailed skill gap analysis for a specific job match."""

    match_score: int = Field(description="Overall match score 0-100")
    strengths: list[str] = Field(
        description="Candidate's strengths relevant to this role"
    )
    missing_skills: list[str] = Field(
        description="Skills required by the job that the candidate lacks"
    )
    recommendations: list[str] = Field(
        description="Actionable learning recommendations to close skill gaps"
    )
    transferable_skills: list[str] = Field(
        default_factory=list,
        description="Skills the candidate has that transfer to this role",
    )
