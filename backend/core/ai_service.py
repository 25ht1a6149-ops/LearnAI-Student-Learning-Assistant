
import os
import logging
from pathlib import Path
from dotenv import load_dotenv
from google import genai
from google.genai import types

logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env")


def generate_ai_response(
    prompt: str,
    system_instruction: str = "You are a helpful and accurate college teacher.",
    ollama_model: str = "qwen2.5:3b",
    temperature: float = 0.3,
    response_format: str | None = None,
    num_predict: int | None = None,
    num_ctx: int | None = None,
) -> str:

    errors = []
    api_key = os.getenv("GEMINI_API_KEY")
    model = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")

    # 1. Gemini
    if api_key:
        try:
            client = genai.Client(api_key=api_key)

            config_args = {
                "system_instruction": system_instruction,
                "temperature": temperature,
            }

            if response_format:
                config_args["response_mime_type"] = (
                    "application/json"
                    if response_format.lower() == "json"
                    else response_format
                )

            config = types.GenerateContentConfig(**config_args)

            response = client.models.generate_content(
                model=model,
                contents=prompt,
                config=config,
            )

            answer = response.text

            if isinstance(answer, str) and answer.strip():
                logger.info("Gemini response generated successfully.")
                return answer.strip()

            raise ValueError("Gemini returned an empty response.")

        except Exception as exc:
            error_message = str(exc)[:500]

            if api_key:
                error_message = error_message.replace(api_key, "[REDACTED]")

            logger.exception(
                "Gemini failed. Model=%s Error=%s: %s",
                model,
                type(exc).__name__,
                error_message,
            )
            errors.append(f"Gemini: {type(exc).__name__}")

    else:
        logger.error("GEMINI_API_KEY is not configured.")
        errors.append("Gemini: API key not configured")

    # 2. Ollama fallback
    try:
        import ollama

        options = {"temperature": temperature}

        if num_predict is not None:
            options["num_predict"] = num_predict

        if num_ctx is not None:
            options["num_ctx"] = num_ctx

        kwargs = {
            "model": ollama_model,
            "messages": [
                {"role": "system", "content": system_instruction},
                {"role": "user", "content": prompt},
            ],
            "options": options,
        }

        if response_format:
            kwargs["format"] = response_format

        response = ollama.chat(**kwargs)
        answer = response["message"]["content"]

        if isinstance(answer, str) and answer.strip():
            logger.info("Ollama response generated successfully.")
            return answer.strip()

        raise ValueError("Ollama returned an empty response.")

    except Exception as exc:
        logger.exception(
            "Ollama fallback failed: %s",
            type(exc).__name__,
        )
        errors.append(f"Ollama: {type(exc).__name__}")

    raise RuntimeError(
        "All AI providers are unavailable. " + "; ".join(errors)
    )
