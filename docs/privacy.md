# Blue Whale — Personal Data Handling

## Scope

Blue Whale is currently a local development prototype.
It provides temporary conversation isolation through
application-issued bearer session tokens. Production
account authentication is not implemented.

## Stored data

| Storage | Contents |
|---|---|
| logs/answers.jsonl | Answer status, refusal reason, retrieval scores and source identifiers |
| logs/usage.jsonl | Model names, token usage, cost information and latency |
| logs/tools.jsonl | Tool name, execution status, error information, caller category and latency |
| logs/drift.jsonl | Drift status and conflict count |
| logs/router.jsonl | Router outcomes, model names, attempt position, latency and cost metadata |
| data/corpus/ | Trusted project documents |
| data/index/ | Retrieved document chunks and embeddings |
| evals/results/ | Evaluation questions, answers, sources and scores |

Conversation messages may be retained temporarily in opted-in
sessions. Stateless requests do not retain conversation history.
No durable conversation database is implemented.

## Data minimization

Raw user questions are no longer written to operational answer logs.

Tool logs exclude raw tool arguments and caller identifiers.
Drift logs exclude the actual previous and proposed decisions.

Evaluation reports intentionally retain golden questions and answers
for reproducibility. Real personal information and credentials must
not be included in evaluation fixtures.

## Retention

Operational logs have a seven-day retention period, defined by
RETENTION_DAYS in src/privacy.py.

Before appending a new record, append_log calls prune_log.
Expired records and records with invalid or missing timestamps
are removed.

This applies to answer, usage, tool, drift and router logs.

Retention is enforced when the corresponding log is written or
when the operator manually runs the pruning command.
Idle logs are not automatically cleaned by a background scheduler.

## Deletion procedure

Run these commands from the repository root using the project's
Python environment.

First, stop running Blue Whale application processes.

Inspect operational log status:

    python -m src.privacy status

Remove expired records:

    python -m src.privacy prune

Explicitly delete all configured operational logs:

    python -m src.privacy delete --confirm

Verify deletion:

    python -m src.privacy status

All five configured logs should report "absent".

Deletion without --confirm is rejected.

The default log locations can be overridden through:

- BLUE_WHALE_USAGE_LOG
- BLUE_WHALE_ANSWER_LOG
- BLUE_WHALE_TOOL_LOG
- BLUE_WHALE_DRIFT_LOG
- BLUE_WHALE_ROUTER_LOG

The operator must verify that these variables point to the intended
operational files before running deletion.

## Version control

Runtime logs are excluded through .gitignore.

The previously tracked usage log was removed from Git tracking
without deleting the local file.

This does not remove copies from historical Git commits.

## External processing and limitations

Live model and embedding requests send relevant input to
OpenRouter and its model providers.

Local deletion does not delete externally processed data,
Git history, backups, trusted documents, indexes or separate
evaluation reports.

Operational log deletion remains operator-level.
Session-memory deletion is separately available to holders
of the corresponding application-issued session token.

The retention utility provides thread-level synchronization
within one process. Cross-process synchronization is not implemented.

Production account authentication, durable persistence and
distributed session management remain future work.

## Verification

- Data minimization tests: tests/test_answer_privacy.py
- Retention tests: tests/test_privacy_retention.py
- Integration tests: tests/test_privacy_integration.py
- Deletion tests: tests/test_privacy_deletion.py

Observed results:

- 2 data minimization tests passed.
- 7 retention unit tests passed.
- 4 retention integration tests passed.
- 5 deletion tests passed.
- Full offline test suite: 243 passed.

The CLI demonstration used synthetic records in an isolated
temporary directory.

Evidence: docs/evidence/privacy-demo.txt

All four expired records were removed while recent records
were preserved. Unconfirmed deletion was rejected.
Confirmed deletion removed all four synthetic log files.

## Lab 8 public response cache

The bounded in-memory cache stores responses to fixed public-help
topics for at most 300 seconds of reuse, with a
maximum of 128 entries.

Private conversations and tool-enabled requests are
excluded. Provider reasoning metadata is not cached.

The cache is process-local. Expired entries are removed
during subsequent eligible cache lookups, not by a
background scheduler. Stopping the process clears it.

The operational deletion command includes router logs.
Historical verification above refers to the original
four-log implementation.

## Temporary conversation memory - Labs 6 and 7

| Component | Data | Maximum lifetime |
|---|---|---|
| src/sessions.py | Hashed session identifier and two completed exchanges | 3600 seconds from session creation |
| src/memory.py | Confirmed project decisions, version and generation | 3600 seconds after an authorized write, bounded by session expiry |
| src/agent.py | Pending checkpoint proposal and action ID | 300 seconds, bounded by session expiry |

Lifetime controls:

- SESSION_TTL_SECONDS in src/sessions.py.
- SESSION_TTL_SECONDS in src/memory.py.
- PROPOSAL_TTL_SECONDS in src/agent.py.

Expired records are rejected and removed during store
operations or explicit expiration calls. There is no
background cleanup scheduler.

All temporary session data is cleared on process restart.

Session capacity is limited to 128 active sessions.
The conversation buffer retains at most two exchanges,
with questions of at most 500 characters and stored
answers of at most 2000 characters.

Obvious sensitive-text patterns are excluded from storage.
This filter is heuristic and cannot guarantee recognition
of arbitrary confidential information.

### User deletion procedure

1. Create a session using POST /session.
2. Keep the issued session token private.
3. Supply X-Session-Token when using the session.
4. GET /me/memory displays retained conversation memory.
5. DELETE /me/memory removes retained exchanges,
   the confirmed checkpoint and pending proposals.
6. GET /me/memory verifies that the session is empty.

Inspection, deletion and confirmation do not invoke a model.

An unfinished request cannot restore deleted history or
park a proposal using an outdated session snapshot.

The deletion endpoint does not revoke the session token.
The user may continue with an empty session.

Deletion does not remove separate operational logs, Git
history, evaluation reports or externally processed data.

### Offline verification

- tests/test_sessions.py: session isolation and lifecycle.
- tests/test_session_app.py: actual HTTP controls and
  prompt-level session isolation.
- tests/test_planner.py: confirmation ownership, expiry,
  replay protection and deletion behavior.

These tests use synthetic information and injected models.
Production authentication and live-model behavior remain
outside the verified scope.
