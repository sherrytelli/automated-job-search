from typing import Any, TypedDict


class AgentState(TypedDict, total=False):
    """State that flows through the entire LangGraph workflow.

    Each node reads from and writes to this state dict.
    The db session is injected at runtime via node closures, not stored in state.
    """

    candidate_id: int

    # Populated by cv_analysis node
    candidate_profile: dict[str, Any]

    # Populated by job_search node
    jobs: list[dict[str, Any]]
    search_query: str

    # Populated by job_ranking node
    ranked_jobs: list[dict[str, Any]]

    # Populated by skill_gap node
    skill_gaps: list[dict[str, Any]]

    # Populated by report_generation node
    report: str
    report_data: dict[str, Any]

    # Workflow configuration (set at invocation)
    cv_text: str | None
    search_query_override: str | None
    search_location: str | None
    num_pages: int
    report_format: str

    # Error tracking
    error: str | None
