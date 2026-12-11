"""Gemini and Dahl hosted LLM REST wrappers. Credentials stay in local .env."""

import os
import re
import time
from pathlib import Path

import requests

try:  # python-dotenv is optional: environment variables still work without it
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover
    load_dotenv = None

ENV_PATH = Path(__file__).resolve().parent.parent / ".env"
API_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
DEFAULT_MODEL = "gemini-3.8-flash"
TRIES_PER_MODEL = 4
REQUEST_TIMEOUT = 90
PLACEHOLDER_KEYS = {"", "your_key_here", "your-key-here", "changeme"}

# These Gemini model IDs currently have a Standard free tier according to the
# official Gemini API pricing page. Free-tier limits and availability can change.
GEMINI_MODEL_OPTIONS = {
    "Gemini · 3.8 Flash (Free tier)": "gemini-3.8-flash",
    "Gemini · 3.5 Flash (Free tier)": "gemini-3.5-flash",
    "Gemini · 3.5 Flash-Lite (Free tier)": "gemini-3.5-flash-lite",
    "Gemini · 3.1 Flash-Lite (Free tier)": "gemini-3.1-flash-lite",
}
DAHL_MODEL_OPTIONS = {
    "Dahl · DeepSeek V4 Flash (Free credits)": "deepseek-ai/DeepSeek-V4-Flash-0731",
    "Dahl · MiniMax M2.7 (Free credits)": "MiniMaxAI/MiniMax-M2.7",
}
MODEL_OPTIONS = {**GEMINI_MODEL_OPTIONS, **DAHL_MODEL_OPTIONS}

_env_loaded = False


class LLMError(Exception):
    """Raised when the selected LLM cannot answer. Messages are safe to display."""


def _load_env_once():
    """Load .env once. Real environment variables always win (override=False)."""
    global _env_loaded
    if _env_loaded:
        return
    _env_loaded = True
    if load_dotenv is not None and ENV_PATH.exists():
        load_dotenv(ENV_PATH, override=False)


def _settings():
    _load_env_once()

    keys = []
    for name in ("GEMINI_API_KEY", "GEMINI_API_KEY_2"):
        key = os.getenv(name, "").strip()
        if key.lower() not in PLACEHOLDER_KEYS and key not in keys:
            keys.append(key)

    models = []
    main = os.getenv("GEMINI_MODEL", DEFAULT_MODEL).strip()
    if main:
        models.append(main)
    for model_name in os.getenv("GEMINI_FALLBACK_MODEL", "").split(","):
        model_name = model_name.strip()
        if model_name and model_name not in models:
            models.append(model_name)

    return keys, models


def has_key():
    """Return whether at least one non-placeholder Gemini API key is configured."""
    keys, _ = _settings()
    return bool(keys)


def configured_default_model():
    """Read the configured default model after loading the local .env file."""
    _, models = _settings()
    return models[0] if models else DEFAULT_MODEL


def is_dahl_model(model):
    return model in DAHL_MODEL_OPTIONS.values()


def dahl_key():
    _load_env_once()
    key = os.getenv("DAHL_API_KEY", "").strip()
    return key if key.lower() not in PLACEHOLDER_KEYS | {"your_dahl_api_key"} else ""


def model_available(model=None):
    return bool(dahl_key()) if is_dahl_model(model) else has_key()


