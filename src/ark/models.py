from __future__ import annotations

import json
import os
import time
from collections.abc import Iterable
from dataclasses import dataclass, field
from functools import cached_property
from typing import Any

from .traces import (
    record_active_model,
    record_response_usage,
    trace_model_fallback,
    trace_model_retry,
)


MAX_RESPONSE_DEBUG_CHARS = 2_000
MAX_EMPTY_RESPONSE_RETRIES = 1
DEFAULT_RETRY_BACKOFF_SECONDS = 3.0
MAX_ERROR_DETAIL_CHARS = 300
TRANSIENT_STATUS_CODES = frozenset({429, 500, 502, 503, 504})
MODEL_UNAVAILABLE_STATUS_CODES = frozenset({404})
TRANSIENT_ERROR_CLASS_NAMES = frozenset({"APITimeoutError", "APIConnectionError", "TimeoutError"})
EXCLUDED_DISCOVERY_SUBSTRINGS = (
    "embedding",
    "imagen",
    "veo",
    "tts",
    "audio",
    "live",
    "vision",
    "aqa",
    "bisheng",
)
NON_CHAT_EXTRA_SUBSTRINGS = (
    "whisper",
    "dall-e",
    "moderation",
    "rerank",
    "transcribe",
    "speech",
    "babbage",
    "davinci",
    "bison",
    "gecko",
)


@dataclass(frozen=True)
class TokenUsage:
    input_tokens: int | None = None
    output_tokens: int | None = None
    total_tokens: int | None = None


@dataclass(frozen=True)
class ModelResponse:
    content: str
    token_usage: TokenUsage


class EmptyModelResponseError(ValueError):
    pass


def build_model_response(content: str, token_usage: TokenUsage | None = None) -> ModelResponse:
    return ModelResponse(content=content, token_usage=token_usage or TokenUsage())


def _response_field(value: object, name: str) -> object:
    if isinstance(value, dict):
        return value.get(name)
    return getattr(value, name, None)


def _serialize_response_for_error(response: object) -> str:
    model_dump = getattr(response, "model_dump", None)
    if callable(model_dump):
        payload = model_dump(exclude_none=True)
    elif isinstance(response, dict):
        payload = response
    elif hasattr(response, "__dict__"):
        payload = vars(response)
    else:
        payload = repr(response)

    try:
        serialized = json.dumps(payload, default=str, ensure_ascii=True)
    except (TypeError, ValueError):
        serialized = repr(payload)

    if len(serialized) > MAX_RESPONSE_DEBUG_CHARS:
        return f"{serialized[:MAX_RESPONSE_DEBUG_CHARS]}... (truncated)"
    return serialized


def extract_openai_content(response: object) -> str:
    choices = _response_field(response, "choices")

    if not choices:
        raise ValueError("OpenAI-compatible model returned a response without choices.")

    first_choice = choices[0]
    message = _response_field(first_choice, "message") or {}

    content = _response_field(message, "content")

    if isinstance(content, str) and content.strip():
        return content.strip()

    if isinstance(content, list):
        text_parts: list[str] = []
        for part in content:
            if isinstance(part, str):
                text_parts.append(part)
                continue
            if isinstance(part, dict) and part.get("type") == "text" and part.get("text"):
                text_parts.append(str(part["text"]))
                continue
            text = getattr(part, "text", None)
            if text:
                text_parts.append(str(text))
        joined = "".join(text_parts).strip()
        if joined:
            return joined

    finish_reason = _response_field(first_choice, "finish_reason")
    refusal = _response_field(message, "refusal")
    serialized_response = _serialize_response_for_error(response)
    error_message = (
        "OpenAI-compatible model returned a response without message content. "
        f"finish_reason={finish_reason!r}; refusal={refusal!r}; "
        f"response={serialized_response}"
    )
    if refusal is None:
        raise EmptyModelResponseError(error_message)
    raise ValueError(error_message)


def extract_openai_usage(response: object) -> TokenUsage:
    usage = _response_field(response, "usage")
    if usage is None:
        return TokenUsage()

    prompt_tokens = _response_field(usage, "prompt_tokens")
    output_tokens = _response_field(usage, "completion_tokens")
    total_tokens = _response_field(usage, "total_tokens")

    if total_tokens is None and (prompt_tokens is not None or output_tokens is not None):
        total_tokens = (prompt_tokens or 0) + (output_tokens or 0)

    return TokenUsage(
        input_tokens=prompt_tokens,
        output_tokens=output_tokens,
        total_tokens=total_tokens,
    )


