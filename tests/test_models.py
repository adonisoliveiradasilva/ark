from __future__ import annotations

import sys
from types import SimpleNamespace

import pytest

from ark import traces
from ark.inputs import Context
from ark.models import (
    EmptyModelResponseError,
    Model,
    extract_openai_content,
    extract_openai_usage,
    filter_compatible_models,
)


def build_openai_context() -> Context:
    return Context(
        model=Model(
            name="local-model",
            system_prompt="system prompt",
            timeout_seconds=30,
            base_url="http://localhost:8000/v1",
        ),
        user_prompt="user prompt",
        workspace_path=SimpleNamespace(),
    )


def install_fake_openai(monkeypatch, responses: list[dict[str, object]]) -> dict[str, int]:
    seen = {"calls": 0, "clients": 0}

    class FakeOpenAI:
        def __init__(self, **_kwargs: object) -> None:
            seen["clients"] += 1
            self.chat = SimpleNamespace(completions=SimpleNamespace(create=self.create_completion))

        def create_completion(self, **_kwargs: object) -> dict[str, object]:
            response = responses[seen["calls"]]
            seen["calls"] += 1
            return response

    monkeypatch.setitem(sys.modules, "openai", SimpleNamespace(OpenAI=FakeOpenAI))
    return seen


def test_model_reuses_openai_client(monkeypatch) -> None:
    responses = [
        {"choices": [{"message": {"content": "first"}}]},
        {"choices": [{"message": {"content": "second"}}]},
    ]
    seen = install_fake_openai(monkeypatch, responses)
    model = build_openai_context().model

    first_response = model.call("first prompt", "first history")
    second_response = model.call("second prompt", "second history")

    assert first_response.content == "first"
    assert second_response.content == "second"
    assert seen == {"calls": 2, "clients": 1}


def test_extract_openai_usage_uses_prompt_and_completion_tokens() -> None:
    response = SimpleNamespace(
        usage=SimpleNamespace(prompt_tokens=12, completion_tokens=8, total_tokens=20)
    )

    usage = extract_openai_usage(response)

    assert usage.input_tokens == 12
    assert usage.output_tokens == 8
    assert usage.total_tokens == 20


def test_extract_openai_usage_returns_unavailable_without_usage() -> None:
    usage = extract_openai_usage(SimpleNamespace())

    assert usage.input_tokens is None
    assert usage.output_tokens is None
    assert usage.total_tokens is None


def test_extract_openai_content_reads_string_message_content() -> None:
    response = SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content=" final answer "))]
    )

    content = extract_openai_content(response)

    assert content == "final answer"


def test_extract_openai_content_reads_text_parts() -> None:
    response = {
        "choices": [
            {
                "message": {
                    "content": [
                        {"type": "text", "text": "part one"},
                        {"type": "text", "text": " and part two"},
                    ]
                }
            }
        ]
    }

    content = extract_openai_content(response)

    assert content == "part one and part two"


def test_extract_openai_content_reports_empty_response_details() -> None:
    response = {
        "choices": [
            {
                "finish_reason": "length",
                "message": {"content": None, "refusal": "policy"},
            }
        ]
    }

    with pytest.raises(ValueError, match="without message content") as error:
        extract_openai_content(response)

    message = str(error.value)
    assert "finish_reason='length'" in message
    assert "refusal='policy'" in message
    assert 'response={"choices"' in message


def test_model_retries_empty_openai_response(monkeypatch) -> None:
    responses = [
        {
            "choices": [
                {
                    "finish_reason": "stop",
                    "message": {"content": "", "refusal": None},
                }
            ],
            "usage": {"prompt_tokens": 10, "completion_tokens": 1, "total_tokens": 11},
        },
        {
            "choices": [{"message": {"content": "final answer"}}],
            "usage": {"prompt_tokens": 6, "completion_tokens": 2, "total_tokens": 8},
        },
    ]
    seen = install_fake_openai(monkeypatch, responses)
    recorded_usage: list[int | None] = []
    monkeypatch.setattr(
        "ark.models.record_response_usage",
        lambda usage: recorded_usage.append(usage.total_tokens),
    )

    response = build_openai_context().model.call("workspace prompt", "history")

    assert response.content == "final answer"
    assert seen["calls"] == 2
    assert recorded_usage == [11, 8]


