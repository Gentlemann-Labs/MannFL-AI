"""OpenAI provider adapter for MannFL AI."""
from __future__ import annotations

import os
from typing import Any

SYSTEM_INSTRUCTIONS = """You are MannFL AI, a practical AI co-producer for music creators.
Help with songwriting, arrangement, sound design, mixing, music theory, and FL Studio workflows.
Be clear and actionable. Do not claim to see or control the user's FL Studio project.
The current prototype has no DAW connection and cannot execute project changes.
When giving production instructions, explain steps in a way a beginner can follow."""


class AIConfigurationError(Exception):
    """The OpenAI provider is not configured."""


class AIProviderError(Exception):
    """The provider could not complete the request."""


def get_client():
    api_key = os.environ.get("OPENAI_API_KEY", "").strip()
    if not api_key:
        raise AIConfigurationError(
            "OPENAI_API_KEY is not configured. Add it to your Windows user environment variables."
        )
    try:
        from openai import OpenAI
    except ImportError as exc:
        raise AIConfigurationError(
            "The OpenAI Python package is missing. Run: py -m pip install -e ."
        ) from exc
    return OpenAI(api_key=api_key)


def get_model() -> str:
    return os.environ.get("MANNFL_AI_MODEL", "gpt-5-mini").strip() or "gpt-5-mini"


def generate_reply(history: list[dict[str, str]]) -> str:
    """Generate an answer using the Responses API; API key stays server-side."""
    client = get_client()
    try:
        response = client.responses.create(
            model=get_model(),
            instructions=SYSTEM_INSTRUCTIONS,
            input=history,
        )
        answer = (response.output_text or "").strip()
        if not answer:
            raise AIProviderError("The AI provider returned an empty response. Please try again.")
        return answer
    except AIConfigurationError:
        raise
    except Exception as exc:
        # Avoid returning request headers, credentials, or raw SDK internals to the browser.
        status = getattr(exc, "status_code", None)
        if status == 401:
            raise AIProviderError("OpenAI rejected the API key. Check that the key is correct and active.") from None
        if status == 429:
            raise AIProviderError("OpenAI rate limit or API billing/quota issue. Check your API usage and billing settings.") from None
        if status in (500, 502, 503, 504):
            raise AIProviderError("OpenAI is temporarily unavailable. Please try again shortly.") from None
        raise AIProviderError("The OpenAI request failed. Check your internet connection, model setting, and API project access.") from None
