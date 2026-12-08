# Blue Whale streaming response events

Streaming transport specification.

Source: docs/streaming-interface.md.

## SSE events

- token: text fragment.
- tool: sanitized execution outcome.
- done: completion status, token totals, latency and cost information.

Failures return a safe status rather than exposing exception details.
