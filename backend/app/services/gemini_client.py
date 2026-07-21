"""
Thin wrapper around Google Gemini so the rest of the app never talks to the
SDK directly. If GEMINI_API_KEY is missing, every call falls back to a clearly
labelled rule-based response instead of crashing the whole app.
"""

import logging

from app.core.config import settings

logger = logging.getLogger(__name__)

_configured = False


def _ensure_configured() -> bool:
    """Configure the Google Gemini SDK once."""
    global _configured

    if not settings.GEMINI_API_KEY:
        return False

    if _configured:
        return True

    try:
        import google.generativeai as genai

        genai.configure(api_key=settings.GEMINI_API_KEY)
        _configured = True
        return True

    except Exception as exc:
        logger.error("Failed to configure Gemini SDK: %s", exc)
        return False


def is_available() -> bool:
    return bool(settings.GEMINI_API_KEY)


def generate_text(
    prompt: str,
    temperature: float = 0.2,
    max_output_tokens: int = 1024,
) -> str:
    """
    Generate text using Gemini.

    Raises RuntimeError whenever Gemini cannot be used.
    Callers should catch RuntimeError and use their own fallback.
    """

    if not _ensure_configured():
        raise RuntimeError(
            "GEMINI_API_KEY is not configured."
        )

    try:
        import google.generativeai as genai

        model = genai.GenerativeModel(settings.GEMINI_CHAT_MODEL)

        response = model.generate_content(
            prompt,
            generation_config=genai.types.GenerationConfig(
                temperature=temperature,
                max_output_tokens=max_output_tokens,
            ),
        )

        return (response.text or "").strip()

    except Exception as exc:
        logger.warning("Gemini request failed: %s", exc)

        raise RuntimeError(
            f"Gemini unavailable: {exc}"
        ) from exc