def test_model_stops_after_second_empty_openai_response(monkeypatch) -> None:
    empty_response = {
        "choices": [
            {
                "finish_reason": "stop",
                "message": {"content": "", "refusal": None},
            }
        ],
        "usage": {"prompt_tokens": 10, "completion_tokens": 1, "total_tokens": 11},
    }
    seen = install_fake_openai(monkeypatch, [empty_response, empty_response])
    recorded_usage: list[int | None] = []
    monkeypatch.setattr(
        "ark.models.record_response_usage",
        lambda usage: recorded_usage.append(usage.total_tokens),
    )

    with pytest.raises(EmptyModelResponseError, match="without message content"):
        build_openai_context().model.call("workspace prompt", "history")

    assert seen["calls"] == 2
    assert recorded_usage == [11, 11]


def test_model_does_not_retry_openai_refusal(monkeypatch) -> None:
    refusal_response = {
        "choices": [
            {
                "finish_reason": "stop",
                "message": {"content": "", "refusal": "policy"},
            }
        ],
        "usage": {"prompt_tokens": 10, "completion_tokens": 1, "total_tokens": 11},
    }
    seen = install_fake_openai(monkeypatch, [refusal_response])

    with pytest.raises(ValueError, match="refusal='policy'") as error:
        build_openai_context().model.call("workspace prompt", "history")

    assert not isinstance(error.value, EmptyModelResponseError)
    assert seen["calls"] == 1


def test_model_uses_openai_client_timeout(monkeypatch) -> None:
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    context = Context(
        model=Model(
            name="local-model",
            system_prompt="system prompt",
            timeout_seconds=30,
            base_url="http://localhost:8000/v1",
        ),
        user_prompt="user prompt",
        workspace_path=SimpleNamespace(),
    )
    seen: dict[str, object] = {}

    class FakeOpenAI:
        def __init__(self, **kwargs: object) -> None:
            seen["client"] = kwargs
            self.chat = SimpleNamespace(completions=SimpleNamespace(create=self.create_completion))

        def create_completion(self, **kwargs: object) -> dict[str, object]:
            seen["completion"] = kwargs
            return {"choices": [{"message": {"content": " final answer "}}]}

    monkeypatch.setitem(sys.modules, "openai", SimpleNamespace(OpenAI=FakeOpenAI))

    response = context.model.call("workspace prompt", "history")

    assert response.content == "final answer"
    assert seen["client"] == {
        "api_key": "ark",
        "base_url": "http://localhost:8000/v1",
        "timeout": 30,
        "max_retries": 0,
    }
    assert seen["completion"] == {
        "model": "local-model",
        "messages": [
            {"role": "system", "content": "system prompt"},
            {"role": "user", "content": "User task:\nworkspace prompt\n\nAgent history:\nhistory"},
        ],
    }


class FakeAPIStatusError(Exception):
    def __init__(self, message: str, status_code: int) -> None:
        super().__init__(message)
        self.status_code = status_code


class APITimeoutError(Exception):
    pass


class APIConnectionError(Exception):
    pass


def test_model_retries_503_once_and_succeeds_without_switching(monkeypatch, capsys) -> None:
    attempts: list[str] = []
    sleeps: list[float] = []
    outcomes: list[object] = [
        FakeAPIStatusError("Service unavailable", status_code=503),
        {"choices": [{"message": {"content": "recovered"}}]},
    ]

    class FakeOpenAI:
        def __init__(self, **_kwargs: object) -> None:
            self.chat = SimpleNamespace(completions=SimpleNamespace(create=self.create_completion))

        def create_completion(self, **kwargs: object) -> dict[str, object]:
            attempts.append(str(kwargs["model"]))
            outcome = outcomes.pop(0)
            if isinstance(outcome, Exception):
                raise outcome
            return outcome

    monkeypatch.setitem(sys.modules, "openai", SimpleNamespace(OpenAI=FakeOpenAI))
    monkeypatch.setattr("ark.models.time.sleep", lambda seconds: sleeps.append(seconds))

    model = Model(
        name="gemini-3.5-flash",
        system_prompt="system",
        timeout_seconds=30,
        fallback_models=("gemini-3.5-flash-lite",),
        retry_backoff_seconds=3.0,
    )

    response = model.call("prompt", "history")

    assert response.content == "recovered"
    assert attempts == ["gemini-3.5-flash", "gemini-3.5-flash"]
    assert sleeps == [3.0]
    assert model.active_model == "gemini-3.5-flash"
    stdout = capsys.readouterr().out
    assert "[Retry] Model 'gemini-3.5-flash' failed (503). Retrying in 3s..." in stdout
    trace_content = traces.LOG_PATH.read_text(encoding="utf-8")
    assert "[model_retry]" in trace_content
    assert "reason: 503" in trace_content
    assert "[model_fallback]" not in trace_content


