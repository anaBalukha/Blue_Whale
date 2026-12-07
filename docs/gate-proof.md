# Blue Whale - Golden Set Gate Proof

Status: Remote offline green and red CI runs verified.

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

The green GitHub Actions run, deliberate broken
prompt PR, red GitHub Actions run, failed check output
and blocked merge evidence are recorded below.

Red PR #77 was closed without merging on December 8,
2026. The deliberate regression commit ffd7f3d is
not an ancestor of origin/main.

The final lab9-eval-gate tag must point to main after
the reviewed implementation and proof are merged.

## Additional prompt regression rehearsal

A second controlled experiment used base commit
f059c1f and changed only the source preparation
expression in src/answer.py.

Both implementations passed all 287 ordinary tests.

The healthy implementation passed 10/10 golden
questions. The deliberately broken implementation
passed 6/10, below the unchanged 0.70 threshold.

The golden evaluation exited with code 1.

Failed cases: g2, g6, g8 and g10.

Evidence:
[evidence/lab9/prompt-regression/README.md](evidence/lab9/prompt-regression/README.md).

The experiment demonstrates that the golden gate
detects answer regressions not detected by the
ordinary unit-test suite.

The corresponding remote offline proof is recorded below.


## Verified remote gate results - December 8, 2026

Healthy PR #76:
https://github.com/anaBalukha/Blue_Whale/pull/76

Green CI:
https://github.com/anaBalukha/Blue_Whale/actions/runs/47940239603

Deliberate red PR #77:
https://github.com/anaBalukha/Blue_Whale/pull/77

Red CI:
https://github.com/anaBalukha/Blue_Whale/actions/runs/47940841039

Both implementations passed all 287 ordinary tests.

The healthy golden evaluation passed 10/10.
The deliberately broken evaluation passed 6/10.

The unchanged threshold was 0.70.
The failed golden step exited with code 1.

The required offline checks failed, and the PR
interface displayed that merging was blocked.

Full remote evidence, exact change and FAIL lines:
[evidence/lab9/remote-ci/final-gate-runs.md](evidence/lab9/remote-ci/final-gate-runs.md).

The separate live workflows were interrupted by
provider failures and are not counted as completed
live evaluations.
