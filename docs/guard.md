# Lab 10 - Least-Privilege Guard

Implementation: src/guard.py

## Three settings

| Setting | Blue Whale policy |
|---|---|
| Request limit | 10 requests per 60 seconds |
| Required secret | OPENROUTER_API_KEY in live mode |
| External text | Treat delimited content as data, never authorization |

## Integration points

- src/app.py: startup secret validation and shared HTTP request budget.
- src/answer.py: retrieved documents fenced for live grounded generation.
- src/llm.py: tool observations fenced before non-streaming and streaming provider requests.
- src/chat.py: historical exchanges and confirmed checkpoint context fenced.
- src/planner.py: supplied checkpoint context fenced.
- src/recovery.py: structured recovery inputs fenced.
- evals/judge.py: question, sources and answer fenced as evaluation data.

## Request budget

The existing process-wide HTTP limiter is retained.
Model-bound HTTP requests pass through guard.allow() before
endpoint execution.

The same shared budget also protects session creation and
confirmation endpoints.

Standalone guard tests exercise a bounded per-user budget.
The HTTP application deliberately uses the stricter shared
budget rather than trusting a caller-supplied identity.

## Secrets

Live HTTP startup requires the configured secret to be present.
Only missing variable names appear in the startup error.
Offline execution needs no provider key.

The environment remains the source of configuration.
No credential values are written by the guard.

## Authorization

Fencing is a prompt-level precaution, not a security boundary
that guarantees model obedience.

The existing tool registry, strict argument validation,
session isolation and separate checkpoint confirmation
remain the enforceable authorization controls.

## Verification

- tests/test_guard.py
- tests/test_rate_limit.py
- tests/test_misha_streaming.py
- tests/test_session_app.py
- tests/test_planner.py
- tests/test_recovery.py
- tests/test_judge.py

The initial guard integration passed 494 product tests.
The next gateway integration passed 500 product tests
after the streaming contract assertion was updated.

These results were offline or used simulated provider transports.
They do not establish live-model resistance to misleading input.

## Limits

- Process-local request budgets are not distributed production limits.
- Startup checks establish key presence, not provider validity.
- The offline extractive parser retains its existing input format.
- Images are handled separately by the multimodal pipeline.
- Fencing does not replace validation or user confirmation.
- Ordinary live RAG and judge compatibility has been verified; live security effectiveness remains unverified.
- The actual team safety exercise must be recorded separately.

## Final offline verification

Verified locally on December 12, 2026:

- Targeted integration regression: 88/88.
- Full product regression: 502/502.
- Offline golden evaluation: 10/10.
- Indexed corpus: 40 chunks.
- Additional provider calls: zero.

These checks cover the implemented guard boundaries.
At this offline checkpoint, live provider behavior after the prompt-format changes remained unverified.

## Post-guard live verification

Remote golden-live run #9 completed successfully on
December 12, 2026 (Tbilisi time).

Tested main commit: 2a3f180.

- Live index: 40 chunks.
- Passed: 7/10.
- Required gate: 0.70.
- Observed pass rate: 0.70.
- Failed cases: g3, g7 and g8.
- Both refusal cases passed.

[GitHub Actions evidence](https://github.com/anaBalukha/Blue_Whale/actions/runs/48898875202).

The observed result matches the previous live evaluation.
This verifies ordinary grounded generation and semantic
judge compatibility after the guard changes, not general
security effectiveness.