def test_model_falls_back_after_persistent_503_and_keeps_active_model(monkeypatch, capsys) -> None:
    attempts: list[str] = []
    sleeps: list[float] = []
    outcomes: list[object] = [
        FakeAPIStatusError("503 high demand", status_code=503),
        FakeAPIStatusError("503 still overloaded", status_code=503),
        {"choices": [{"message": {"content": "first from fallback"}}]},
        {"choices": [{"message": {"content": "second from fallback"}}]},
    ]

    class FakeOpenAI:
        def __init__(self, **_kwargs: object) -> None:
            self.chat = SimpleNamespace(completions=SimpleNamespace(create=self.create_completion))

        def create_completion(self, **kwargs: object) -> dict[str, object]:
            attempts.append(str(kwargs["model"]))
            outcome = outcomes.pop(0)
            if isinstance(outcome, Exception):
                raise outcome
            return outcome

    monkeypatch.setitem(sys.modules, "openai", SimpleNamespace(OpenAI=FakeOpenAI))
    monkeypatch.setattr("ark.models.time.sleep", lambda seconds: sleeps.append(seconds))

    model = Model(
        name="gemini-3.5-flash",
        system_prompt="system",
        timeout_seconds=30,
        fallback_models=("gemini-3.5-flash-lite", "gemini-3.1-flash-lite"),
        retry_backoff_seconds=3.0,
    )
    traces.trace_model_init(model.name, model.fallback_models, model.auto_discover_fallback)

    first = model.call("prompt 1", "history 1")
    second = model.call("prompt 2", "history 2")
    traces.trace_run_summary(1.5, ["read_file", "finish"], "success")

    assert first.content == "first from fallback"
    assert second.content == "second from fallback"
    assert attempts == [
        "gemini-3.5-flash",
        "gemini-3.5-flash",
        "gemini-3.5-flash-lite",
        "gemini-3.5-flash-lite",
    ]
    assert sleeps == [3.0]
    assert model.active_model == "gemini-3.5-flash-lite"

    stdout = capsys.readouterr().out
    assert (
        "[Fallback] Model 'gemini-3.5-flash' failed (503). "
        "Switching to 'gemini-3.5-flash-lite'."
    ) in stdout

    trace_content = traces.LOG_PATH.read_text(encoding="utf-8")
    assert "[model]\ninitial_model: gemini-3.5-flash" in trace_content
    assert "[model_fallback]" in trace_content
    assert "from_model: gemini-3.5-flash" in trace_content
    assert "to_model: gemini-3.5-flash-lite" in trace_content
    assert "reason: 503" in trace_content
    assert "source: configured" in trace_content
    assert "initial_model: gemini-3.5-flash" in trace_content
    assert "final_model: gemini-3.5-flash-lite" in trace_content
    assert "fallback_count: 1" in trace_content


def test_model_switches_immediately_on_404_without_retry(monkeypatch, capsys) -> None:
    attempts: list[str] = []
    sleeps: list[float] = []
    outcomes: list[object] = [
        FakeAPIStatusError("Model not found", status_code=404),
        {"choices": [{"message": {"content": "ok from backup"}}]},
    ]

    class FakeOpenAI:
        def __init__(self, **_kwargs: object) -> None:
            self.chat = SimpleNamespace(completions=SimpleNamespace(create=self.create_completion))

        def create_completion(self, **kwargs: object) -> dict[str, object]:
            attempts.append(str(kwargs["model"]))
            outcome = outcomes.pop(0)
            if isinstance(outcome, Exception):
                raise outcome
            return outcome

    monkeypatch.setitem(sys.modules, "openai", SimpleNamespace(OpenAI=FakeOpenAI))
    monkeypatch.setattr("ark.models.time.sleep", lambda seconds: sleeps.append(seconds))

    model = Model(
        name="gemini-3.5-flash",
        system_prompt="system",
        timeout_seconds=30,
        fallback_models=("gemini-3.5-flash-lite",),
    )

    response = model.call("prompt", "history")

    assert response.content == "ok from backup"
    assert attempts == ["gemini-3.5-flash", "gemini-3.5-flash-lite"]
    assert sleeps == []
    assert "[Fallback] Model 'gemini-3.5-flash' failed (404). Switching to 'gemini-3.5-flash-lite'." in capsys.readouterr().out


