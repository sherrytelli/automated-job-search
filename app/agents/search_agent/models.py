from pydantic import BaseModel


class SearchQueryRequest(BaseModel):
    query: str
    location: str | None = None
    num_pages: int = 1
    date_posted: str = "all"


class JobResult(BaseModel):
    id: int
    external_id: str
    title: str
    company: str
    location: str | None
    salary_min: int | None
    salary_max: int | None
    description: str | None
    url: str | None
    source: str
    match_score: int | None = None


class JobSearchResponse(BaseModel):
    jobs: list[JobResult]
    total: int
    query_used: str
