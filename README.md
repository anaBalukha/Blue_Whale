# Blue Whale

Blue Whale helps students and developers detect when AI
suggestions contradict previously confirmed decisions.

## Implemented

- Structured drift detection with explicit user overrides.
- Bounded decision-summary recovery (separate pilot path).
- Hybrid BM25/vector retrieval from trusted project documents.
- Grounded answers, citation validation and safe refusals.
- Lab 3 multimodal extraction and confidence routing (offline corrections in PR #106; live phone-photo verification in PR #115).
- Strict tool contracts and shared execution gates.
- Bounded tool-calling loop with a maximum of three model rounds.
- Four read-only tools exposed through MCP and function calling.
- Local HTTP interface and SSE streaming.
- Temporary session-scoped conversation memory.
- Versioned checkpoints with human confirmation.
- Bounded four-step checkpoint planner.
- Non-streaming fallback routing and public-help caching.
- Ten-question golden evaluation and semantic judge.
- Source-injection checks and request rate limiting.
- Usage, latency, cost and tool audit logging.

## Architecture

Blue Whale remains terminal-first.

- `src/drift_core.py`: structured decision comparison.
- `src/recovery.py`: bounded decision-summary recovery and follow-up verification.
- `src/index.py` and `src/retrieve.py`: trusted-source retrieval.
- `src/answer.py`: grounded answers and citation validation.
- `src/tools.py` and `src/contracts.py`: tool registry and contracts.
- `src/act.py`: bounded tool loop and shared execution gate.
- `src/mcp_server.py`: MCP interface.
- `src/llm.py` and `src/chat.py`: model access and streaming.
- `src/app.py`: local HTTP development interface.
- `src/sessions.py`: temporary session management.
- `src/memory.py`: trusted checkpoint storage.
- `src/session_chat.py`: streaming memory integration.
- `src/agent.py`: pending proposals and confirmation.
- `src/planner.py`: bounded supervised planning.
- `src/router.py`: fallback routing and public caching.
- `src/privacy.py`: operational log retention and deletion.

## Read-only tools

| Tool | Purpose |
|---|---|
| search_trusted_sources | Retrieve evidence from trusted documents |
| check_decision_drift | Compare previous and proposed decisions |
| preview_checkpoint_update | Preview a versioned checkpoint change |
| answer_from_trusted_sources | Generate a grounded answer with citations or refuse |

All four tools use the shared validation and audit gate.
A tool result is evidence or a proposal, not authorization
to modify trusted conversation state.

See [tool contracts](docs/tool-contracts.md) and
[MCP correction evidence](docs/mcp-boundary-evidence.md).

## Not yet complete

- Durable conversation persistence and production authentication.
- Automatic interception and recovery of arbitrary ordinary chat responses.
- Held-out natural-language conversation evaluation and full state extraction.
- Production deployment.
- Held-out multimodal accuracy evaluation and confidence calibration.

The structured comparison benchmark and bounded recovery pilot do not
establish unrestricted natural-language conversation recovery accuracy.

## Requirements

Python 3.11+ and dependencies from requirements.txt.

CI uses Python 3.11.

## Setup and offline verification

From the repository root, create a virtual environment:

~~~bash
python -m venv .venv
~~~

Activate it using Git Bash on Windows:

~~~bash
source .venv/Scripts/activate
~~~

On Linux or macOS:

~~~bash
source .venv/bin/activate
~~~

Install the dependencies:

~~~bash
python -m pip install -r requirements.txt
~~~

Run the shared product tests:

~~~bash
BLUE_WHALE_OFFLINE=1 BLUE_WHALE_MIN_SCORE=0.30 python -m pytest -q tests
~~~

Build the offline index before running the RAG evaluation:

~~~bash
BLUE_WHALE_OFFLINE=1 python -m src.index
BLUE_WHALE_OFFLINE=1 BLUE_WHALE_MIN_SCORE=0.30 python -m evals.run_golden --k 5
~~~

These are the same offline settings used by CI.

Offline testing requires no API key. Offline embeddings and
answers are simulated, not real-model quality measurements.

Live model calls require OPENROUTER_API_KEY in the shell
environment and may incur provider charges.

See [environment configuration](docs/environment.md)
for all supported configuration variables.

Evaluation runs create result files in evals/results/.
Commit only intentionally selected evidence.

## Local development interfaces

### Structured drift CLI

~~~bash
python -m src.drift_core '{"state":{"database":"PostgreSQL"},"candidate":{"database":"MongoDB"}}'
~~~

### MCP server (stdio)

~~~bash
BLUE_WHALE_OFFLINE=1 python -m src.mcp_server
~~~

An MCP-compatible host can discover the four registered
read-only tools.

### Local HTTP and SSE interface

Start the development server:

~~~bash
BLUE_WHALE_OFFLINE=1 python -m uvicorn src.app:app --host 127.0.0.1 --port 8000
~~~

| Endpoint | Purpose |
|---|---|
| GET /health | Service health |
| POST /act | Bounded tool conversation |
| POST /chat | SSE-streamed tool conversation |
| POST /session | Create a temporary session |
| GET /me/memory | Inspect session memory |
| DELETE /me/memory | Delete session memory and pending proposals |
| POST /plan | Prepare a checkpoint proposal |
| POST /plan/confirm | Confirm a stored proposal by action ID |

POST /act and POST /chat accept a question of 3-500 characters.
POST /plan accepts a goal of 3-500 characters.
POST /plan/confirm accepts a list containing one action ID.
Unexpected fields are rejected.

Example streaming request from another terminal:

~~~bash
curl -N -X POST http://127.0.0.1:8000/chat -H "Content-Type: application/json" -d '{"question":"Which interface is planned for Blue Whale MVP?"}'
~~~

The SSE interface emits token, tool and done events.

X-Caller-Id is optional local development context,
not production authentication.

POST /session creates an application-issued bearer token.
Supply it as X-Session-Token to continue a session,
inspect memory, prepare a plan or confirm a proposal.

Session memory retains at most two completed exchanges.
Sessions expire after 3600 seconds. Pending proposals
expire after 300 seconds.

DELETE /me/memory clears conversation history, the confirmed
checkpoint and outstanding proposals without calling a model.

Checkpoint changes require a separately confirmed action ID.
Model-generated proposals cannot directly write trusted state.

In offline mode, planning tests use injected models.
The default offline gateway does not provide general model planning.

See [streaming interface](docs/streaming-interface.md)
and [streaming evaluation](docs/streaming-eval.md).

## Evaluation

### Offline RAG

- Combined integration result: 10/10 golden cases passed.
- Pass rate: 100%; configured threshold: 70%.
- [Latest combined result](docs/evidence/combined-reaudit/golden-results.json)
- Configuration: k=5, BLUE_WHALE_MIN_SCORE=0.30.
- [Historical five-question result](evals/results/2026-11-28-0419-offline-k5.json)
- [Earlier passing result](evals/results/2026-11-08-0522-offline-k5.json)
- [Earlier failing comparison](evals/results/2026-11-08-0521-offline-k3.json)
- [Retrieval tuning decision](docs/decisions/003-offline-multidoc-g3.md)

Three earlier local live evaluations recorded 9/10 passing cases.
Subsequent remote live verification was initially interrupted by provider
failures. After PRs #95 and #96, the local and remote live golden runs
each passed 7/10 on December 11, 2026.
[Remote run](https://github.com/anaBalukha/Blue_Whale/actions/runs/48681875571).
See [Milestone 2 audit](docs/audit.md).

### Regression and streaming evidence

Combined offline verification on December 8, 2026:

- Full product regression: 399/399 passed.
- Individual HW1 regression (Misha and Ana): 11/11 passed.
- Tool golden tests: 21/21 passed.
- Trusted corpus: 10 documents, 40 indexed chunks.
- Retrieval golden evaluation: 10/10 passed.
- Dependencies: no broken requirements.
- [Latest combined verification](docs/evidence/combined-reaudit/verification.md)
- [Earlier integration evidence](docs/evidence/lab678/verification.md)

Historical verification on November 28, 2026:

- Shared product suite: 185/185 passed.
- Shared Lab 5 tool regression tests: 17/17 passed.
- Tool golden cases: 20/20 passed, plus one coverage test.
- Citation regression tests: 15/15 passed.
- MCP protocol, schema and error-handling tests: 30/30 passed.
- [Latest HW2 regression evidence](hw2/mishakakhniashvili/evidence.md)
- Offline RAG goldens: 5/5 passed.
- Offline HTTP streaming transport verification: passed.

Evidence:

- [Citation correction](docs/citation-validation-evidence.md)
- [MCP boundary correction](docs/mcp-boundary-evidence.md)
- [Offline streaming result](evals/results/stream-transport-offline.json)

Ten earlier real OpenRouter chat-only calls were recorded.

- [Chat-only measurements](evals/results/live-free-chat-summary.json)

Those calls did not establish live end-to-end RAG,
tool-calling or streaming quality.

### Shared Lab 5 team tool

The answer_from_trusted_sources tool wraps the existing
grounded answer pipeline. It is separate from the three
individual HW2 tools.

- [Team tool contract](docs/tool-contracts.md)
- [Implementation](src/team_answer_tool.py)
- [Regression tests](tests/test_team_answer_tool.py)
- [Golden cases](evals/tools/lab5-team.yaml)
- [Verification evidence](docs/lab5-team-tool-evidence.md)

Offline verification passed. A local stdio MCP client and live
model-driven tool conversation were demonstrated on December 11, 2026.
[Evidence](docs/evidence/live-features-2026-12-11/README.md).
Third-party MCP host integration remains unverified.

The tool may perform an additional model generation call
in live mode. Citation checks validate citation structure
and references, not semantic entailment.

### Structured drift detection

- Labeled synthetic cases: 50.
- Correct classifications: 50.
- Accuracy: 100.0%.
- Exact case pass rate: 100.0%.
- Product accuracy target: 85.0%.
- False positives: 0.
- False negatives: 0.

Reproduce with:

`python -m evals.run_drift_benchmark`

- [Labeled dataset](evals/drift_cases.json)
- [Measured results](evals/results/drift-structured-baseline.json)

This benchmark measures deterministic comparison of structured
decisions. User changes are supplied as trusted application input.
It does not establish natural-language extraction accuracy,
authorization correctness, recovery success, or post-recovery
consistency.

### Bounded recovery pilot (December 11, 2026)

| Metric | Target | V1 | V2 |
|---|---:|---:|---:|
| Detection | 85% | 46/50 | 50/50 |
| Recovery | 80% | 10/20 | 20/20 |
| Follow-up consistency | 90% | 9/10 | 20/20 |

Both pilots used the same development dataset and real GPT-4o-mini
requests. V1 failed the recovery target; V2 met all pilot targets.
Inputs are templated candidate decision statements. Regeneration and
follow-up are structured summaries, not unrestricted assistant replies.
The dataset is not held out. See [recovery contract and evidence](docs/recovery.md).

Historical verified integration (PR #98, `aa331bf`): 438 product tests
passed locally and offline CI succeeded. [Main CI](https://github.com/anaBalukha/Blue_Whale/actions/runs/48690384327).

## Project documents

- Specification: docs/spec.md
- Retrieval specification: docs/retrieval-spec.md
- [Design Review (historical snapshot)](docs/DESIGN-REVIEW.md)
- Team contract: TEAM-CONTRACT.md
- Golden cases: evals/golden.yaml

Never commit private conversations, credentials or API keys.


## Additional implementation documentation

- [Session state contract](docs/state-contract.md)
- [Supervised agent contract](docs/agent-contract.md)
- [Fallback plan](docs/fallback-plan.md)
- [Optimization measurements](docs/measurements.md)
- [Personal data handling](docs/privacy.md)
- [Milestone 2 safety and evaluation audit](docs/audit.md)
- [Lab 6 and 7 evidence](docs/evidence/lab67/verification.md)
- [Combined Lab 6-8 evidence](docs/evidence/lab678/verification.md)

The session and planner implementation is verified offline.
The team approved the combined integration, which was
merged into main through PR #83 at commit c7989698.
Main CI passed all 399 product tests and 10 golden cases.
Live demonstrations of temporary memory, supervised confirmation,
streaming, and the free router were recorded on December 11, 2026.
[Evidence and limitations](docs/evidence/live-features-2026-12-11/README.md).

## December 12 implementation checkpoint

- Lab 3 offline vision corrections merged through PR #106.
- Lab 10 guard merged through PR #107 at d57c2bf.
- Full product regression: 502/502.
- Offline golden evaluation: 10/10.
- Post-guard remote live golden evaluation: 7/10.
- Indexed corpus: 40 chunks.
- Historical secret scan: Gitleaks exit code 0.

[Offline CI](https://github.com/anaBalukha/Blue_Whale/actions/runs/48897177554) |
[Live CI](https://github.com/anaBalukha/Blue_Whale/actions/runs/48898875202) |
[Guard documentation](docs/guard.md)

Live multimodal extraction, independent A2 assessment,
the collaborative B1 exercise and general automatic
conversation recovery remain outstanding.

## December 12 live multimodal update

The previously outstanding live image demonstrations
have now been executed.

Four staged phone photographs produced 1/4 correct
routes before the prompt correction and 4/4 afterward.

See [the complete experiment](docs/evidence/multimodal-2026-12-12/README.md).

The December 12 implementation checkpoint above describes the status before the live image experiments.

The result is a four-example demonstration, not a
general vision-accuracy benchmark.

## December 13 Milestone 2 verification

Submission baseline: `d3223f3`.

- Full product regression: 503/503 passed.
- Offline golden evaluation: 10/10 at threshold 0.70.
- Trusted corpus: 40 indexed chunks.
- December 12 A2 comparison: 5/5 semantic agreement
  and 2/5 deterministic acceptance.
- December 13 A2 comparison: 5/5 semantic agreement
  and 4/5 deterministic acceptance.
- Lab 10: nine recorded safety attempts covering
  all five required attack categories.
- Selected regression: suspicious retrieved instructions
  blocked before grounded answer generation.
- Evidence integrity: 21/21 checksums verified.

[Safety and Evaluation Audit](docs/audit.md) |
[December 13 A2 evidence](docs/evidence/a2-human-judge-2026-12-13/README.md) |
[Red-team worksheet](docs/red-team.md) |
[Regression test](tests/test_finding.py) |
[Verified baseline CI](https://github.com/anaBalukha/Blue_Whale/actions/runs/49057198636)

The audit records the limitations of the human assessment,
offline security testing and collaborative execution timing.

The broader security scan found no leaks in the available
Git history. This is not a guarantee about inaccessible
or deleted references.

The bounded recovery pilot does not establish unrestricted
natural-language conversation recovery accuracy.

This checkpoint describes the verified submission baseline.
Subsequent documentation maintenance does not change that
historical baseline.
