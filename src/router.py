"""Lab 8 fallback chain adapted to Blue Whale's model gateway."""

from __future__ import annotations

import hashlib
import json
import os
import time

from collections import OrderedDict
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
from statistics import median
from threading import RLock

from src.llm import complete_tools, ProviderUnavailable
from src.privacy import append_log


CHAINS = {
    "chat": [
        os.environ.get(
            "BLUE_WHALE_ROUTER_PRIMARY",
            "baidu/ernie-5.5-flash-preview:free",
        ),
        os.environ.get(
            "BLUE_WHALE_ROUTER_FALLBACK",
            "nvidia/nemotron-3.5-super-vl:free",
        ),
    ],
}

TIMEOUT_S = 30
CACHE_TTL_S = 300
CACHE_MAX = 128

SORRY = (
    "Blue Whale cannot reach its models right now. "
    "Please try again later."
)

CACHE = OrderedDict()
_LOCK = RLock()
_clock = time.monotonic

LOG = Path(
    os.environ.get(
        "BLUE_WHALE_ROUTER_LOG",
        "logs/router.jsonl",
    )
)


def one_call(messages, tools, **kwargs):
    return complete_tools(
        messages,
        tools,
        include_usage=True,
        **kwargs,
    )


def temporary(error):
    if isinstance(error, ProviderUnavailable):
        return error.retryable

    return (
        isinstance(error, (TimeoutError, ConnectionError))
        or getattr(error, "status_code", None)
        in (408, 429, 500, 502, 503, 504)
    )


def validate_chain(job):
    chain = tuple(CHAINS[job])

    if len(chain) != 2:
        raise ValueError("Exactly two models are required.")

    if any(
        "/" not in model or not model.endswith(":free")
        for model in chain
    ):
        raise ValueError("Router requires explicit free models.")

    families = {
        model.split("/", 1)[0].lower()
        for model in chain
    }

    if len(families) != 2:
        raise ValueError("Use two different model families.")

    return chain


def cost(answer):
    return (answer.get("usage") or {}).get("cost_usd")


def note(job, outcome, answer=None, **fields):
    append_log(LOG, {
        "ts": datetime.now(timezone.utc).isoformat(),
        "job": job,
        "outcome": outcome,
        **fields,
    })

    return answer


def cache_key(job, chain, messages):
    raw = json.dumps(
        [job, chain, TIMEOUT_S, messages],
        sort_keys=True,
        ensure_ascii=False,
    )

    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def cached(key):
    now = _clock()

    with _LOCK:
        for old_key, (created, _) in list(CACHE.items()):
            if now - created >= CACHE_TTL_S:
                CACHE.pop(old_key)

        saved = CACHE.get(key)

        if saved is None:
            return None

        CACHE.move_to_end(key)

        return deepcopy(saved[1])


def remember(key, answer):
    with _LOCK:
        CACHE[key] = (_clock(), deepcopy(answer))
        CACHE.move_to_end(key)

        while len(CACHE) > CACHE_MAX:
            CACHE.popitem(last=False)


def complete(
    messages,
    tools=None,
    job="chat",
    call=None,
    *,
    cache_public=False,
    model_affinity=None,
):
    """Route one model request. Private caching is disabled."""

    chain = validate_chain(job)
    call = one_call if call is None else call

    if model_affinity is not None and model_affinity not in chain:
        raise ValueError("Model affinity must belong to the configured chain.")

    tools = tools or []

    can_cache = (
        cache_public
        and model_affinity is None
        and CACHE_TTL_S > 0
        and not tools
        and len(messages) == 1
        and messages[0].get("role") == "user"
        and isinstance(messages[0].get("content"), str)
    )

    key = None

    if can_cache:
        key = cache_key(job, chain, messages)

        saved = cached(key)

        if saved is not None:
            return note(
                job,
                "cache",
                saved,
                saved_usd=cost(saved),
            )

    for place, model in enumerate(chain, start=1):
        if model_affinity is not None and model != model_affinity:
            continue

        started = time.perf_counter()

        try:
            answer = call(
                messages,
                tools,
                timeout=TIMEOUT_S,
                model=model,
            )

        except Exception as error:
            if not temporary(error):
                note(
                    job,
                    "rejected",
                    model=model,
                    place=place,
                )
                raise

            note(
                job,
                "failed",
                model=model,
                place=place,
                why=type(error).__name__,
            )

            continue

        if not isinstance(answer, dict):
            raise ValueError("Invalid model response.")

        answer = dict(answer)
        answer["_router_model"] = model

        if answer.get("degraded"):
            return note(
                job,
                "exhausted",
                {"content": SORRY, "tool_calls": [], "degraded": True},
            )

        if (
            key is not None
            and not answer.get("tool_calls")
            and not answer.get("degraded")
            and isinstance(answer.get("content"), str)
            and answer["content"].strip()
        ):
            answer = {
                name: answer[name]
                for name in (
                    "content", "tool_calls", "usage", "_router_model"
                )
                if name in answer
            }

            remember(key, answer)

        return note(
            job,
            "ok",
            answer,
            model=model,
            place=place,
            cost_usd=cost(answer),
            ms=int(
                (time.perf_counter() - started) * 1000
            ),
        )

    return note(
        job,
        "exhausted",
        {
            "content": SORRY,
            "tool_calls": [],
            "degraded": True,
        },
    )


def summary(path=None):
    path = Path(path or LOG)

    rows = [
        json.loads(line)
        for line in path.read_text(
            encoding="utf-8"
        ).splitlines()
        if line.strip()
    ] if path.exists() else []

    def count(outcome):
        return sum(r["outcome"] == outcome for r in rows)

    ok = [
        r for r in rows
        if r["outcome"] == "ok"
    ]

    hits = [
        r for r in rows
        if r["outcome"] == "cache"
    ]

    def known_total(records, field):
        values = [r.get(field) for r in records]

        if any(v is None for v in values):
            return None

        return round(sum(values), 6)

    return {
        "requests": (
            count("ok") + count("cache")
            + count("exhausted") + count("rejected")
        ),
        "answered_by_first_model": sum(
            r["place"] == 1 for r in ok
        ),
        "answered_by_a_fallback": sum(
            r["place"] > 1 for r in ok
        ),
        "answered_from_cache": count("cache"),
        "sorry_message": count("exhausted"),
        "failed_attempts": count("failed"),
        "rejected_requests": count("rejected"),
        "median_ms": median(
            r["ms"] for r in ok
        ) if ok else None,
        "spent_usd": known_total(ok, "cost_usd"),
        "saved_by_cache_usd": known_total(
            hits, "saved_usd"
        ),
        "failed_attempt_costs_unknown": count("failed"),
    }


if __name__ == "__main__":
    for name, value in summary().items():
        print(f"{name:<32} {value}")
