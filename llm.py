from __future__ import annotations

import os
from typing import Any

from openai import OpenAI

BASE_URL = os.getenv("LLM_BASE_URL")
MODEL = os.getenv("LLM_MODEL")

_client: OpenAI | None = None

def client() -> OpenAI:
    global _client
    if _client is None:
        key = os.getenv("LLM_API_KEY")
        if not key:
            raise SystemExit("LLM_API_KEY is not set")
        _client = OpenAI(api_key=key, base_url=BASE_URL, max_retries=3, timeout=60)
    return _client

def chat(messages: list[dict[str, Any]], tools: list[dict[str, Any]] | None = None) -> Any:
    kwargs: dict[str, Any] = {
        "model": MODEL,
        "messages": messages,
    }
    if tools:
        kwargs["tools"] = tools
    return client().chat.completions.create(**kwargs).choices[0].message

def ask(prompt: str, system_prompt: str = "You are a helpful assistant.") -> str:
    reply = chat([
        {
            "role": "system",
            "content": system_prompt
        },
        {
            "role": "user",
            "content": prompt,
        },
    ])
    return reply.content or ""
