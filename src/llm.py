"""The only file that talks to a model.

Week 2 gave us complete(); Week 3 added complete_json(), which sends an image and asks
for a strict JSON schema back. Every call writes one usage line so cost and latency are
never a surprise. That line is the "log entry" half of the Evidence Rule for anything
that calls a model.

Week 4 changes to the Lab 3 version (everything else is unchanged):
  * complete_json(): `image` and `schema` are now optional, so text-only calls (grounded
    answers) use it too. Lab 3 code calls it as complete_json(prompt, image=..., schema=...)
    and keeps working.
  * embed(): new. Turns texts into unit-length vectors through the same client.
  * log_usage(): gains `kind` ("chat" or "embed"). Old calls still work.
  * BLUE_WHALE_OFFLINE=1 routes both calls through src/offline.py: no key, no network,
    no cost. Tests and the classroom demo use it. Real answers need the real model.

The client is built lazily: importing this module needs no key.
"""

import base64
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
from openai import (
    OpenAI,
    APIError,
    RateLimitError,
    APIConnectionError,
    APITimeoutError,
)

from . import offline
from .privacy import append_log
from .guard import fence_tool_messages

OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
LOG_PATH = Path(os.environ.get("BLUE_WHALE_USAGE_LOG", "logs/usage.jsonl"))
CHAT_MODEL = os.environ.get("BLUE_WHALE_MODEL", "google/gemini-3.8-flash")
EMBED_MODEL = os.environ.get("BLUE_WHALE_EMBED_MODEL", "openai/text-embedding-3-small")
OFFLINE = os.environ.get("BLUE_WHALE_OFFLINE") == "1"

# USD per million tokens (input, output). Verified on openrouter.ai, 13 October 2026.
# gemini-3.8-flash is on a 50% promotional price; the standard price is 1.50 / 7.50.
# verify live before you ship
PRICES = {
    "google/gemini-3.8-flash": (0.75, 3.75),
    "openai/text-embedding-3-small": (0.02, 0.0),
    offline.MODEL: (0.0, 0.0),
}

DEFAULT_TIMEOUT_SECONDS = 45
MAX_PROVIDER_RETRIES = 0


class ProviderUnavailable(RuntimeError):
    """Safe provider failure, distinct from a grounded refusal."""

    def __init__(self, message, *, retryable=False, status_code=None):
        super().__init__(message)
        self.retryable = retryable
        self.status_code = status_code


def provider_call(operation, **kwargs):
    try:
        return operation(**kwargs)

    except RateLimitError:
        raise ProviderUnavailable(
            "Model provider rate limit reached. Try again later.",
            retryable=True,
            status_code=429,
        ) from None

    except APITimeoutError:
        raise ProviderUnavailable(
            "Model provider request timed out.",
            retryable=True,
        ) from None

    except APIConnectionError:
        raise ProviderUnavailable(
            "Model provider connection unavailable.",
            retryable=True,
        ) from None

    except APIError as exc:
        status = getattr(exc, "status_code", None)

        raise ProviderUnavailable(
            "Model provider request failed.",
            retryable=status in (408, 429, 500, 502, 503, 504),
            status_code=status,
        ) from None


_client: OpenAI | None = None


def get_client() -> OpenAI:
    global _client
    if _client is None:
        key = os.environ.get("OPENROUTER_API_KEY")
        if not key:
            raise RuntimeError("OPENROUTER_API_KEY is not set; copy .env.example to .env")
        _client = OpenAI(
            base_url=OPENROUTER_BASE_URL,
            api_key=key,
            timeout=DEFAULT_TIMEOUT_SECONDS,
            max_retries=MAX_PROVIDER_RETRIES,
        )
    return _client


class _LazyClient:
    """Lets the on-screen code say client.chat... without building it at import."""

    def __getattr__(self, name):
        return getattr(get_client(), name)


client = _LazyClient()


def data_url(image: bytes) -> str:
    return "data:image/jpeg;base64," + base64.b64encode(image).decode("ascii")


def ms_since(t0: float) -> int:
    return int((time.perf_counter() - t0) * 1000)


def cost_usd(model: str, tokens_in: int, tokens_out: int) -> float | None:
    """Estimate cost only when the model price is known."""
    if model not in PRICES:
        return None

    price_in, price_out = PRICES[model]
    return round(
        (tokens_in * price_in + tokens_out * price_out) / 1_000_000,
        6,
    )


