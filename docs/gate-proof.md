# Blue Whale - Golden Set Gate Proof

Status: Local rehearsal complete; remote proof pending.

## Local green control

- Implementation: d57967a.
- Mode: offline.
- Result: 10/10 passed.
- Pass rate: 1.00.
- Threshold: 0.70.

Evidence: evidence/lab9/gate-rehearsal/green-results.json

## Local red rehearsal

One deliberate product regression in src/answer.py:

    - if best < min_score():
    + if best >= min_score():

- Result: 2/10 passed.
- Pass rate: 0.20.
- Threshold: 0.70.
- Exit code: 1.

Evidence: evidence/lab9/gate-rehearsal/red-results.json

The development branch was not modified.

## Required remote proof

The actual green GitHub Actions run, deliberate broken
prompt PR, red GitHub Actions run, failed check output
and blocked merge evidence must still be recorded.

The red PR must be closed without merging.

The final lab9-eval-gate tag must point to main after
the reviewed implementation and proof are merged.
