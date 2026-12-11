# Blue Whale - Before and After the Router

Status: live public-help measurement completed December 11, 2026.

## Configuration

Protected features:
- Supervised tool conversation in src/act.py.
- Public product help in src/public_help.py.
- Dedicated checkpoint planner in src/planner.py.

The recorded before/after experiment measures only
the fixed public-help workload, not planner performance.

Primary: nvidia/nemotron-3.5-super-vl:free
Fallback: meta/muse-ember-1.1:free

SDK timeout: 30 seconds per attempt.
Cache lifetime: 300 seconds.
Cache capacity: 128 entries.

## Questions

1. Blue Whale overview.
2. Conversation drift.
3. Recovery.
4. Explicit user changes.
5. Conversation state.
6. Instruction priority.
7. Terminal-first MVP interface.
8. Overview (repeat).
9. Drift (repeat).
10. Recovery (repeat).

Exact prompts: src/public_help.py.
Request order: evals/measure.py.

Requests 4, 5 and 6 simulate a primary-model outage.
These are deliberate simulations, not observed provider failures.

## Results

| Metric | Before | After |
|---|---|---|
| Requests | 10 | 10 |
| Answered requests | 7 | 10 |
| Errors the user saw | 3 | 0 |
| Provider attempts | 7 | 7 |
| Successful provider calls | 7 | 7 |
| Answered by fallback | N/A | 3 |
| Answered from cache | N/A | 3 |
| Sorry sentences | 0 | 0 |
| Median milliseconds | 2079 | 3232.5 |
| Dollars spent (recorded) | 0 | 0 |

## Raw router evidence

- [Before report](evidence/live-features-2026-12-11/router/before/report.json)
- [After report](evidence/live-features-2026-12-11/router/after/report.json)
- [Router events](evidence/live-features-2026-12-11/router/after/router.jsonl)
- [Cache demonstration](evidence/live-features-2026-12-11/router/181e-primary-cache.json)
- [Fallback demonstration](evidence/live-features-2026-12-11/router/181f-real-fallback.json)

## Observations

Availability improved from 70% to 100% under three simulated
primary outages. Three repeats used the public cache. Both workloads
made seven actual provider calls; no dollar savings were observed
with the free models. Median latency increased by about 55.5%;
the baseline includes three immediately simulated failures.
These measurements do not establish a production SLA.

## Limitations

The outage drill simulates temporary failures.

The public cache is process-local and only used for
explicitly approved fixed public-help requests.

Private conversations and tool-enabled requests are
not cached.

The fallback answered public help with real provider responses.
Full fallback tool compatibility remains unverified.

## Controlled offline measurement

Date: December 8, 2026, Tbilisi time.

Integration base: main at 4597e93.
Preferred router source: fc12b27.

The actual measurement runner was executed using
an injected deterministic synthetic model.
No external API calls were made.

| Metric | Before | After |
|---|---:|---:|
| Requests | 10 | 10 |
| Answered requests | 7 | 10 |
| Errors seen by user | 3 | 0 |
| Synthetic model calls | 7 | 7 |
| Sorry sentences | 0 | 0 |
| Simulated primary failures | 3 | 3 |
| Local median milliseconds | 0.0 | 0.0 |
| External cost in USD | 0.0 | 0.0 |
| Fallback answers | 0 | 3 |
| Cache hits | 0 | 3 |

The fallback chain handled the simulated primary
outages. Repeated approved public requests used
the process-local cache.

Local synthetic timing is not provider latency.
Zero external cost does not establish production cost.
At the time of this historical offline measurement, live measurements
were outstanding; the later live results are recorded above.

Evidence:
- [Before](evidence/lab8/main-integration/offline-before.json)
- [After](evidence/lab8/main-integration/offline-after.json)
- [Router events](evidence/lab8/main-integration/offline-router.jsonl)
- [Full summary](evidence/lab8/main-integration/offline-summary.json)
