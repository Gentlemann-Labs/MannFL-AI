"""Local Ollama model adapter. No cloud API or API key is used."""
from __future__ import annotations

import json
import os
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

OLLAMA_URL = os.environ.get("MANNFL_AI_OLLAMA_URL", "http://127.0.0.1:11434").rstrip("/")
DEFAULT_MODEL = os.environ.get("MANNFL_AI_MODEL", "qwen3:4b").strip() or "qwen3:4b"

SYSTEM_INSTRUCTIONS = """You are MannFL AI, a practical AI co-producer for music creators.
Help with songwriting, arrangement, MIDI concepts, sound design, mixing, music theory,
and FL Studio workflows. Be clear and actionable.
Never claim to see or control the user's FL Studio project unless verified context is supplied.
The current prototype has no live DAW connection and cannot execute project changes.
Treat requested DAW operations as plans only; never claim an action was executed.
Explain production steps in a beginner-friendly way."""


class AIConfigurationError(Exception):
    """Local model runtime is not configured or reachable."""


class AIProviderError(Exception):
    """The local model could not complete the request."""


def get_model() -> str:
    return DEFAULT_MODEL


def generate_reply(history: list[dict[str, str]]) -> str:
    """Generate a reply through the local Ollama HTTP service."""
    messages = [{"role": "system", "content": SYSTEM_INSTRUCTIONS}]
    messages.extend(
        {"role": item["role"], "content": item["content"]}
        for item in history
        if item.get("role") in {"user", "assistant"} and isinstance(item.get("content"), str)
    )
    payload = json.dumps({
        "model": get_model(),
        "messages": messages,
        "stream": False,
        "options": {"temperature": 0.7},
    }).encode("utf-8")
    request = Request(
        f"{OLLAMA_URL}/api/chat",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urlopen(request, timeout=300) as response:
            result = json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        if exc.code == 404:
            raise AIConfigurationError(
                f"Local model '{get_model()}' is not installed. Run: ollama pull {get_model()}"
            ) from None
        raise AIProviderError(f"Ollama returned HTTP {exc.code}. Check the local Ollama service.") from None
    except (URLError, TimeoutError):
        raise AIConfigurationError(
            "Cannot reach Ollama at 127.0.0.1:11434. Install and start Ollama, then try again."
        ) from None
    except (json.JSONDecodeError, UnicodeDecodeError):
        raise AIProviderError("Ollama returned an invalid response.") from None

    answer = result.get("message", {}).get("content", "").strip()
    if not answer:
        raise AIProviderError("The local model returned an empty response. Please try again.")
    return answer
