# Blue Whale - Lab 8 Fallback Plan

## 1. Protected model call

Protect non-streaming tool conversations, the dedicated
checkpoint planner and fixed public-help requests.
These features use complete() in src/router.py.

Preserve existing tool validation and execution budgets.

The independent judge, embeddings, grounded generation,
multimodal extraction and streaming remain outside
the current router integration scope.

Preserve model affinity after tool interaction begins.
The agreed architecture is recorded in Decision 004.

## 2. Fallback chain

Initial candidate models:

- baidu/ernie-5.5-flash-preview:free
- nvidia/nemotron-3.5-super-vl:free

Models must be configurable and from different families.

Current verified candidate chain (December 11, 2026):

- nvidia/nemotron-3.5-super-vl:free
- meta/muse-ember-1.1:free

Both models returned real public-help responses. The primary
was also exercised with a bounded deterministic drift tool.
The fallback was exercised with simulated primary outages;
full fallback tool compatibility is not established.

Do not silently fall back to paid models.

## 3. Request limits

Maximum two provider attempts per router invocation.

Timeout: 30 seconds per attempt.

SDK automatic retries remain disabled.

Only temporary provider failures trigger fallback:
connection failures, timeouts, rate limits and
appropriate server errors.

Invalid requests, authentication failures and
permission errors must not trigger fallback.

## 4. Cache policy

Use a bounded in-memory cache with a 300-second TTL
and a maximum of 128 entries.

Caching is disabled by default.

Only explicitly approved public requests without
tools or private conversation state may be cached.

Do not cache tool requests, failed responses,
degraded responses or private user conversations.

Cache keys must include the relevant request and
model configuration.

Expired cache entries must not be reused.

Router telemetry must not contain raw prompts,
credentials, private identifiers or tool arguments.

Router logs must follow the existing retention and
operator deletion policy.

## 5. Degraded response

Blue Whale cannot reach its models right now.
Please try again later.

A degraded response must not be treated as a
successful grounded answer.

## Verification plan

- Primary model unavailable: fallback succeeds.
- Both models unavailable: degraded response.
- Invalid request: no fallback.
- Repeated approved public request: cache hit.
- Private request: no cache.
- Tool-enabled request: no cache.
- Expired entry: fresh model call.
- Failed response: no cache.
- Existing product regression suite remains green.

Live public-help routing, caching, fallback and a bounded primary
tool conversation were demonstrated. See [live evidence](evidence/live-features-2026-12-11/README.md).
Availability is a point-in-time observation, not a guarantee.

No live requests are required for the offline tests.
