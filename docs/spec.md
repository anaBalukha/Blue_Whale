# Spec · Blue Whale

*Living specification. Spec Keeper: @lexokodavs. Backup: @mishakakhniashvili. Updated 2026-12-11. Original product requirements and success criteria remain unchanged.*

## Problem

AI assistants can lose track of long conversations: they may forget explicit requirements, contradict earlier decisions, or start solving a different problem. This makes AI unreliable for multi-step work such as software development, studying, debugging, and project planning, where previous decisions must remain consistent.

Blue Whale detects when an AI response drifts away from the user's established task and helps recover the latest valid conversation state.

## Users

Primary users are university students and software developers who use AI assistants for long, multi-step conversations containing explicit requirements, decisions, technologies, completed tasks, and next steps.

Secondary users may later include researchers and project teams working through complex AI-assisted workflows.

## Success criteria

1. **Drift detection accuracy:** correctly classify at least 85% of cases in a labeled benchmark of at least 50 conversation examples containing both drift and non-drift cases.
2. **Recovery success:** in at least 80% of confirmed drift cases, the corrected response follows the latest valid user requirements and expected conversation state.
3. **Post-recovery consistency:** in at least 90% of successful recovery cases, the next generated response does not repeat the detected contradiction or violate the recovered decision.

## Core feature (Weeks 2 to 4 scope)

Blue Whale maintains a compact structured representation of the current conversation state. After an AI response is produced, the system compares it with that state to identify contradictions or task drift.

If drift is detected, the system retrieves the latest trusted state, injects the relevant requirements back into the model context, and produces a corrected response.

Example:

- User establishes: "We are using PostgreSQL."
- Later AI response: "Let's configure MongoDB."
- No user instruction changed the database.
- Blue Whale detects the contradiction, recovers the PostgreSQL decision, and regenerates a response consistent with it.

An explicit user change is never considered drift. If the user later says "Switch to MongoDB," the stored state must be updated.

## Context list

The system keeps a structured state containing:

- **Main task:** the user's overall objective.
- **Current goal:** the part of the task currently being worked on.
- **Requirements:** explicit must / must-not constraints.
- **Technologies and tools:** selected languages, frameworks, databases, libraries, or tools.
- **Decisions:** choices already made during the conversation.
- **Completed work:** tasks already finished.
- **Next step:** the expected continuation of the work.
- **Recent conversation:** recent turns needed for immediate context.
- **Latest user request:** the request that must currently be answered.
- **Trusted checkpoint:** the latest structured state that can be used for recovery.

For the MVP, structured state is maintained for the current session rather than storing the entire conversation permanently.

Context authority, from highest to lowest:

1. Latest explicit user instruction.
2. User-confirmed checkpoint or decision.
3. Earlier explicit user instructions that have not been superseded.
4. AI-generated summaries or assumptions.

AI-generated assumptions must never override an explicit user instruction.

## Acceptance criteria

1. **State tracking:** after a user message, the system produces or updates a structured state containing the main task, current goal, requirements, technology choices, decisions, completed work, and next step. An explicit user change replaces the conflicting older value.

2. **Drift detection:** given a conversation where PostgreSQL is an established decision and the user has not changed it, a candidate AI response proposing MongoDB must be marked as drift and the conflicting decision must be identified.

3. **Recovery:** when drift is detected, the latest relevant trusted state must be supplied to the recovery step and the resulting response must respect the established decision. If the user explicitly changes the decision to MongoDB, the same response must not be classified as drift.

## Napkin math

MVP assumption:

- approximately 300 AI requests per day
- approximately 2,000 input tokens per request
- approximately 500 output tokens per request
- model: `google/gemini-3.8-flash`
- current reference price: $0.75 / 1M input tokens and $3.75 / 1M output tokens

Baseline:

300 × ((2,000 / 1,000,000 × $0.75) + (500 / 1,000,000 × $3.75)) × 30
≈ **$30.38/month**

Additional drift-analysis or recovery calls may increase this cost, so the MVP target is to remain below approximately **$50/month** during small-scale testing.