def log_usage(
    resp,
    latency_ms: int = 0,
    kind: str = "chat",
    *,
    requested_model: str | None = None,
    **extra,
) -> dict:
    usage = getattr(resp, "usage", None)

    tokens_in = getattr(usage, "prompt_tokens", None)
    tokens_out = getattr(usage, "completion_tokens", None)

    if kind == "embed" and tokens_in is not None and tokens_out is None:
        tokens_out = 0

    usage_available = tokens_in is not None and tokens_out is not None

    requested_model = requested_model or (
        EMBED_MODEL if kind == "embed" else CHAT_MODEL
    )

    model = getattr(resp, "model", None) or requested_model

    provider_extra = getattr(usage, "model_extra", None) or {}
    provider_cost = getattr(usage, "cost", None)

    if provider_cost is None:
        provider_cost = provider_extra.get("cost")

    if OFFLINE or model == offline.MODEL:
        cost = 0.0
        cost_source = "offline"

    elif provider_cost is not None:
        cost = float(provider_cost)
        cost_source = "provider"

    elif usage_available and model in PRICES:
        cost = cost_usd(model, tokens_in, tokens_out)
        cost_source = "estimate"

    else:
        cost = None
        cost_source = "unavailable"

    line = {
        "ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "kind": kind,
        "model": model,
        "requested_model": requested_model,
        "tokens_in": tokens_in,
        "tokens_out": tokens_out,
        "usage_available": usage_available,
        "cost_usd": cost,
        "cost_source": cost_source,
        "latency_ms": latency_ms,
    }
    line.update(extra)
    append_log(LOG_PATH, line)
    if os.environ.get("BLUE_WHALE_VERBOSE") == "1":
        print(json.dumps(line), file=sys.stderr)
    return line


def complete_json(prompt: str, image: bytes | None = None, schema: dict | None = None) -> dict:
    if OFFLINE:
        t0 = time.perf_counter()
        out, resp = offline.complete_json(prompt)
        log_usage(resp, latency_ms=ms_since(t0))
        return out
    content = [{"type": "text", "text": prompt}]
    if image is not None:
        content.append({"type": "image_url", "image_url": {"url": data_url(image)}})
    t0 = time.perf_counter()
    resp = provider_call(
        client.chat.completions.create,
        model=CHAT_MODEL,
        messages=[{"role": "user", "content": content}],
        response_format={"type": "json_schema",
                         "json_schema": {"name": "reply", "schema": schema or {}, "strict": True}},
        temperature=0,
    )
    log_usage(resp, latency_ms=ms_since(t0))
    return json.loads(resp.choices[0].message.content)


def embed(texts: list[str]) -> np.ndarray:
    if OFFLINE:
        return offline.embed(texts, log=log_usage)
    t0 = time.perf_counter()
    resp = provider_call(
        client.embeddings.create,
        model=EMBED_MODEL,
        input=texts,
    )
    log_usage(resp, latency_ms=ms_since(t0), kind="embed")
    v = np.array([d.embedding for d in resp.data], dtype=np.float32)
    return v / np.linalg.norm(v, axis=1, keepdims=True)   # unit length


def embed_model_name() -> str:
    """The model the index was (or will be) built with. Index and queries must match."""
    return offline.MODEL if OFFLINE else EMBED_MODEL


def complete_tools(
    messages: list[dict],
    tool_schemas: list[dict],
    *,
    model: str | None = None,
    timeout: float | None = None,
    response_format: dict | None = None,
    max_tokens: int | None = None,
    include_usage: bool = False,
) -> dict:
    """Ask the model for one response or a tool request.

    The model only requests tools. src.act decides whether they run.
    Every real model call is recorded through log_usage().
    """
    if OFFLINE:
        raise RuntimeError(
            "Offline tool calling needs an injected test model. "
            "Set BLUE_WHALE_OFFLINE=0 for a real model request."
        )

    started = time.perf_counter()
    kwargs = {
        "model": model or CHAT_MODEL,
        "messages": fence_tool_messages(messages),
        "temperature": 0,
    }

    if tool_schemas:
        kwargs["tools"] = tool_schemas
        kwargs["tool_choice"] = "auto"

    if timeout is not None:
        kwargs["timeout"] = timeout

    if response_format is not None:
        kwargs["response_format"] = response_format

    if max_tokens is not None:
        kwargs["max_tokens"] = max_tokens

    response = provider_call(
        get_client().chat.completions.create,
        **kwargs,
    )
    usage_record = log_usage(
        response,
        latency_ms=ms_since(started),
        kind="chat",
        requested_model=kwargs["model"],
    )

    message = response.choices[0].message
    calls = [
        {
            "id": call.id,
            "name": call.function.name,
            "arguments": call.function.arguments or "{}",
        }
        for call in (message.tool_calls or [])
    ]

    extra = getattr(message, "model_extra", None) or {}

    result = {
        "content": message.content,
        "tool_calls": calls,
        "reasoning_details": extra.get("reasoning_details"),
    }

    if include_usage:
        result["usage"] = usage_record

    return result



