import json
import logging
import re
from collections import Counter

from langchain_core.prompts import ChatPromptTemplate
from langchain_google_genai import ChatGoogleGenerativeAI

from app.agents.ranking_agent.agent import _build_candidate_context
from app.agents.report_agent.models import (
    EmergingTrend,
    JobMatchSummary,
    LearningRecommendation,
    MissingSkill,
    ReportData,
)
from app.agents.report_agent.prompts import REPORT_GENERATION_PROMPT
from app.core.config import settings
from app.core.llm_utils import extract_llm_text
from app.models.all import Candidate, Job, JobMatch

logger = logging.getLogger(__name__)


def get_llm() -> ChatGoogleGenerativeAI:
    return ChatGoogleGenerativeAI(
        model="gemini-3.1-flash-lite",
        google_api_key=settings.GOOGLE_API_KEY,
        temperature=0,
    )


def _prepare_job_matches_text(
    job_matches: list[tuple[JobMatch, Job]],
) -> str:
    """Format job matches for the prompt."""
    lines = []
    for match, job in job_matches:
        lines.append(
            f"- Job ID: {match.job_id}, Title: {job.title}, "
            f"Company: {job.company}, Score: {match.score}/100, "
            f"Reasoning: {match.reasoning or 'N/A'}"
        )
    return "\n".join(lines) if lines else "No job matches found."


def _prepare_missing_skills_text(job_matches: list[tuple[JobMatch, Job]]) -> str:
    """Extract and format missing skills from job match reasoning."""
    skills = []
    for match, _ in job_matches:
        if match.reasoning:
            skills.append(match.reasoning)
    return "\n".join(skills) if skills else "No skill data available."


def _aggregate_missing_skills(
    job_matches: list[tuple[JobMatch, Job]],
) -> list[MissingSkill]:
    """Aggregate missing skills from job match reasoning using keyword extraction."""
    skill_counter: Counter[str] = Counter()

    common_skills = [
        "python",
        "javascript",
        "typescript",
        "java",
        "go",
        "rust",
        "c++",
        "react",
        "vue",
        "angular",
        "node.js",
        "fastapi",
        "django",
        "flask",
        "postgresql",
        "mysql",
        "mongodb",
        "redis",
        "elasticsearch",
        "docker",
        "kubernetes",
        "aws",
        "azure",
        "gcp",
        "terraform",
        "machine learning",
        "deep learning",
        "nlp",
        "computer vision",
        "git",
        "ci/cd",
        "agile",
        "scrum",
        "sql",
        "rest api",
        "graphql",
        "microservices",
        "communication",
        "leadership",
        "teamwork",
    ]

    for _match, job in job_matches:
        if job.description:
            desc_lower = job.description.lower()
            for skill in common_skills:
                if skill in desc_lower:
                    skill_counter[skill] += 1

    missing = []
    for skill, count in skill_counter.most_common(10):
        priority = "high" if count >= 3 else "medium" if count >= 2 else "low"
        missing.append(MissingSkill(skill=skill, frequency=count, priority=priority))

    return missing


def _extract_emerging_trends(
    job_matches: list[tuple[JobMatch, Job]],
) -> list[EmergingTrend]:
    """Extract emerging trends from job descriptions."""
    skill_counter: Counter[str] = Counter()

    trending_skills = [
        "ai",
        "artificial intelligence",
        "machine learning",
        "llm",
        "langchain",
        "langgraph",
        "rag",
        "vector database",
        "kubernetes",
        "docker",
        "cloud",
        "serverless",
        "typescript",
        "react",
        "next.js",
        "tailwind",
        "graphql",
        "rest api",
        "microservices",
        "devops",
        "ci/cd",
        "infrastructure as code",
    ]

    for _, job in job_matches:
        if job.description:
            desc_lower = job.description.lower()
            for skill in trending_skills:
                if skill in desc_lower:
                    skill_counter[skill] += 1

    trends = []
    for skill, count in skill_counter.most_common(8):
        if count >= 2:
            trends.append(
                EmergingTrend(
                    skill=skill,
                    count=count,
                    description=f"Mentioned in {count} job listings",
                )
            )

    return trends