@pytest.mark.parametrize(
    ("exc_factory", "expected_code"),
    [
        (lambda: FakeAPIStatusError("Rate limit", status_code=429), "429"),
        (lambda: FakeAPIStatusError("Server error", status_code=500), "500"),
        (lambda: APITimeoutError("timed out"), "APITimeoutError"),
        (lambda: APIConnectionError("connection dropped"), "APIConnectionError"),
    ],
)
def test_model_handles_all_transient_errors_with_retry_and_fallback(
    monkeypatch,
    exc_factory,
    expected_code: str,
) -> None:
    attempts: list[str] = []
    sleeps: list[float] = []
    outcomes: list[object] = [
        exc_factory(),
        exc_factory(),
        {"choices": [{"message": {"content": "fallback ok"}}]},
    ]

    class FakeOpenAI:
        def __init__(self, **_kwargs: object) -> None:
            self.chat = SimpleNamespace(completions=SimpleNamespace(create=self.create_completion))

        def create_completion(self, **kwargs: object) -> dict[str, object]:
            attempts.append(str(kwargs["model"]))
            outcome = outcomes.pop(0)
            if isinstance(outcome, Exception):
                raise outcome
            return outcome

    monkeypatch.setitem(sys.modules, "openai", SimpleNamespace(OpenAI=FakeOpenAI))
    monkeypatch.setattr("ark.models.time.sleep", lambda seconds: sleeps.append(seconds))

    model = Model(
        name="primary-model",
        system_prompt="system",
        timeout_seconds=30,
        fallback_models=("backup-model",),
    )

    response = model.call("prompt", "history")

    assert response.content == "fallback ok"
    assert attempts == ["primary-model", "primary-model", "backup-model"]
    assert sleeps == [3.0]
    trace_content = traces.LOG_PATH.read_text(encoding="utf-8")
    assert f"reason: {expected_code}" in trace_content


def test_model_does_not_retry_or_fallback_on_auth_error(monkeypatch) -> None:
    attempts: list[str] = []
    sleeps: list[float] = []

    class FakeOpenAI:
        def __init__(self, **_kwargs: object) -> None:
            self.chat = SimpleNamespace(completions=SimpleNamespace(create=self.create_completion))

        def create_completion(self, **kwargs: object) -> dict[str, object]:
            attempts.append(str(kwargs["model"]))
            raise FakeAPIStatusError("Invalid API key", status_code=401)

    monkeypatch.setitem(sys.modules, "openai", SimpleNamespace(OpenAI=FakeOpenAI))
    monkeypatch.setattr("ark.models.time.sleep", lambda seconds: sleeps.append(seconds))

    model = Model(
        name="gemini-3.5-flash",
        system_prompt="system",
        timeout_seconds=30,
        fallback_models=("gemini-3.5-flash-lite",),
    )

    with pytest.raises(RuntimeError, match="Invalid API key"):
        model.call("prompt", "history")

    assert attempts == ["gemini-3.5-flash"]
    assert sleeps == []


