from pydantic import BaseModel, Field


class JobMatchSummary(BaseModel):
    """Summary of a matched job for the report."""

    job_id: int
    title: str
    company: str
    location: str | None
    match_score: int = Field(description="Match score 0-100")
    reasoning: str | None = None
    url: str | None = None


class MissingSkill(BaseModel):
    """A skill gap identified across multiple job matches."""

    skill: str
    frequency: int = Field(description="Number of jobs requiring this skill")
    priority: str = Field(description="high, medium, or low")


class EmergingTrend(BaseModel):
    """A skill trend observed across job matches."""

    skill: str
    count: int = Field(description="Number of jobs mentioning this skill")
    description: str | None = None


class LearningRecommendation(BaseModel):
    """A prioritized learning recommendation."""

    skill: str
    priority: int = Field(description="Priority rank (1 = highest)")
    reason: str
    estimated_effort: str | None = None


class ReportData(BaseModel):
    """Structured report data before formatting."""

    top_matches: list[JobMatchSummary] = Field(
        description="Top 10 job matches with scores"
    )
    missing_skills: list[MissingSkill] = Field(
        description="Aggregated missing skills across top jobs"
    )
    emerging_trends: list[EmergingTrend] = Field(
        description="Common skills in demand"
    )
    learning_path: list[LearningRecommendation] = Field(
        description="Prioritized learning recommendations"
    )
    summary: str = Field(description="Overall report summary")
