"""Thin wrapper around the local Ollama model."""
import json
from collections.abc import Iterator

import ollama

from src.config import CHAT_MODEL, OLLAMA_HOST

_client = ollama.Client(host=OLLAMA_HOST)


def chat(prompt: str, schema: dict | None = None) -> str:
    response = _client.chat(
        model=CHAT_MODEL,
        messages=[{"role": "user", "content": prompt}],
        format=schema,
        think=False,
        options={"temperature": 0},
    )
    return response["message"]["content"]


def chat_json(prompt: str, schema: dict) -> dict:
    return json.loads(chat(prompt, schema))


def stream(prompt: str) -> Iterator[str]:
    for chunk in _client.chat(
        model=CHAT_MODEL,
        messages=[{"role": "user", "content": prompt}],
        stream=True,
        think=False,
        options={"temperature": 0.1},
    ):
        if text := chunk["message"]["content"]:
            yield text
