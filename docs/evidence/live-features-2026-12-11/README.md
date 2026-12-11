# Live feature and router evidence — December 11, 2026

All runs in this folder were performed at main commit `07ea8ddf38ae50f61b8f6143e9b204c99a4d5b97`.
The selected free chain was a runtime override during measurement; this PR sets the same chain as the default. The free-only policy is unchanged.

| Evidence | Result |
|---|---|
| [Live RAG](features/177-live-rag.json) | Answered with two source references |
| [Function calling](features/178a-live-function-calling.json) | One successful grounded-answer tool call using an injected real paid gateway |
| [MCP](features/178b-live-mcp.json) | Four tools discovered and live grounded answer over local stdio |
| [HTTP SSE](features/179-live-http-streaming.json) | 155 token events, one tool event, one done event; TTFT 4202 ms; latency 5779 ms |
| [Session memory](sessions/180a-live-session-memory.json) | Synthetic recall, bounded retention 1/2/2, isolation and deletion via in-process HTTP client |
| [Planner](sessions/180b-live-supervised-planner.json) | Real model proposal using injected paid gateway; operator confirmed; version 1; zero model calls during confirmation |
| [Initial free router failure](sessions/181a-live-free-router-cache.json) | ProviderUnavailable; exact provider cause not established |
| [Free router replacement](router/summary.json) | Five successful checks; free primary and fallback verified |
| [Before](router/before/report.json) and [after](router/after/report.json) | 7/10 vs 10/10, three simulated outages, three cache hits, seven real calls each |
| [Remote golden CI](https://github.com/anaBalukha/Blue_Whale/actions/runs/48681875571) | 7/10, successful indexing and artifact upload |

## Scope and limitations

These are execution demonstrations, not an accuracy benchmark. The final tool and streaming outputs may reformat citations or add prose; strict end-to-end grounding is not established. The planner demo used an injected gateway, not the default router. The router demo restricted tool exposure to the deterministic comparison tool. Fallback tool compatibility and third-party MCP host integration are not established. Primary outages in the comparison were simulated; provider responses were real. Model availability may change.

Recorded costs for these three batches: $0.00116541, $0.00068445 and $0 respectively. Costs cover logged requests only; unlogged attempts may be absent. Median public-help latency increased from 2079 to 3232.5 ms; no direct dollar saving was measured with free models.

The separate golden reports with judge scores remain local until the independent human assessment is recorded. The actual safety exercise and automatic natural-language recovery accuracy are not established by these demonstrations. No session bearer token or checkpoint action identifier is intentionally included.
