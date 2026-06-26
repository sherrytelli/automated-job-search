import json
import logging

from langchain_core.prompts import ChatPromptTemplate
from langchain_google_genai import ChatGoogleGenerativeAI
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.gap_agent.models import SkillGapAnalysis
from app.agents.gap_agent.prompts import SKILL_GAP_PROMPT
from app.agents.ranking_agent.agent import (
    _build_candidate_context,
    _build_job_context,
)
from app.core.config import settings
from app.core.llm_utils import extract_llm_text
from app.models.all import Candidate, Job

logger = logging.getLogger(__name__)


def get_llm() -> ChatGoogleGenerativeAI:
    return ChatGoogleGenerativeAI(
        model="gemini-3.1-flash-lite",
        google_api_key=settings.GOOGLE_API_KEY,
        temperature=0,
    )


async def analyze_skill_gap(
    candidate: Candidate,
    job: Job,
    match_score: int,
) -> SkillGapAnalysis:
    """Analyze skill gaps between a candidate and a specific job.

    Uses LLM to provide nuanced analysis including transferable skills
    and actionable learning recommendations.
    """
    candidate_ctx = _build_candidate_context(candidate)
    job_ctx = _build_job_context(job)

    llm = get_llm()
    prompt = ChatPromptTemplate.from_template(SKILL_GAP_PROMPT)
    chain = prompt | llm

    result = await chain.ainvoke(
        {
            "candidate_name": candidate_ctx.name or "Not specified",
            "candidate_skills": candidate_ctx.skills,
            "candidate_experience": candidate_ctx.experience,
            "candidate_projects": candidate_ctx.projects,
            "candidate_education": candidate_ctx.education,
            "job_title": job_ctx.title,
            "job_company": job_ctx.company,
            "job_description": job_ctx.description or "Not available",
            "match_score": match_score,
        }
    )

    raw = extract_llm_text(result.content)
    return _parse_gap_response(raw, match_score)


def _parse_gap_response(raw: str, fallback_score: int) -> SkillGapAnalysis:
    """Parse LLM response into SkillGapAnalysis."""
    import re

    cleaned = raw.strip()
    # Strip markdown code fences: ```json ... ``` or ``` ... ```
    match = re.search(r"```(?:json)?\s*\n?(.*?)\n?\s*```", cleaned, re.DOTALL)
    if match:
        cleaned = match.group(1).strip()

    # Remove control characters except newlines and tabs
    cleaned = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", cleaned)

    try:
        data = json.loads(cleaned)
        return SkillGapAnalysis(
            match_score=int(data.get("match_score", fallback_score)),
            strengths=data.get("strengths", []),
            missing_skills=data.get("missing_skills", []),
            recommendations=data.get("recommendations", []),
            transferable_skills=data.get("transferable_skills", []),
        )
    except (json.JSONDecodeError, KeyError, ValueError):
        logger.warning("Failed to parse LLM gap analysis response, using fallback")
        return SkillGapAnalysis(
            match_score=fallback_score,
            strengths=[],
            missing_skills=[],
            recommendations=["Unable to generate recommendations."],
            transferable_skills=[],
        )


async def analyze_job_gaps(
    db: AsyncSession,
    candidate: Candidate,
    job: Job,
    match_score: int,
) -> SkillGapAnalysis:
    """Analyze skill gaps for a specific job. Convenience wrapper."""
    return await analyze_skill_gap(candidate, job, match_score)