def _generate_learning_path(
    missing_skills: list[MissingSkill],
) -> list[LearningRecommendation]:
    """Generate prioritized learning recommendations from missing skills."""
    recommendations = []

    skill_resources = {
        "python": ("1-2 weeks", "Foundation for most tech roles"),
        "javascript": ("2-3 weeks", "Essential for web development"),
        "typescript": ("1-2 weeks", "Adds type safety to JavaScript"),
        "react": ("2-4 weeks", "Most popular frontend framework"),
        "docker": ("1-2 weeks", "Essential for modern deployment"),
        "kubernetes": ("2-4 weeks", "Container orchestration standard"),
        "aws": ("2-4 weeks", "Leading cloud platform"),
        "machine learning": ("1-3 months", "High-demand specialization"),
        "langchain": ("1-2 weeks", "Framework for LLM applications"),
        "postgresql": ("1 week", "Most popular relational database"),
        "graphql": ("1-2 weeks", "Modern API paradigm"),
        "git": ("3-5 days", "Version control essential"),
        "ci/cd": ("1 week", "Automation for deployment"),
        "fastapi": ("1 week", "Modern Python web framework"),
        "sql": ("1-2 weeks", "Essential for data work"),
        "rest api": ("1 week", "Standard API design"),
        "microservices": ("2-3 weeks", "Architecture pattern"),
        "nlp": ("2-4 weeks", "AI specialization"),
        "deep learning": ("1-3 months", "Advanced AI skill"),
        "communication": ("Ongoing", "Soft skill for career growth"),
    }

    for i, skill in enumerate(missing_skills[:8]):
        effort, reason = skill_resources.get(
            skill.skill, ("1-2 weeks", f"Required by {skill.frequency} jobs")
        )
        recommendations.append(
            LearningRecommendation(
                skill=skill.skill,
                priority=i + 1,
                reason=reason,
                estimated_effort=effort,
            )
        )

    return recommendations


async def generate_report_data(
    candidate: Candidate,
    job_matches: list[tuple[JobMatch, Job]],
) -> ReportData:
    """Generate structured report data using LLM and heuristics."""

    if not job_matches:
        return ReportData(
            top_matches=[],
            missing_skills=[],
            emerging_trends=[],
            learning_path=[],
            summary="No job matches found. Please search for jobs first.",
        )

    candidate_ctx = _build_candidate_context(candidate)
    job_matches_text = _prepare_job_matches_text(job_matches)
    missing_skills_text = _prepare_missing_skills_text(job_matches)

    llm = get_llm()
    prompt = ChatPromptTemplate.from_template(REPORT_GENERATION_PROMPT)
    chain = prompt | llm

    result = await chain.ainvoke(
        {
            "candidate_name": candidate_ctx.name or "Not specified",
            "candidate_summary": candidate_ctx.summary or "Not specified",
            "candidate_skills": candidate_ctx.skills,
            "candidate_experience": candidate_ctx.experience,
            "candidate_projects": candidate_ctx.projects,
            "candidate_education": candidate_ctx.education,
            "job_matches": job_matches_text,
            "missing_skills": missing_skills_text,
        }
    )

    raw = extract_llm_text(result.content)
    report_data = _parse_report_response(raw, job_matches)

    # Enrich with heuristic data if LLM data is sparse
    if not report_data.missing_skills:
        report_data.missing_skills = _aggregate_missing_skills(job_matches)
    if not report_data.emerging_trends:
        report_data.emerging_trends = _extract_emerging_trends(job_matches)
    if not report_data.learning_path:
        report_data.learning_path = _generate_learning_path(report_data.missing_skills)

    return report_data


def _parse_report_response(
    raw: str, job_matches: list[tuple[JobMatch, Job]]
) -> ReportData:
    """Parse LLM response into ReportData."""
    cleaned = raw.strip()
    match = re.search(r"```(?:json)?\s*\n?(.*?)\n?\s*```", cleaned, re.DOTALL)
    if match:
        cleaned = match.group(1).strip()

    cleaned = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", cleaned)

    try:
        data = json.loads(cleaned)
        return ReportData(
            top_matches=[JobMatchSummary(**m) for m in data.get("top_matches", [])],
            missing_skills=[MissingSkill(**s) for s in data.get("missing_skills", [])],
            emerging_trends=[
                EmergingTrend(**t) for t in data.get("emerging_trends", [])
            ],
            learning_path=[
                LearningRecommendation(**r) for r in data.get("learning_path", [])
            ],
            summary=data.get("summary", "Report generated successfully."),
        )
    except (json.JSONDecodeError, KeyError, ValueError):
        logger.warning("Failed to parse LLM report response, using heuristic fallback")
        top_matches = [
            JobMatchSummary(
                job_id=match.job_id,
                title=job.title,
                company=job.company,
                location=job.location,
                match_score=match.score,
                reasoning=match.reasoning,
            )
            for match, job in job_matches[:10]
        ]
        missing = _aggregate_missing_skills(job_matches)
        return ReportData(
            top_matches=top_matches,
            missing_skills=missing,
            emerging_trends=_extract_emerging_trends(job_matches),
            learning_path=_generate_learning_path(missing),
            summary=f"Found {len(job_matches)} job matches. "
            f"Top skills to develop: {', '.join(s.skill for s in missing[:3])}.",
        )