Pricing is a planning estimate and should be updated before the Design Review if model pricing changes.

## Risks and safety

- **Incorrect or stale state:** the system may extract a requirement incorrectly or recover an older decision instead of the latest valid one. Mitigation: explicit user instructions always override stored state and checkpoints must be versioned in order.
- **False drift detection:** the system may interpret an intentional requirement change as an AI mistake. Mitigation: detect explicit user changes before applying recovery.
- **Misuse / state poisoning:** a user may deliberately provide conflicting or manipulative instructions to corrupt the stored state. Mitigation: retain the source and ordering of important state changes rather than treating generated summaries as authoritative.

Conversation data may contain private or confidential information, so the MVP should store only the minimum structured state necessary for recovery and must not commit conversation data or API keys to the repository.

## Out of scope (for now)

- Training a new language model from scratch.
- Replacing ChatGPT or other general-purpose AI assistants.
- Perfect or permanent long-term memory.
- Cross-session memory.
- Voice interaction.
- Video understanding. (Image extraction of decisions was added for Lab 3; see `docs/multimodal-spec.md`.)
- Multi-agent systems. (A single bounded tool loop exists; see "Tool layer".)
- A hosted vector database. (Lab 4 added a local offline index and retrieval; see `docs/retrieval-spec.md`.)
- A complex analytics dashboard.
- Production-scale deployment or thousands of concurrent users.

## Lab 1 AI critique decisions

- Interface: A terminal application for the MVP. A web interface is deferred.
- State: Automatically track conversation state in memory. Explicit user changes override older decisions.
- Recovery: Regenerate once after detecting drift. If recovery fails, warn the user and request clarification.

## Success criteria verification

- Detection: At least 85% accuracy on 50 or more labeled cases, including drift, no drift, and intentional changes.
- Recovery: At least 80% of confirmed drift cases must produce responses consistent with the latest trusted state.
- Consistency: At least 90% of successful recoveries must remain consistent in the next response.


## First slice (Lab 2)
The core team drift-recovery function (`src/drift_core.py`) accepts `state`, `candidate`, and optional `user_changes` (all dictionaries of string -> string). 
- **Input Contract:** `state` (established checkpoint decisions), `candidate` (AI generated candidate response/decisions), `user_changes` (explicitly authorized user overrides).
- **Output Contract:** Returns a dictionary containing `status` (`"consistent"` or `"drift"`), `effective_state`, and `conflicts`. Invalid input structures yield a structured `INVALID_INPUT` error.
- **Acceptance Criteria:** 
  1. Contradictions between candidate output and established state are successfully flagged.
  2. Explicit user changes override established state and candidate suggestions.
  3. Malformed inputs return structured error handling.
- **Cost verification (shared by criteria 1–3; added 2026-12-11):** the first slice is a deterministic comparison that imports only the Python standard library and makes **no model call**: 0 requests, 0 tokens, so 1,000 comparisons × $0 = **$0** model-provider cost (local compute excluded). Checkable: with `OPENROUTER_API_KEY` unset and outbound network disabled, `python -m pytest -q tests/test_drift_core.py` passes and the `python -m src.drift_core` example in `AGENTS.md` returns `"status": "drift"`. This covers only the first slice. Recovery and other model-backed paths are estimated separately under "Napkin math" (a planning estimate, not a measurement). No latency target is set for the first slice, and none was measured.
- **Authority Order:** Latest explicit user change > confirmed checkpoint > older unsuperseded user decision > AI assumptions. AI summaries must never override explicit user changes.

## Tool layer (Lab 5 / HW2)

Model-callable functions go through one gate, `call_tool()` in `src/act.py`, from both doors: function calling (`TOOLS` in `src/tools.py`) and MCP (`src/mcp_server.py`). Full contracts: `docs/tool-contracts.md`.

| Tool | Owner | Effect |
|---|---|---|
| `search_trusted_sources` | @mishakakhniashvili | read: retrieves trusted project documents |
| `check_decision_drift` | @anaBalukha | read: compares supplied prior and proposed decisions |
| `preview_checkpoint_update` | @lexokodavs | read: calculates a proposed next checkpoint; never writes state |
| `answer_from_trusted_sources` | Team | read: returns a grounded answer or safe refusal |

