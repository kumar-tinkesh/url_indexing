"""Azure OpenAI provider (chat completions on a deployment)."""

from openai import AzureOpenAI, OpenAIError

from app.integrations.llm.base import LLMClient, LLMError, Message


class AzureOpenAIClient(LLMClient):
    name = "azure"

    def __init__(self, endpoint: str, api_key: str, api_version: str, deployment: str, timeout: int = 60):
        self.deployment = deployment
        self._client = AzureOpenAI(
            azure_endpoint=endpoint,
            api_key=api_key,
            api_version=api_version,
            timeout=timeout,
            max_retries=2,
        )

    def chat(
        self,
        messages: list[Message],
        *,
        temperature: float = 0.2,
        max_tokens: int = 1200,
        json_mode: bool = False,
    ) -> str:
        extra = {"response_format": {"type": "json_object"}} if json_mode else {}
        try:
            resp = self._client.chat.completions.create(
                model=self.deployment,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
                **extra,
            )
        except OpenAIError as e:
            raise LLMError(f"Azure OpenAI error: {type(e).__name__}: {str(e)[:200]}") from e
        if not resp.choices:
            raise LLMError("Azure OpenAI returned no choices")
        return resp.choices[0].message.content or ""
