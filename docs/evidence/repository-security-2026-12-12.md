# Repository security verification

Date: December 12, 2026.

Verified repository checkpoint: d57c2bf (PR #107).

## Historical environment files

- Non-shallow repository: confirmed.
- Commits reachable from local references: 231.
- Historical environment-file inventory: .env.example only.
- Current main environment-file inventory: .env.example only.
- .env is excluded by .gitignore.

## Secret scanning

- Scanner: Gitleaks 8.30.1.
- Scope: Git history reachable through local references.
- Command: gitleaks git --log-opts="--all" --redact=100 .
- Observed exit code: 0.
- Result: no secrets detected.

The original redacted scanner output remains in local evidence.

This scan does not establish the absence of secrets in deleted
remote references or unsupported credential formats.

## Repository access

The repository is public. Instructor read access does not
require a collaborator invitation.

Independent logged-out browser verification of submission
links must be completed before submission.

## Guard implementation

- [Implementation PR #107](https://github.com/anaBalukha/Blue_Whale/pull/107)
- [PR CI](https://github.com/anaBalukha/Blue_Whale/actions/runs/48897040155)
- [Main CI](https://github.com/anaBalukha/Blue_Whale/actions/runs/48897177554)

Local verification:

- Targeted integration tests: 88/88.
- Full product regression: 502/502.
- Offline golden evaluation: 10/10.
- Additional provider requests: zero.

Live-model behavior after guard prompt changes is not
established by these offline checks.

## Subsequent live evaluation

The post-guard remote live evaluation passed 7/10 at
the unchanged 0.70 threshold.

[Run](https://github.com/anaBalukha/Blue_Whale/actions/runs/48898875202).

This is ordinary evaluation evidence, not a new security
assessment or a comprehensive live security result.
