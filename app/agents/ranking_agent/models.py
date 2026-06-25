from pydantic import BaseModel, Field


class RankingScore(BaseModel):
    """Individual factor score for a job match."""

    skills_match: float = Field(description="Skills match score 0-100")
    experience_match: float = Field(description="Experience match score 0-100")
    project_relevance: float = Field(description="Project relevance score 0-100")
    location_preference: float = Field(
        description="Location preference score 0-100"
    )
    education_fit: float = Field(description="Education fit score 0-100")


class RankingResult(BaseModel):
    """Full ranking result for a single job."""

    job_id: int
    total_score: int = Field(description="Weighted total score 0-100")
    reasoning: str = Field(description="LLM reasoning for the score")
    scores: RankingScore


class BatchRankingResult(BaseModel):
    """Batch ranking results for multiple jobs."""

    rankings: list[RankingResult]