class Stream:
    """One streamed model turn, including fragmented tool calls."""

    def __init__(self, messages, tools=None):
        self.messages = messages
        self.tools = tools or []
        self.text = ""
        self.tool_calls = []
        self.reasoning_details = []
        self.ttft_ms = None
        self.usage = None
        self.metrics = {}
        self.started = False
        self.finish_reason = None
        self.model = offline.MODEL if OFFLINE else CHAT_MODEL

    def _chunks(self):
        from types import SimpleNamespace

        if OFFLINE:
            for text in (
                "Offline simulation only. ",
                "No real model was called.",
            ):
                yield SimpleNamespace(
                    content=text,
                    tool_calls=[],
                ), None, {}

            self.finish_reason = "stop"
            return

        kwargs = {
            "model": CHAT_MODEL,
            "messages": fence_tool_messages(self.messages),
            "stream": True,
            "stream_options": {"include_usage": True},
            "temperature": 0,
        }

        if self.tools:
            kwargs["tools"] = self.tools
            kwargs["tool_choice"] = "auto"

        response = provider_call(
            client.chat.completions.create,
            **kwargs,
        )

        try:
            for chunk in response:
                self.model = getattr(
                    chunk, "model", None
                ) or self.model

                choice = chunk.choices[0] if chunk.choices else None

                if choice is not None:
                    reason = getattr(choice, "finish_reason", None)
                    if reason is not None:
                        self.finish_reason = reason

                delta = choice.delta if choice is not None else None

                extra = (
                    getattr(delta, "model_extra", None) or {}
                    if delta is not None else {}
                )

                yield delta, getattr(chunk, "usage", None), extra
        finally:
            response.close()

    def __iter__(self):
        from types import SimpleNamespace

        if self.started:
            raise RuntimeError("A model stream can only be consumed once.")

        self.started = True
        started = time.perf_counter()
        parts = {}
        completed = False
        chunks = self._chunks()

        try:
            for delta, usage, extra in chunks:
                if usage is not None:
                    self.usage = usage

                if delta is None:
                    continue

                details = extra.get("reasoning_details")

                if details:
                    if not isinstance(details, list):
                        raise ValueError(
                            "Unexpected reasoning metadata format."
                        )
                    self.reasoning_details.extend(details)

                for call in getattr(delta, "tool_calls", None) or []:
                    part = parts.setdefault(call.index, {
                        "id": "",
                        "name": "",
                        "arguments": "",
                    })

                    if call.id:
                        part["id"] = call.id

                    if call.function:
                        if call.function.name:
                            part["name"] = call.function.name

                        part["arguments"] += (
                            call.function.arguments or ""
                        )

                text = getattr(delta, "content", None)

                if text:
                    if self.ttft_ms is None:
                        self.ttft_ms = ms_since(started)

                    self.text += text
                    yield text

            if self.finish_reason not in {"stop", "tool_calls"}:
                raise RuntimeError(
                    "The model stream did not finish normally."
                )

            if parts and self.finish_reason != "tool_calls":
                raise RuntimeError(
                    "Unexpected incomplete tool request."
                )

            if self.finish_reason == "tool_calls" and not parts:
                raise RuntimeError("Missing streamed tool requests.")

            calls = [parts[i] for i in sorted(parts)]

            if any(not c["id"] or not c["name"] for c in calls):
                raise RuntimeError("Incomplete streamed tool request.")

            if len({c["id"] for c in calls}) != len(calls):
                raise RuntimeError("Duplicate tool request identifiers.")

            self.tool_calls = calls
            completed = True

        finally:
            chunks.close()

            tokens_in = getattr(
                self.usage, "prompt_tokens", None
            )

            tokens_out = getattr(
                self.usage, "completion_tokens", None
            )

            usage_available = (
                tokens_in is not None and tokens_out is not None
            )

            provider_extra = (
                getattr(self.usage, "model_extra", None) or {}
            )

            provider_cost = getattr(
                self.usage, "cost", None
            )

            if provider_cost is None:
                provider_cost = provider_extra.get("cost")

            if OFFLINE:
                cost = 0.0
                cost_source = "offline"

            elif provider_cost is not None:
                cost = float(provider_cost)
                cost_source = "provider"

            elif usage_available and self.model in PRICES:
                cost = cost_usd(
                    self.model, tokens_in, tokens_out
                )
                cost_source = "estimate"

            else:
                cost = None
                cost_source = "unavailable"

            self.metrics = log_usage(
                SimpleNamespace(
                    model=self.model,
                    usage=self.usage,
                ),
                latency_ms=ms_since(started),
                kind="stream",
                ttft_ms=self.ttft_ms,
                completed=completed,
                mode="offline" if OFFLINE else "live",
                usage_available=usage_available,
                tokens_in=tokens_in,
                tokens_out=tokens_out,
                cost_usd=cost,
                cost_source=cost_source,
            )


def stream(messages, tools=None):
    return Stream(messages, tools)
