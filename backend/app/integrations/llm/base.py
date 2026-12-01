"""Provider-neutral LLM interface. Any module can use it:

    from app.integrations.llm import get_llm, LLMError

    llm = get_llm()                      # None if no provider is configured
    text = llm.chat([{"role": "user", "content": "Hi"}])
    data = llm.json(system="Return JSON ...", user="...")   # parsed dict

To add a provider: subclass LLMClient (implement `chat`), register it in registry.py.
"""

import json
from abc import ABC, abstractmethod


class LLMError(Exception):
    """Any provider failure (network, auth, quota, bad output)."""


Message = dict[str, str]  # {"role": "system" | "user" | "assistant", "content": "..."}


class LLMClient(ABC):
    name: str

    @abstractmethod
    def chat(
        self,
        messages: list[Message],
        *,
        temperature: float = 0.2,
        max_tokens: int = 1200,
        json_mode: bool = False,
    ) -> str:
        """Return the assistant's reply text. Raise LLMError on failure."""

    def json(self, system: str, user: str, *, temperature: float = 0.2, max_tokens: int = 1500) -> dict:
        """Ask for a JSON object and parse it. The system prompt must describe the shape."""
        text = self.chat(
            [{"role": "system", "content": system}, {"role": "user", "content": user}],
            temperature=temperature,
            max_tokens=max_tokens,
            json_mode=True,
        )
        try:
            data = json.loads(text)
        except ValueError as e:
            raise LLMError(f"Model did not return valid JSON: {text[:200]!r}") from e
        if not isinstance(data, dict):
            raise LLMError("Model returned JSON that is not an object")
        return data