def _normalize_model_id(model_id: str) -> str:
    return model_id.strip().removeprefix("models/").strip()


def _extract_status_code(exc: Exception) -> int | None:
    status_code = getattr(exc, "status_code", None)
    if isinstance(status_code, int):
        return status_code
    response = getattr(exc, "response", None)
    response_status = getattr(response, "status_code", None)
    if isinstance(response_status, int):
        return response_status
    return None


def _is_transient_error(exc: Exception) -> bool:
    status_code = _extract_status_code(exc)
    if status_code in TRANSIENT_STATUS_CODES:
        return True
    return any(cls.__name__ in TRANSIENT_ERROR_CLASS_NAMES for cls in type(exc).__mro__)


def _is_model_unavailable_error(exc: Exception) -> bool:
    return _extract_status_code(exc) in MODEL_UNAVAILABLE_STATUS_CODES


def _format_error_code(exc: Exception) -> str:
    status_code = _extract_status_code(exc)
    if status_code is not None:
        return str(status_code)
    return exc.__class__.__name__


def _format_error_detail(exc: Exception) -> str:
    text = str(exc).strip()
    detail = f"{exc.__class__.__name__}: {text}" if text else exc.__class__.__name__
    if len(detail) > MAX_ERROR_DETAIL_CHARS:
        return f"{detail[:MAX_ERROR_DETAIL_CHARS]}..."
    return detail


def _format_seconds(seconds: float) -> str:
    return f"{seconds:g}s"


def _discovery_priority(model_id: str) -> tuple[int, int]:
    lower = model_id.lower()
    is_preview = 1 if ("preview" in lower or "exp" in lower) else 0
    if "gemini" in lower and "flash" in lower:
        return (0, is_preview)
    if "gemini" in lower:
        return (1, is_preview)
    return (2, is_preview)


def filter_compatible_models(
    raw_model_ids: Iterable[str],
    *,
    excluded_models: Iterable[str] = (),
    gemini_only: bool = False,
) -> list[str]:
    seen_excluded = {
        _normalize_model_id(name).lower()
        for name in excluded_models
        if isinstance(name, str) and name.strip()
    }
    blocked_substrings = EXCLUDED_DISCOVERY_SUBSTRINGS + NON_CHAT_EXTRA_SUBSTRINGS
    candidates: list[str] = []

    for raw_id in raw_model_ids:
        if not isinstance(raw_id, str):
            continue
        normalized = _normalize_model_id(raw_id)
        if not normalized:
            continue
        lower = normalized.lower()
        if lower in seen_excluded:
            continue
        if any(substring in lower for substring in blocked_substrings):
            continue
        if gemini_only and "gemini" not in lower:
            continue
        seen_excluded.add(lower)
        candidates.append(normalized)

    candidates.sort(key=_discovery_priority)
    return candidates


