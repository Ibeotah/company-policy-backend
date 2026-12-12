# It sends the question and the policy sections to Ollama at /api/chat.
# format: json asks Ollama to reply in JSON. temperature: 0 makes the answer the same each time.
# If Ollama is off, or the model name is wrong, the terminal shows the real reason. The app then returns HTTP 500.



"""Sends the question and policy sections to the local Ollama model."""
import logging

import httpx

from app.errors import ProviderError
from app.llm_client import parse_model_answer
from app.prompts import SYSTEM_PROMPT, build_user_prompt

logger = logging.getLogger(__name__)


class OllamaClient:
    def __init__(self, base_url: str, model: str, timeout_seconds: float) -> None:
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.timeout_seconds = timeout_seconds

    def generate_answer(self, question, chunks, repair_notes):
        payload = {
            "model": self.model,
            "stream": False,
            "format": "json",
            "options": {"temperature": 0},
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": build_user_prompt(question, chunks, repair_notes)},
            ],
        }
        try:
            response = httpx.post(
                f"{self.base_url}/api/chat",
                json=payload,
                timeout=self.timeout_seconds,
            )
            response.raise_for_status()
            raw = response.json()["message"]["content"]
        except httpx.HTTPStatusError as error:
            logger.error("Ollama returned HTTP %s: %s", error.response.status_code, error.response.text)
            raise ProviderError() from error
        except httpx.HTTPError as error:
            logger.error("Could not reach Ollama at %s: %s", self.base_url, error)
            raise ProviderError() from error
        except (KeyError, ValueError) as error:
            logger.error("Unexpected reply from Ollama: %s", error)
            raise ProviderError() from error

        return parse_model_answer(raw)