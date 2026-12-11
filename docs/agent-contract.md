# Blue Whale - Supervised Autonomy Contract

Status: implemented, team-approved and verified offline.
Merged into main through PR #83 at commit c7989698.
A scoped live demonstration was recorded on December 11, 2026.
Decision: docs/decisions/004-lab678-integration.md.

## Contract

1. Goal: recover or update trusted project decisions without
   silently overriding confirmed user decisions.

2. Allowed tools: search_trusted_sources,
   answer_from_trusted_sources, check_decision_drift,
   preview_checkpoint_update and request_checkpoint_commit.

3. Human approval required: committing a pending checkpoint.

4. Maximum budget: four planner model rounds, with at most
   one tool request per round. Nested retrieval and answer
generation may require additional provider calls.

5. Before confirming, the user sees the previous checkpoint,
   proposed decisions, changed fields, action ID and expiry.

## Execution and confirmation

- POST /plan receives a goal and an application-issued
  session token.
- The planner obtains the current checkpoint from the
  application, not from model-provided arguments.
- Every requested tool passes through call_tool().
- request_checkpoint_commit validates proposed changes
  but does not commit them.
- That capability is available only inside the planner,
  not through ordinary chat or MCP.
- Only one pending proposal is permitted per session.
- Proposals expire after 300 seconds.
- POST /plan/confirm accepts one stored action ID.
- Confirmation never invokes the model.
- The application checks session ownership.
- A successful confirmation consumes the proposal.
- Repeated confirmation cannot apply another write.
- Version, generation and revision checks protect against
  stale proposals and deletion races.
- Deleting session memory removes outstanding proposals.
- Invalid, expired and inaccessible proposals cannot write
  trusted state.

## Implementation

- src/planner.py: bounded planning loop and tool requests.
- src/agent.py: pending proposal and confirmation gate.
- src/sessions.py: session ownership and revision checks.
- src/memory.py: versioned checkpoint storage.
- src/app.py: planning and confirmation endpoints.

The ordinary act loop retains its existing three-round
budget. The dedicated Lab 7 planner has a four-round budget.

## Verification

tests/test_planner.py verifies the actual planner and HTTP
confirmation endpoint using injected synthetic models.

The twelve new tests passed, including:

- no checkpoint write before confirmation;
- exactly one write after confirmation;
- repeated confirmation performs no additional write;
- a non-finishing model stops after four rounds;
- cross-session confirmation is rejected;
- model-supplied authorization is rejected;
- deletion invalidates pending proposals.

The complete memory, session and agent suite passed
69 tests. The full product suite passed 356 tests.

## Limitations

General live planning quality remains unmeasured; one supervised proposal was demonstrated.
Session tokens are local prototype bearer credentials,
not production account authentication.
A human must inspect proposed decisions before confirming.

The session and sensitive-value filters do not constitute
a comprehensive confidentiality or injection defense.

The team accepts this contract for the classroom prototype.
Production-grade authentication and full default-router planner
verification remain outstanding.

## December 11 live evidence

With an explicitly injected real GPT-4o-mini gateway, a synthetic plan
reached needs_confirmation in three planner rounds. Trusted state was
empty before the operator separately confirmed PostgreSQL. The resulting
checkpoint had version 1, and confirmation made zero model requests.
This demonstrates the confirmation path, not default-router compatibility.
See [planner evidence](evidence/live-features-2026-12-11/sessions/180b-live-supervised-planner.json).
