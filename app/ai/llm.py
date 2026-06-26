from langchain_openai import ChatOpenAI
from app.core.config import settings


def get_llm() -> ChatOpenAI:
    """
    Initialize and return the OpenAI LLM client via LangChain.
    Uses configurations (API key and model) defined in app settings.
    """
    return ChatOpenAI(
        openai_api_key=settings.OPENAI_API_KEY,
        model=settings.OPENAI_MODEL,
        temperature=0.0  # Greedy/deterministic settings for extraction/categorization
    )
