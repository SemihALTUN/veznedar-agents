"""Thin wrapper around the local Ollama model."""
import json
from collections.abc import Iterator

import ollama

from src.config import CHAT_MODEL, KEEP_ALIVE, OLLAMA_HOST

_client = ollama.Client(host=OLLAMA_HOST)
MAX_JSON_TOKENS = 512
MAX_TEXT_TOKENS = 1024


def chat(prompt: str, schema: dict | None = None) -> str:
    response = _client.chat(
        model=CHAT_MODEL,
        messages=[{"role": "user", "content": prompt}],
        format=schema,
        think=False,
        keep_alive=KEEP_ALIVE,
        # A cap stops the rare case where the model repeats itself and never ends the JSON.
        options={"temperature": 0, "num_predict": MAX_JSON_TOKENS if schema else MAX_TEXT_TOKENS},
    )
    return response["message"]["content"]


def chat_json(prompt: str, schema: dict) -> dict:
    """Raises ValueError if the model's output is not valid JSON (for example cut off by the token cap)."""
    try:
        return json.loads(chat(prompt, schema))
    except json.JSONDecodeError as exc:
        raise ValueError(f"Model returned invalid JSON: {exc}") from exc


def stream(prompt: str) -> Iterator[str]:
    for chunk in _client.chat(
        model=CHAT_MODEL,
        messages=[{"role": "user", "content": prompt}],
        stream=True,
        think=False,
        keep_alive=KEEP_ALIVE,
        options={"temperature": 0.1, "num_predict": MAX_TEXT_TOKENS},
    ):
        if text := chunk["message"]["content"]:
            yield text


def warm_up() -> None:
    """Load the model into memory so the first real question is not slow."""
    try:
        chat("Merhaba")
    except Exception:  # Ollama not running yet: the first question will show the error
        pass