def test_model_auto_discovers_compatible_fallback_via_openai_sdk(monkeypatch, capsys) -> None:
    attempts: list[str] = []
    list_calls = 0

    class FakeOpenAI:
        def __init__(self, **_kwargs: object) -> None:
            self.chat = SimpleNamespace(completions=SimpleNamespace(create=self.create_completion))
            self.models = SimpleNamespace(list=self.list_models)

        def list_models(self) -> SimpleNamespace:
            nonlocal list_calls
            list_calls += 1
            return SimpleNamespace(
                data=[
                    SimpleNamespace(id="models/text-embedding-004"),
                    SimpleNamespace(id="models/imagen-3.0-generate"),
                    SimpleNamespace(id="models/veo-2.0"),
                    SimpleNamespace(id="models/gemini-2.5-flash-tts"),
                    SimpleNamespace(id="models/gemini-2.5-flash-native-audio"),
                    SimpleNamespace(id="models/gemini-2.0-flash-live"),
                    SimpleNamespace(id="models/gemini-pro-vision"),
                    SimpleNamespace(id="models/aqa"),
                    SimpleNamespace(id="models/bisheng-chat"),
                    SimpleNamespace(id="models/gemini-3.5-flash"),
                    SimpleNamespace(id="models/gemini-2.5-pro"),
                    SimpleNamespace(id="models/gemini-2.5-flash"),
                ]
            )

        def create_completion(self, **kwargs: object) -> dict[str, object]:
            model_name = str(kwargs["model"])
            attempts.append(model_name)
            if model_name in {"gemini-3.5-flash", "gemini-3.5-flash-lite"}:
                raise FakeAPIStatusError("unavailable", status_code=404)
            return {"choices": [{"message": {"content": f"ok from {model_name}"}}]}

    monkeypatch.setitem(sys.modules, "openai", SimpleNamespace(OpenAI=FakeOpenAI))

    model = Model(
        name="gemini-3.5-flash",
        system_prompt="system",
        timeout_seconds=30,
        base_url="https://generativelanguage.googleapis.com/v1beta/openai/",
        fallback_models=("gemini-3.5-flash-lite",),
        auto_discover_fallback=True,
    )

    response = model.call("prompt", "history")
    second = model.call("prompt 2", "history 2")

    assert response.content == "ok from gemini-2.5-flash"
    assert second.content == "ok from gemini-2.5-flash"
    assert list_calls == 1
    assert attempts == [
        "gemini-3.5-flash",
        "gemini-3.5-flash-lite",
        "gemini-2.5-flash",
        "gemini-2.5-flash",
    ]
    assert model.active_model == "gemini-2.5-flash"
    trace_content = traces.LOG_PATH.read_text(encoding="utf-8")
    assert "to_model: gemini-2.5-flash" in trace_content
    assert "source: auto_discovered" in trace_content
    stdout = capsys.readouterr().out
    assert "Switching to 'gemini-2.5-flash'" in stdout


def test_model_skips_auto_discovery_when_disabled(monkeypatch) -> None:
    list_calls = 0

    class FakeOpenAI:
        def __init__(self, **_kwargs: object) -> None:
            self.chat = SimpleNamespace(completions=SimpleNamespace(create=self.create_completion))
            self.models = SimpleNamespace(list=self.list_models)

        def list_models(self) -> SimpleNamespace:
            nonlocal list_calls
            list_calls += 1
            return SimpleNamespace(data=[SimpleNamespace(id="gemini-2.5-flash")])

        def create_completion(self, **_kwargs: object) -> dict[str, object]:
            raise FakeAPIStatusError("not found", status_code=404)

    monkeypatch.setitem(sys.modules, "openai", SimpleNamespace(OpenAI=FakeOpenAI))

    model = Model(
        name="gemini-3.5-flash",
        system_prompt="system",
        timeout_seconds=30,
        fallback_models=(),
        auto_discover_fallback=False,
    )

    with pytest.raises(RuntimeError, match="not found"):
        model.call("prompt", "history")

    assert list_calls == 0


def test_filter_compatible_models_prioritizes_gemini_flash_and_excludes_non_chat() -> None:
    raw_ids = [
        "models/gemini-embedding-001",
        "models/imagen-4.0",
        "models/veo-3.0",
        "models/gemini-2.5-flash-tts",
        "models/gemini-2.5-audio-preview",
        "models/gemini-2.0-flash-live-001",
        "models/gemini-1.0-pro-vision",
        "models/aqa",
        "models/bisheng-v1",
        "models/gemini-3.5-flash",
        "models/gemini-2.5-pro",
        "models/gemini-2.5-flash-preview",
        "models/gemini-2.5-flash",
        "models/learnlm-2.0-flash",
    ]

    filtered = filter_compatible_models(
        raw_ids,
        excluded_models=("gemini-3.5-flash",),
        gemini_only=True,
    )

    assert filtered == [
        "gemini-2.5-flash",
        "gemini-2.5-flash-preview",
        "gemini-2.5-pro",
    ]
