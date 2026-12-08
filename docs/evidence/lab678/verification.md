# Combined Lab 6-8 verification

Date: December 8, 2026.

Integration base: d077640.

| Verification | Result |
|---|---:|
| Planner/router integration | 2/2 passed |
| Existing planner tests | 12/12 passed |
| Full combined product regression | 390/390 passed |
| Offline retrieval golden evaluation | 10/10 passed |
| Indexed trusted-source chunks | 23 |
| Dependency verification | Passed |

The planner uses the fallback router without enabling
private-response caching.

The injected-provider tests verify fallback selection,
model affinity, degraded responses and the absence
of trusted-state writes before confirmation.

Evidence:

- [Planner/router tests](planner-router.txt)
- [Full regression](full-regression.txt)
- [Golden evaluation](golden-regression.txt)
- [Golden results](offline-golden-results.json)

No external model requests were made.

These results verify deterministic application behavior,
not real-model planning quality or provider reliability.

Team approval and publication remain pending.
