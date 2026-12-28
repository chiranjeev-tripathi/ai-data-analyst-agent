from __future__ import annotations
import os
from typing import Any
def get_gemini_api_key() -> str | None:
    """Return the first configured Gemini/Google API key from environment variables."""
    for env_name in ("GEMINI_API_KEY", "GOOGLE_API_KEY"):
        value = os.getenv(env_name, "").strip()
        if value:
            return value
    return None
def generate_text(
    prompt: str,
    model: str = "gemini-3.5-flash-lite",
    system_instruction: str | None = None,
    temperature: float | None = None,
) -> dict[str, Any]:
    """Generate text using the google-genai SDK and return a normalized status dict."""
    api_key = get_gemini_api_key()
    if not api_key:
        return {
            "ok": False,
            "text": "",
            "error": "GEMINI_API_KEY (or GOOGLE_API_KEY) is not set.",
        }
    try:
        from google import genai
        from google.genai import types
    except Exception as exc:
        return {
            "ok": False,
            "text": "",
            "error": f"google-genai SDK is not installed: {exc}",
        }
    try:
        config_kwargs: dict[str, Any] = {}
        if system_instruction:
            config_kwargs["system_instruction"] = system_instruction
        if temperature is not None:
            config_kwargs["temperature"] = temperature
        config = types.GenerateContentConfig(**config_kwargs) if config_kwargs else None
        with genai.Client(api_key=api_key) as client:
            response = client.models.generate_content(
                model=model,
                contents=prompt,
                config=config,
            )
        text = (getattr(response, "text", None) or "").strip()
        return {"ok": True, "text": text, "error": None}
    except Exception as exc:
        return {"ok": False, "text": "", "error": str(exc)}