def format_report_markdown(report_data: ReportData, candidate_name: str) -> str:
    """Format report data as Markdown."""
    lines = [
        f"# Job Search Report for {candidate_name}",
        "",
        "## Executive Summary",
        "",
        report_data.summary,
        "",
        "## Top Job Matches",
        "",
    ]

    for i, match in enumerate(report_data.top_matches, 1):
        lines.extend(
            [
                f"### {i}. {match.title} at {match.company}",
                f"- **Match Score**: {match.match_score}/100",
                f"- **Location**: {match.location or 'Not specified'}",
                f"- **Reasoning**: {match.reasoning or 'N/A'}",
                f"- **Apply**: [Link]({match.url})" if match.url else "",
                "",
            ]
        )

    lines.extend(["## Missing Skills", ""])
    for skill in report_data.missing_skills:
        priority_emoji = {"high": "🔴", "medium": "🟡", "low": "🟢"}.get(
            skill.priority, ""
        )
        lines.append(
            f"- {priority_emoji} **{skill.skill}** "
            f"(required by {skill.frequency} jobs, priority: {skill.priority})"
        )

    lines.extend(["", "## Emerging Trends", ""])
    for trend in report_data.emerging_trends:
        lines.append(f"- **{trend.skill}**: {trend.description}")

    lines.extend(["", "## Recommended Learning Path", ""])
    for rec in report_data.learning_path:
        lines.extend(
            [
                f"### {rec.priority}. {rec.skill}",
                f"- **Reason**: {rec.reason}",
                f"- **Estimated Effort**: {rec.estimated_effort or 'TBD'}",
                "",
            ]
        )

    return "\n".join(lines)


def format_report_html(report_data: ReportData, candidate_name: str) -> str:
    """Format report data as HTML."""
    html_parts = [
        "<!DOCTYPE html>",
        "<html><head><title>Job Search Report</title>",
        "<style>",
        "body{font-family:sans-serif;max-width:800px;margin:0 auto;padding:20px;}",
        "h1{color:#333;}",
        "h2{color:#555;border-bottom:1px solid #eee;padding-bottom:5px;}",
        ".score{font-weight:bold;color:#2e7d32;}",
        ".high{color:#d32f2f;}",
        ".medium{color:#f57c00;}",
        ".low{color:#388e3c;}",
        "</style>",
        "</head><body>",
        f"<h1>Job Search Report for {candidate_name}</h1>",
        "<h2>Executive Summary</h2>",
        f"<p>{report_data.summary}</p>",
        "<h2>Top Job Matches</h2>",
    ]

    for i, match in enumerate(report_data.top_matches, 1):
        html_parts.extend(
            [
                f"<h3>{i}. {match.title} at {match.company}</h3>",
                f"<p><span class='score'>Score: {match.match_score}/100</span></p>",
                f"<p>Location: {match.location or 'Not specified'}</p>",
                f"<p>{match.reasoning or ''}</p>",
            ]
        )
        if match.url:
            html_parts.append(f"<p><a href='{match.url}'>Apply</a></p>")

    html_parts.extend(["<h2>Missing Skills</h2>", "<ul>"])
    for skill in report_data.missing_skills:
        html_parts.append(
            f"<li class='{skill.priority}'>"
            f"<strong>{skill.skill}</strong> "
            f"(required by {skill.frequency} jobs, priority: {skill.priority})"
            f"</li>"
        )
    html_parts.append("</ul>")

    html_parts.extend(["<h2>Emerging Trends</h2>", "<ul>"])
    for trend in report_data.emerging_trends:
        html_parts.append(
            f"<li><strong>{trend.skill}</strong>: {trend.description}</li>"
        )
    html_parts.append("</ul>")

    html_parts.extend(["<h2>Recommended Learning Path</h2>"])
    for rec in report_data.learning_path:
        effort = rec.estimated_effort or "TBD"
        html_parts.extend(
            [
                f"<h3>{rec.priority}. {rec.skill}</h3>",
                f"<p><strong>Reason:</strong> {rec.reason}</p>",
                f"<p><strong>Estimated Effort:</strong> {effort}</p>",
            ]
        )

    html_parts.extend(["</body></html>"])
    return "\n".join(html_parts)


async def format_report(
    report_data: ReportData,
    candidate_name: str,
    output_format: str = "markdown",
) -> str:
    """Format report data into the requested output format."""
    if output_format == "html":
        return format_report_html(report_data, candidate_name)
    elif output_format == "json":
        return report_data.model_dump_json(indent=2)
    else:
        return format_report_markdown(report_data, candidate_name)
