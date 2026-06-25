from __future__ import annotations

import json
import os
import time
from datetime import datetime
from pathlib import Path
from typing import TypeVar

from openai import OpenAI
from pydantic import BaseModel, ValidationError

T = TypeVar("T", bound=BaseModel)


class LLMClient:
    def __init__(self, api_key: str | None = None, model: str = "qwen/qwen-2.5-72b-instruct") -> None:
        self.api_key = api_key or os.getenv("OPENROUTER_API_KEY")
        if not self.api_key:
            raise ValueError("OpenRouter API key required. Set OPENROUTER_API_KEY or pass --api-key.")
        self.model = model
        self._client = OpenAI(base_url="https://openrouter.ai/api/v1", api_key=self.api_key)

    def generate_structured(
        self,
        system_prompt: str,
        user_prompt: str,
        response_model: type[T],
        temperature: float = 0.7,
        max_tokens: int = 4000,
        max_retries: int = 3,
    ) -> T:
        last_error: Exception | None = None
        last_response: str | None = None

        for attempt in range(1, max_retries + 1):
            current_max_tokens = max_tokens * attempt
            try:
                resp = self._client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                    temperature=temperature,
                    max_tokens=current_max_tokens,
                    response_format={"type": "json_object"},
                )
                raw = resp.choices[0].message.content or ""
                last_response = raw
                raw = raw.strip()
                if raw.startswith("```"):
                    lines = raw.split("\n")
                    raw = "\n".join(lines[1:-1]) if len(lines) > 2 else raw
                return response_model.model_validate_json(raw)
            except (ValidationError, ValueError) as e:
                last_error = e
                self._save_failed(system_prompt, user_prompt, last_response, str(e), attempt, response_model.__name__)
                if attempt < max_retries:
                    time.sleep(1)

        raise ValueError(f"LLM validation failed after {max_retries} attempts. Last error: {last_error}")

    def _save_failed(
        self,
        system_prompt: str,
        user_prompt: str,
        response: str | None,
        error: str,
        attempt: int,
        model_name: str,
    ) -> None:
        try:
            debug_dir = Path("debug_llm_failures")
            debug_dir.mkdir(exist_ok=True)
            ts = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
            path = debug_dir / f"failed_{model_name}_{ts}_attempt{attempt}.json"
            with open(path, "w", encoding="utf-8") as f:
                json.dump({
                    "timestamp": datetime.now().isoformat(),
                    "model": self.model,
                    "attempt": attempt,
                    "error": error,
                    "system_prompt": system_prompt,
                    "user_prompt": user_prompt,
                    "response": response,
                }, f, ensure_ascii=False, indent=2)
        except Exception:
            pass
