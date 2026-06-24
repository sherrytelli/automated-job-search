from langchain_google_genai import GoogleGenerativeAIEmbeddings

from app.core.config import settings

EMBEDDING_MODEL = "models/gemini-embedding-2"
EMBEDDING_DIMENSIONS = 3072

_embeddings_instance: GoogleGenerativeAIEmbeddings | None = None


def get_embeddings_model() -> GoogleGenerativeAIEmbeddings:
    global _embeddings_instance
    if _embeddings_instance is None:
        _embeddings_instance = GoogleGenerativeAIEmbeddings(
            model=EMBEDDING_MODEL,
            google_api_key=settings.GOOGLE_API_KEY,
        )
    return _embeddings_instance


async def embed_text(text: str) -> list[float]:
    """Generate an embedding for a single text string."""
    model = get_embeddings_model()
    embedding = await model.aembed_query(text)
    return embedding


async def embed_texts(texts: list[str]) -> list[list[float]]:
    """Generate embeddings for multiple text strings."""
    if not texts:
        return []
    model = get_embeddings_model()
    embeddings = await model.aembed_documents(texts)
    return embeddings


def build_candidate_embedding_text(
    summary: str | None,
    skills: list[str],
    experience_titles: list[str],
    project_techs: list[str],
) -> str:
    """Build a text representation of a candidate for embedding."""
    parts = []
    if summary:
        parts.append(f"Summary: {summary}")
    if skills:
        parts.append(f"Skills: {', '.join(skills)}")
    if experience_titles:
        parts.append(f"Experience: {', '.join(experience_titles)}")
    if project_techs:
        parts.append(f"Technologies: {', '.join(project_techs)}")
    return " | ".join(parts) if parts else ""


def build_job_embedding_text(
    title: str,
    company: str,
    description: str | None,
    location: str | None,
) -> str:
    """Build a text representation of a job for embedding."""
    parts = [f"Title: {title}", f"Company: {company}"]
    if location:
        parts.append(f"Location: {location}")
    if description:
        truncated = description[:2000]
        parts.append(f"Description: {truncated}")
    return " | ".join(parts)
