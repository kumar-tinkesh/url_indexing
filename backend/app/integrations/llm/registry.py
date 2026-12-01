from functools import lru_cache

from app.core.config import settings
from app.integrations.llm.base import LLMClient


@lru_cache
def get_llm() -> LLMClient | None:
    """The configured LLM client, or None if AI features are not set up."""
    provider = settings.LLM_PROVIDER.strip().lower()
    if provider == "azure":
        if not (settings.AZURE_OPENAI_API_KEY and settings.AZURE_OPENAI_ENDPOINT and settings.AZURE_OPENAI_DEPLOYMENT):
            return None
        from app.integrations.llm.azure_openai import AzureOpenAIClient

        return AzureOpenAIClient(
            endpoint=settings.AZURE_OPENAI_ENDPOINT,
            api_key=settings.AZURE_OPENAI_API_KEY,
            api_version=settings.AZURE_OPENAI_API_VERSION,
            deployment=settings.AZURE_OPENAI_DEPLOYMENT,
            timeout=settings.LLM_TIMEOUT_SECONDS,
        )
    if provider in ("", "none"):
        return None
    raise ValueError(f"Unknown LLM_PROVIDER: {settings.LLM_PROVIDER}")
