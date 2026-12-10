import asyncio
import logging
from contextlib import asynccontextmanager
from contextvars import ContextVar
from functools import cache
from time import perf_counter
from typing import TypeVar

import httpx
from pydantic import BaseModel, ValidationError

from config import settings

logger = logging.getLogger(__name__)
# One generation at a time across REST, WebSockets, extraction and follow-up.
generation_slot = asyncio.Lock()
Schema = TypeVar("Schema", bound=BaseModel)
CONTEXT_LIMIT = 4096
active_client: ContextVar[httpx.AsyncClient | None] = ContextVar("ollama_client", default=None)
INFERENCE_METRICS = (
    "total_duration", "load_duration", "prompt_eval_count", "prompt_eval_cached_count",
    "prompt_eval_duration", "eval_count", "eval_duration", "done_reason",
)


class OllamaError(Exception):
    def __init__(self, code: str, message: str, http_status: int = 502):
        super().__init__(message)
        self.code = code
        self.http_status = http_status


def create_client() -> httpx.AsyncClient:
    timeout = httpx.Timeout(settings.OLLAMA_TIMEOUT_SECONDS, connect=settings.OLLAMA_CONNECT_TIMEOUT_SECONDS)
    return httpx.AsyncClient(
        timeout=timeout, trust_env=False,
        transport=httpx.AsyncHTTPTransport(
            retries=settings.OLLAMA_CONNECT_RETRIES, trust_env=False,
            limits=httpx.Limits(max_connections=4, max_keepalive_connections=2, keepalive_expiry=120),
        ),
    )


@asynccontextmanager
async def ollama_session(client: httpx.AsyncClient | None = None):
    if client is None:
        client = active_client.get()
        if client is not None:
            yield client
        else:
            async with create_client() as owned_client, ollama_session(owned_client):
                yield owned_client
        return
    token = active_client.set(client)
    try:
        yield client
    finally:
        active_client.reset(token)


async def check_ollama() -> None:
    async with ollama_session() as client:
        payload = await request(client, "GET", "/api/tags", timeout=5)
    models = payload.get("models")
    if not isinstance(models, list):
        raise OllamaError("invalid_ollama_response", "Ollama returned an invalid model list.")
    if not any(isinstance(item, dict) and item.get("name") == settings.MODEL_NAME for item in models):
        raise OllamaError(
            "model_missing", f"Install the local model with ollama pull {settings.MODEL_NAME}.", 503
        )


async def request(client: httpx.AsyncClient, method: str, path: str, **kwargs) -> dict:
    try:
        started = perf_counter()
        response = await client.request(method, settings.OLLAMA_URL.rstrip("/") + path, **kwargs)
        response.raise_for_status()
        payload = response.json()
        if not isinstance(payload, dict):
            raise ValueError("Expected an Ollama JSON object")
        if path in {"/api/chat", "/api/generate"}:
            logger.info(
                "Ollama %s wall_ms=%.2f metrics=%s", path, (perf_counter() - started) * 1000,
                {key: payload[key] for key in INFERENCE_METRICS if key in payload},
            )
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
        if status == 404 and path in {"/api/chat", "/api/generate"}:
            raise OllamaError(
                "model_missing", f"Install the local model with ollama pull {settings.MODEL_NAME}.", 503
            ) from exc
        raise OllamaError("ollama_http_error", f"Ollama rejected the request (HTTP {status}).") from exc
    except ValueError as exc:
        raise OllamaError("invalid_ollama_response", "Ollama returned an invalid response.") from exc


async def request_generation(path: str, body: dict) -> dict:
    queue_timeout = settings.OLLAMA_QUEUE_TIMEOUT_SECONDS or settings.OLLAMA_TIMEOUT_SECONDS * 2
    try:
        async with asyncio.timeout(queue_timeout):
            await generation_slot.acquire()
    except TimeoutError as exc:
        raise OllamaError(
            "ollama_busy", "The local model is busy. Retry when the current analysis finishes.", 503
        ) from exc
    async def send():
        try:
            async with ollama_session() as client:
                return await request(client, "POST", path, json=body)
        finally:
            generation_slot.release()

    # On a client disconnect, let the in-flight request settle before another generation starts.
    task = asyncio.create_task(send())
    try:
        return await asyncio.shield(task)
    except asyncio.CancelledError:
        await asyncio.gather(task, return_exceptions=True)
        raise


async def preload_ollama() -> None:
    payload = await request_generation("/api/generate", {
        "model": settings.MODEL_NAME, "stream": False, "keep_alive": settings.OLLAMA_KEEP_ALIVE,
        "options": {"temperature": 0, "num_ctx": CONTEXT_LIMIT},
    })
    if payload.get("done") is not True:
        raise OllamaError("invalid_ollama_response", "Ollama did not confirm model preloading.")


@cache
def output_schema(schema: type[BaseModel]) -> dict:
    return schema.model_json_schema()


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
        "keep_alive": settings.OLLAMA_KEEP_ALIVE,
        "options": {"temperature": 0, "num_predict": max_tokens, "num_ctx": CONTEXT_LIMIT},
    }
    if schema is not None:
        body["format"] = output_schema(schema)

    payload = await request_generation("/api/chat", body)

    if payload.get("done_reason") == "length":
        raise OllamaError("truncated_response", "Ollama reached its output limit before finishing.")
    message = payload.get("message")
    content = message.get("content") if isinstance(message, dict) else None
    if not isinstance(content, str) or not content.strip() or payload.get("done") is not True:
        raise OllamaError("invalid_ollama_response", "Ollama did not return a complete response.")
    return content.strip()


async def generate_structured(
    schema: type[Schema], prompt: str, system_prompt: str, *, max_tokens: int = 320,
) -> Schema:
    for attempt in range(1 + settings.OLLAMA_STRUCTURED_RETRIES):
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