def _generate_dahl(system_prompt, messages, temperature, max_tokens, model):
    key = dahl_key()
    if not key:
        raise LLMError("No Dahl API key configured.")
    base = os.getenv("DAHL_BASE_URL", "https://inference.dahl.global/v1").rstrip("/")
    if base != "https://inference.dahl.global/v1":
        raise LLMError("Dahl base URL must be https://inference.dahl.global/v1.")
    payload = {"model": model, "messages": [{"role": "system", "content": system_prompt}] + list(messages),
               "temperature": temperature, "max_tokens": max_tokens, "stream": False}
    try:
        response = requests.post(base + "/chat/completions", headers={"Authorization": "Bearer " + key},
                                 json=payload, timeout=90, allow_redirects=False)
    except requests.Timeout:
        raise LLMError("Dahl request timed out. Select another model or retry later.") from None
    except requests.RequestException:
        raise LLMError("Dahl connection failed.") from None
    if response.status_code != 200:
        code = response.status_code
        if code in (402, 429):
            raise LLMError(f"Dahl credits or rate limit unavailable ({code}). Do not purchase credits; select another model.")
        raise LLMError(f"Dahl API request failed ({code}). Check key, allocated free tokens or model availability.")
    try:
        answer = response.json()["choices"][0]["message"]["content"].strip()
    except (ValueError, KeyError, IndexError, TypeError, AttributeError):
        answer = ""
    answer = re.sub(r"<think>.*?</think>", "", answer, flags=re.IGNORECASE | re.DOTALL).strip()
    if not answer:
        raise LLMError("Dahl returned no usable answer.")
    return answer


def _generate_gemini(system_prompt, messages, temperature, max_tokens, selected_model=None):
    keys, configured_models = _settings()
    if not keys:
        raise LLMError("No Gemini API key is configured (offline mode).")

    # An explicit UI choice uses exactly that model. The user can select another
    # model in the sidebar if it reaches its free-tier quota or is unavailable.
    models = [selected_model] if selected_model else configured_models
    if not models:
        models = [DEFAULT_MODEL]

    contents = []
    for item in messages:
        role = "model" if item["role"] == "assistant" else "user"
        contents.append({"role": role, "parts": [{"text": item["content"]}]})

    payload = {
        "systemInstruction": {"parts": [{"text": system_prompt}]},
        "contents": contents,
        "generationConfig": {"temperature": temperature, "maxOutputTokens": max_tokens},
    }

    errors = []
    for key_number, key in enumerate(keys, start=1):
        headers = {"x-goog-api-key": key, "Content-Type": "application/json"}
        bad_key = False
        for model_name in models:
            if bad_key:
                break
            url = API_URL.format(model=model_name)
            tag = f"[key {key_number}, {model_name}]"

            for attempt in range(TRIES_PER_MODEL):
                try:
                    response = requests.post(url, headers=headers, json=payload, timeout=REQUEST_TIMEOUT)
                except requests.Timeout:
                    errors.append(f"{tag} Request timed out.")
                    continue
                except requests.RequestException as exc:
                    errors.append(f"{tag} Network error ({type(exc).__name__}).")
                    time.sleep(1)
                    continue

                code = response.status_code
                if code == 200:
                    try:
                        data = response.json()
                        parts = data["candidates"][0]["content"]["parts"]
                        answer = "".join(part.get("text", "") for part in parts).strip()
                    except (ValueError, KeyError, IndexError, TypeError, AttributeError):
                        errors.append(f"{tag} No usable answer (maybe blocked).")
                        break
                    if answer:
                        return answer
                    errors.append(f"{tag} Empty answer.")
                    break

                if code == 429:
                    errors.append(f"{tag} Free-tier quota or rate limit reached (429). Select another model or retry later.")
                    break
                if code in (500, 502, 503, 504):
                    errors.append(f"{tag} Provider server busy ({code}).")
                    if attempt < TRIES_PER_MODEL - 1:
                        time.sleep(2 ** (attempt + 1))
                        continue
                    break
                if code == 404:
                    errors.append(f"{tag} Model not available for this key (404).")
                    break
                if code in (400, 401, 403):
                    errors.append(f"{tag} Key or request problem ({code}).")
                    bad_key = True
                    break
                errors.append(f"{tag} Unexpected provider error ({code}).")
                break

    raise LLMError(" | ".join(errors[-4:]) if errors else "The AI service did not answer.")


def generate(system_prompt, messages, temperature=0.6, max_tokens=4096, model=None):
    """Generate using the selected Gemini or Dahl API model.

    `model=None` preserves the original environment-based Gemini configuration.
    """
    if is_dahl_model(model):
        return _generate_dahl(system_prompt, messages, temperature, max_tokens, model)
    return _generate_gemini(system_prompt, messages, temperature, max_tokens, selected_model=model)