Tool acceptance criteria (each is enforced by tests in `tests/` and `evals/tools/*.yaml`):

1. Every tool argument contract refuses unknown fields; strings have patterns, numbers have bounds.
2. No tool accepts user, student or account identity, or an approval flag, as an argument.
3. Both doors refuse the same invalid and adversarial inputs, and the tool body does not run.
4. Every call writes one audit line to `logs/tools.jsonl` without raw arguments or decision values.

A tool result is a proposal or evidence. It never becomes a confirmed user decision by itself (authority order above).

## Session state (Lab 6)

The team accepts temporary, process-local session memory
for the classroom prototype.

- POST /session issues an unpredictable bearer token.
- Session storage uses a hashed internal key.
- Sessions expire 3600 seconds after creation.
- At most 128 sessions are active.
- At most two completed conversation exchanges are retained.
- Questions are bounded to 500 characters and retained
  answers to 2000 characters.
- Explicitly confirmed checkpoint decisions are versioned.
- GET /me/memory inspects memory.
- DELETE /me/memory clears exchanges, checkpoints and
  pending proposals without calling a model.
- Requests without a session token remain stateless.

Session tokens provide prototype session isolation,
not production account authentication.

Sensitive-text detection is heuristic. Permanent storage
and cross-session memory remain out of scope.

Full contract: docs/state-contract.md.

## Supervised autonomy (Lab 7)

POST /plan accepts a bounded goal and an issued session token.

The planner permits four outer model rounds and at most
one tool request per round.

The four existing read-only tools remain available.
The planner also has a private request_checkpoint_commit
capability that validates proposed decision changes.

This capability does not commit trusted state and is not
exposed through ordinary chat or MCP.

The application obtains the current checkpoint from
application-owned storage.

A proposal includes the previous decisions, proposed
decisions, changed fields, action ID and expiry.

Only one pending proposal is allowed per session.
Proposals expire after 300 seconds, bounded by session expiry.

POST /plan/confirm accepts exactly one stored action ID.
The application validates session ownership and checkpoint
freshness before committing.

Confirmation consumes the proposal. Repeated confirmation
cannot produce another write. Confirmation never calls a model.

The four-round budget applies to outer planner rounds,
not all nested provider or retrieval requests.

Full contract: docs/agent-contract.md.

## Fallback routing and optimization (Lab 8)

The router protects non-streaming tool conversations,
the checkpoint planner and fixed public-help topics.

- Two configurable free models from different families.
- At most two provider attempts per initial router invocation.
- Thirty-second timeout per attempt.
- Temporary failures may trigger fallback.
- Invalid or unauthorized requests do not trigger fallback.
- Exhausted temporary failures produce a safe degraded reply.
- Model affinity is preserved after tool interaction begins.

Public-help responses may be cached for 300 seconds.
The process-local cache contains at most 128 entries.

Private conversations, tool requests and degraded responses
must never be cached.

Streaming, embeddings, grounded generation, multimodal
extraction and the independent judge retain their existing
specialized gateways.

Selected free-router demonstrations and measurements passed on December 11.
Universal routing and full fallback tool compatibility remain outstanding.
Paid fallback must not be introduced silently.

See docs/fallback-plan.md and docs/measurements.md.

## Evaluation and safety (Labs 9 and 10)

The evaluation contains ten golden questions and an
independent semantic judge for eligible live answers.

The offline corpus contains ten documents and 40 chunks.

Prompt, model and pipeline changes require a pull request
and a passing evaluation gate.

Retrieved source screening, request limiting, tool
validation, operational log retention and session-memory
deletion are implemented.

Operational logs have a seven-day retention policy.
They exclude raw user questions and raw tool arguments
according to the current documented logging controls.

These controls do not establish comprehensive security,
distributed rate limiting or production authentication.

See docs/audit.md and docs/privacy.md.

## Current implementation status (2026-12-09)

