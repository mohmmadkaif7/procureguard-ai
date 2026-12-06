import asyncio
import logging
from typing import TypeVar

import httpx
from pydantic import BaseModel, ValidationError

from config import settings

logger = logging.getLogger(__name__)
# One generation at a time across REST, WebSockets, extraction and follow-up.
generation_slot = asyncio.Lock()
Schema = TypeVar("Schema", bound=BaseModel)


class OllamaError(Exception):
    def __init__(self, code: str, message: str, http_status: int = 502):
        super().__init__(message)
        self.code = code
        self.http_status = http_status


async def check_ollama() -> None:
    async with httpx.AsyncClient(timeout=5, trust_env=False) as client:
        payload = await request(client, "GET", "/api/tags")
    models = payload.get("models")
    if not isinstance(models, list):
        raise OllamaError("invalid_ollama_response", "Ollama returned an invalid model list.")
    if not any(isinstance(item, dict) and item.get("name") == settings.MODEL_NAME for item in models):
        raise OllamaError(
            "model_missing", f"Install the local model with ollama pull {settings.MODEL_NAME}.", 503
        )


async def request(client: httpx.AsyncClient, method: str, path: str, **kwargs) -> dict:
    try:
        response = await client.request(method, settings.OLLAMA_URL.rstrip("/") + path, **kwargs)
        response.raise_for_status()
        payload = response.json()
        if not isinstance(payload, dict):
            raise ValueError("Expected an Ollama JSON object")
        return payload
    except httpx.TimeoutException as exc:
        logger.warning("Ollama %s timed out (%s)", path, type(exc).__name__)
        raise OllamaError(
            "ollama_timeout", "Ollama timed out. Check that the model is running and retry.", 504
        ) from exc
    except httpx.RequestError as exc:
        logger.warning("Ollama %s connection failed (%s)", path, type(exc).__name__)
        raise OllamaError(
            "ollama_unavailable", "Cannot reach Ollama. Start Ollama and retry the assessment.", 503
        ) from exc
    except httpx.HTTPStatusError as exc:
        status = exc.response.status_code
        logger.warning("Ollama %s returned HTTP %s", path, status)
        if status in {400, 413} and "context" in exc.response.text.lower():
            raise OllamaError(
                "input_too_large", "The evidence exceeds the local model’s context. Shorten the text and retry.", 422
            ) from exc
        if status == 404 and path == "/api/chat":
            raise OllamaError(
                "model_missing", f"Install the local model with ollama pull {settings.MODEL_NAME}.", 503
            ) from exc
        raise OllamaError("ollama_http_error", f"Ollama rejected the request (HTTP {status}).") from exc
    except ValueError as exc:
        raise OllamaError("invalid_ollama_response", "Ollama returned an invalid response.") from exc


async def call_ollama(
    prompt: str, system_prompt: str, *, schema: type[BaseModel] | None = None,
    max_tokens: int = 320,
) -> str:
    body = {
        "model": settings.MODEL_NAME,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": prompt},
        ],
        "stream": False,
        "truncate": False,
        "shift": False,
        "keep_alive": "5m",
        "options": {"temperature": 0, "num_predict": max_tokens, "num_ctx": 4096},
    }
    if schema is not None:
        body["format"] = schema.model_json_schema()

    try:
        await asyncio.wait_for(generation_slot.acquire(), timeout=settings.OLLAMA_TIMEOUT_SECONDS * 2)
    except TimeoutError as exc:
        raise OllamaError(
            "ollama_busy", "The local model is busy. Retry when the current analysis finishes.", 503
        ) from exc
    try:
        timeout = httpx.Timeout(settings.OLLAMA_TIMEOUT_SECONDS, connect=5)
        async with httpx.AsyncClient(timeout=timeout, trust_env=False) as client:
            payload = await request(client, "POST", "/api/chat", json=body)
    finally:
        generation_slot.release()

    message = payload.get("message")
    content = message.get("content") if isinstance(message, dict) else None
    if not isinstance(content, str) or not content.strip() or not payload.get("done"):
        raise OllamaError("invalid_ollama_response", "Ollama did not return a complete response.")
    if payload.get("done_reason") == "length":
        raise OllamaError("truncated_response", "Ollama reached its output limit before finishing.")
    return content.strip()


async def generate_structured(
    schema: type[Schema], prompt: str, system_prompt: str, *, max_tokens: int = 320,
) -> Schema:
    for attempt in range(2):
        try:
            response = await call_ollama(
                prompt, system_prompt, schema=schema, max_tokens=max_tokens + 192 * attempt
            )
            return schema.model_validate_json(response)
        except ValidationError as exc:
            logger.warning("Ollama response failed %s validation (%s errors)", schema.__name__, exc.error_count())
        except OllamaError as exc:
            if exc.code != "truncated_response":
                raise
            logger.warning("Ollama response for %s reached its output limit", schema.__name__)
    raise OllamaError("invalid_model_output", "The local model could not produce a valid structured response.")
