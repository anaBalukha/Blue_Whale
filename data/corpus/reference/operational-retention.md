# Blue Whale operational log retention

Operational log policy snapshot at c273c7c. Consult docs/privacy.md for the current configured log scope.

Source: docs/privacy.md.

## Retention

Operational logs have a seven-day retention period, defined by
RETENTION_DAYS in src/privacy.py.

Before appending a new record, append_log calls prune_log.
Expired records and records with invalid or missing timestamps
are removed.

This applies to answer, usage, tool and drift logs.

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

All configured operational logs should report "absent".

Deletion without --confirm is rejected.

The default log locations can be overridden through:

- BLUE_WHALE_USAGE_LOG
- BLUE_WHALE_ANSWER_LOG
- BLUE_WHALE_TOOL_LOG
- BLUE_WHALE_DRIFT_LOG

The operator must verify that these variables point to the intended
operational files before running deletion.
