from langchain_core.prompts import ChatPromptTemplate
from langchain_google_genai import ChatGoogleGenerativeAI

from app.agents.cv_agent.models import CVExtraction
from app.agents.cv_agent.prompts import CV_EXTRACTION_PROMPT
from app.core.config import settings


def get_llm() -> ChatGoogleGenerativeAI:
    return ChatGoogleGenerativeAI(
        model="gemini-3.1-flash-lite",
        google_api_key=settings.GOOGLE_API_KEY,
        temperature=0,
    )


async def parse_cv(cv_text: str) -> CVExtraction:
    llm = get_llm()
    prompt = ChatPromptTemplate.from_template(CV_EXTRACTION_PROMPT)
    chain = prompt | llm.with_structured_output(CVExtraction)
    result = await chain.ainvoke({"cv_text": cv_text})
    return result
