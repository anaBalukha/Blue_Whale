# Blue Whale — Personal Data Handling

## Scope

Blue Whale is currently a local development prototype.
It does not provide authenticated multi-user session storage.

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

Conversation messages are held temporarily in memory during a
model or tool conversation. Persistent user sessions are not
implemented.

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

Deletion is operator-level, not authenticated per-user deletion.

The retention utility provides thread-level synchronization
within one process. Cross-process synchronization is not implemented.

Secure multi-user isolation and persistent session management
remain future work.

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

The bounded in-memory cache stores approved public-help
responses for at most 300 seconds of reuse, with a
maximum of 128 entries.

Private conversations and tool-enabled requests are
excluded. Provider reasoning metadata is not cached.

The cache is process-local. Expired entries are removed
during subsequent eligible cache lookups, not by a
background scheduler. Stopping the process clears it.

The operational deletion command includes router logs.
Historical verification above refers to the original
four-log implementation.