@dataclass(kw_only=True)
class Model:
    name: str
    system_prompt: str
    timeout_seconds: int
    base_url: str | None = None
    api_key_env: str | None = None
    fallback_models: tuple[str, ...] = ()
    auto_discover_fallback: bool = True
    retry_backoff_seconds: float = DEFAULT_RETRY_BACKOFF_SECONDS
    active_model: str = field(init=False)
    _candidate_models: list[str] = field(init=False, repr=False)
    _active_index: int = field(init=False, default=0, repr=False)
    _discovered_fallback: bool = field(init=False, default=False, repr=False)
    _discovered_models_set: set[str] = field(init=False, default_factory=set, repr=False)

    def __post_init__(self) -> None:
        normalized_fallbacks: list[str] = []
        seen = {_normalize_model_id(self.name).lower()}
        for model_name in self.fallback_models:
            cleaned = model_name.strip()
            key = _normalize_model_id(cleaned).lower()
            if cleaned and key not in seen:
                seen.add(key)
                normalized_fallbacks.append(cleaned)
        self.fallback_models = tuple(normalized_fallbacks)
        self.active_model = self.name
        self._candidate_models = [self.name, *self.fallback_models]

    def call(self, user_prompt: str, history: str) -> ModelResponse:
        user_message = f"User task:\n{user_prompt}\n\nAgent history:\n{history}"
        for _ in range(MAX_EMPTY_RESPONSE_RETRIES):
            try:
                return self._parse_response(self._request(user_message))
            except EmptyModelResponseError:
                pass

        return self._parse_response(self._request(user_message))

    def _parse_response(self, response: object) -> ModelResponse:
        usage = extract_openai_usage(response)
        record_response_usage(usage)
        return build_model_response(extract_openai_content(response), usage)

    def _send_chat_completion(self, model_name: str, user_prompt: str) -> object:
        return self._client.chat.completions.create(
            model=model_name,
            messages=[
                {"role": "system", "content": self.system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        )

    def _build_request_error(self, model_name: str, exc: Exception) -> RuntimeError:
        endpoint = self.base_url or "default OpenAI endpoint"
        return RuntimeError(
            f"OpenAI-compatible request failed for {endpoint} (model={model_name}): "
            f"{exc.__class__.__name__}: {exc}"
        )

    def _discover_fallback_models(self) -> list[str]:
        models_api = getattr(self._client, "models", None)
        list_models = getattr(models_api, "list", None)
        if not callable(list_models):
            return []

        print(
            "[Fallback] Configured models exhausted. Auto-discovering compatible models...",
            flush=True,
        )
        try:
            response = list_models()
        except Exception as exc:  # noqa: BLE001
            print(
                f"[Fallback] Auto-discovery failed: {exc.__class__.__name__}: {exc}",
                flush=True,
            )
            return []

        items = _response_field(response, "data")
        if items is None:
            items = response

        raw_ids: list[str] = []
        try:
            for item in items:
                model_id = _response_field(item, "id")
                if isinstance(model_id, str) and model_id.strip():
                    raw_ids.append(model_id)
        except TypeError:
            return []

        gemini_only = (
            "gemini" in self.name.lower()
            or "googleapis.com" in (self.base_url or "").lower()
        )
        return filter_compatible_models(
            raw_ids,
            excluded_models=self._candidate_models,
            gemini_only=gemini_only,
        )

    def _advance_to_next_model(self) -> str | None:
        if self._active_index + 1 < len(self._candidate_models):
            self._active_index += 1
            return self._candidate_models[self._active_index]

        if self.auto_discover_fallback and not self._discovered_fallback:
            self._discovered_fallback = True
            discovered = self._discover_fallback_models()
            if discovered:
                self._discovered_models_set.update(discovered)
                self._candidate_models.extend(discovered)
                self._active_index += 1
                return self._candidate_models[self._active_index]

        return None

    def _request(self, user_prompt: str) -> object:
        while True:
            current_model = self._candidate_models[self._active_index]
            self.active_model = current_model
            record_active_model(current_model)

            try:
                return self._send_chat_completion(current_model, user_prompt)
            except Exception as exc:  # noqa: BLE001
                if _is_transient_error(exc):
                    reason_code = _format_error_code(exc)
                    detail = _format_error_detail(exc)
                    backoff = self.retry_backoff_seconds
                    print(
                        f"[Retry] Model '{current_model}' failed ({reason_code}). "
                        f"Retrying in {_format_seconds(backoff)}...",
                        flush=True,
                    )
                    trace_model_retry(current_model, reason_code, backoff, detail)
                    if backoff > 0:
                        time.sleep(backoff)
                    try:
                        return self._send_chat_completion(current_model, user_prompt)
                    except Exception as retry_exc:  # noqa: BLE001
                        exc = retry_exc
                        if not (_is_transient_error(exc) or _is_model_unavailable_error(exc)):
                            raise self._build_request_error(current_model, exc) from exc
                elif not _is_model_unavailable_error(exc):
                    raise self._build_request_error(current_model, exc) from exc

                next_model = self._advance_to_next_model()
                if next_model is None:
                    raise self._build_request_error(current_model, exc) from exc

                reason_code = _format_error_code(exc)
                detail = _format_error_detail(exc)
                source = "auto_discovered" if next_model in self._discovered_models_set else "configured"
                self.active_model = next_model
                print(
                    f"[Fallback] Model '{current_model}' failed ({reason_code}). "
                    f"Switching to '{next_model}'.",
                    flush=True,
                )
                trace_model_fallback(
                    current_model,
                    next_model,
                    reason_code,
                    detail=detail,
                    source=source,
                )

    @cached_property
    def _client(self) -> Any:
        try:
            from openai import OpenAI
        except ImportError as exc:
            raise RuntimeError(
                "OpenAI Python package not installed. Run pip install -r requirements.txt."
            ) from exc

        return OpenAI(
            api_key=self._api_key(),
            base_url=self.base_url,
            timeout=self.timeout_seconds,
            max_retries=0,
        )

    def _api_key(self) -> str:
        if self.api_key_env is None:
            return os.environ.get("OPENAI_API_KEY", "ark")

        api_key = os.environ.get(self.api_key_env)
        if not api_key:
            raise ValueError(f"Missing {self.api_key_env} for OpenAI-compatible model.")
        return api_key