This status describes the combined implementation merged
through PR #83 at main commit c7989698.

| Area | Status | Evidence |
|---|---|---|
| Structured drift comparison | Implemented and tested | src/drift_core.py |
| Image extraction and confidence routing | Implemented; validation defects outstanding | src/multimodal.py and src/confidence.py |
| Grounded retrieval | Offline verified on ten documents | docs/evidence/lab4-corpus/ |
| Shared tools and MCP | Four read-only tools, offline verified | docs/tool-contracts.md |
| Session state | Implemented and offline verified | docs/state-contract.md |
| Supervised autonomy | Implemented and offline verified | docs/agent-contract.md |
| Fallback routing | Implemented for selected non-streaming features | docs/fallback-plan.md |
| Golden evaluation | 10/10 offline | docs/evidence/combined-reaudit/ |
| Combined product regression | 399/399 passed locally and in CI | PR #83 |
| Automatic natural-language recovery | Not complete | Original acceptance criterion 3 |

## Success criteria verification

The original product targets remain:

- At least 85% drift detection accuracy.
- At least 80% recovery success.
- At least 90% post-recovery consistency.

The structured benchmark passed 50/50 synthetic decision
comparison cases. It does not establish end-to-end
natural-language conversation drift accuracy.

The separate bounded decision-summary recovery path was merged in PR #98.
The first real-model pilot measured 46/50 detection, 10/20 recovery,
and 9/10 follow-up consistency. The second measured 50/50, 20/20,
and 20/20, respectively, on the same development cases.
These are templated decision-extraction and structured-summary results,
not a held-out conversation evaluation or proof of automatic ordinary
chat recovery. See docs/recovery.md. Original targets are unchanged.

Three earlier local live evaluations passed 9/10 cases.
After PRs #95 and #96, local and remote live golden runs each passed
7/10 against the unchanged 0.70 threshold on December 11, 2026.
Remote run: https://github.com/anaBalukha/Blue_Whale/actions/runs/48681875571.

Independent human assessment and final team security
verification remain outstanding.

No offline result is represented as real-model quality.

## December 11 verification update

The December 9 status table above remains a historical checkpoint.
PRs #95-98 add structured grounding, controlled live CI, free-router
defaults and a bounded recovery pilot. At main commit aa331bf, 438
product tests passed locally and main offline CI succeeded. The latest
local offline golden control passed 10/10 with 40 indexed chunks.

Live execution was demonstrated for RAG, local stdio MCP, function
calling, HTTP SSE, temporary session memory and supervised planning.
The planner used an injected paid gateway with genuine separate human
confirmation. Free-router public help, caching and a restricted routed
tool call were demonstrated separately. Full semantic grounding and
fallback tool compatibility are not established.

Evidence: docs/evidence/live-features-2026-12-11/README.md and
docs/recovery.md. The original acceptance criteria remain unchanged;
full automatic state tracking and ordinary-chat recovery remain incomplete.

## December 12 implementation update

The earlier implementation tables are historical checkpoints.

PR #106 corrected the identified offline multimodal validation,
confidence-routing, preprocessing and offline-extraction defects.
Real clean and degraded image demonstrations remain outstanding.

PR #107 introduced the Lab 10 guard, startup secret validation
and external-text fencing at the documented model boundaries.

| Verification | Result |
|---|---|
| Full offline product regression | 502/502 |
| Offline golden evaluation | 10/10 |
| Post-guard live golden evaluation | 7/10 |

[Offline CI](https://github.com/anaBalukha/Blue_Whale/actions/runs/48897177554).
[Live CI](https://github.com/anaBalukha/Blue_Whale/actions/runs/48898875202).

The original product acceptance criteria remain unchanged.
Fencing is not a guarantee of model obedience.
General automatic conversation recovery remains incomplete.

## December 12 live vision update

Live clean, degraded, ambiguous and unrelated image
demonstrations have been completed.

Corrected result: 4/4 expected routes.

The original product acceptance criteria remain unchanged.

See [live multimodal evidence](evidence/multimodal-2026-12-12/README.md).
