# Decision 004 - Combined Labs 6-8 integration

Date: 2026-12-09.

Status: Accepted by the team.

Related PR: #83.

## Context

The combined application integrates temporary session
memory, supervised checkpoint updates and fallback
routing with the existing Blue Whale implementation.

These changes introduce new public HTTP endpoints,
state-management rules and model-routing behavior.

## Team agreement

Mikheili Kakhniashvili reported that all three team
members agreed to the shared architectural decisions:

- Mikheili Kakhniashvili
- Ana Balukhashvili
- Aleksandre Giorgashvili

The shared specification is synchronized by Mikheili
in his designated backup Spec Keeper role.

This records the reported team agreement separately
from individual GitHub code-review approvals.

## Accepted decisions

1. Keep the terminal-first MVP with local HTTP endpoints.
2. Retain at most two completed conversation exchanges.
3. Use temporary process-local session storage.
4. Expire sessions after one hour.
5. Provide session-isolated inspection and deletion.
6. Require separate human confirmation of checkpoint writes.
7. Bound the planner to four outer model rounds.
8. Expire pending proposals after five minutes.
9. Use configurable free fallback models from different families.
10. Cache only fixed public-help responses for five minutes.
11. Never cache private conversations or tool requests.
12. Keep production authentication and durable storage out of scope.

## Alternatives

Permanent database-backed memory was deferred to avoid
unnecessary storage and authentication complexity.

Automatic checkpoint commits were rejected because
model output is not sufficient user authorization.

Unrestricted caching was rejected because private
conversation context must not be reused across sessions.

## Verification

Combined local product regression: 399/399 passed.

Individual Misha and Ana HW1 tests: 11/11 passed.

Tool golden tests: 21/21 passed.

Retrieval golden evaluation: 10/10 passed.

Corpus: ten documents and 40 indexed chunks.

Previously verified combined commit: e8fbbf6.

Evidence: docs/evidence/combined-reaudit/.

## Consequences and limitations

Production authentication, durable memory and automatic
natural-language recovery remain unimplemented.

Live-model behavior and universal model routing remain
outstanding.

The original 85%, 80% and 90% product success targets
are unchanged.

The Lab 3 multimodal regression findings remain open.

No external model requests were needed for this decision.
