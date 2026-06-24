from langchain_core.prompts import ChatPromptTemplate
from langchain_google_genai import ChatGoogleGenerativeAI

from app.agents.search_agent.prompts import SEARCH_QUERY_PROMPT
from app.core.config import settings


def get_llm() -> ChatGoogleGenerativeAI:
    return ChatGoogleGenerativeAI(
        model="gemini-2.5-flash",
        google_api_key=settings.GOOGLE_API_KEY,
        temperature=0,
    )


async def generate_search_query(
    skills: list[str],
    experience_titles: list[str],
    summary: str | None,
    location: str | None = None,
) -> str:
    """Use LLM to generate an optimal search query from the candidate profile."""
    llm = get_llm()
    prompt = ChatPromptTemplate.from_template(SEARCH_QUERY_PROMPT)
    chain = prompt | llm
    result = await chain.ainvoke(
        {
            "skills": ", ".join(skills) if skills else "N/A",
            "experience_titles": (
                ", ".join(experience_titles) if experience_titles else "N/A"
            ),
            "summary": summary or "N/A",
            "location": location or "Not specified",
        }
    )
    return result.content.strip()
