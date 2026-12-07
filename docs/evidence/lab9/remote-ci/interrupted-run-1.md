# Interrupted live golden CI run

Date: December 6, 2026 (UTC).

Pull request:
https://github.com/anaBalukha/Blue_Whale/pull/76

Workflow:
https://github.com/anaBalukha/Blue_Whale/actions/runs/47705077758

Artifact:
https://github.com/anaBalukha/Blue_Whale/actions/runs/47705077758/artifacts/16011280341

Tested commit: a20ebba.

## Observed results

- Live embedding index: 23 chunks.
- g1 through g8: PASS.
- g9: interrupted during query embedding.
- g10: not reached.
- Workflow exit code: 1.
- Failure: provider rate limit.
- Complete benchmark pass rate: unavailable.

## Artifact inspection

Files:
- answers.jsonl
- usage.jsonl
- index.log
- golden.log

Recorded successful API calls:
- Embedding: 9.
- Answer generation: 8.
- Semantic judge: 7.
- Total: 24.

Recorded cost: USD 0.00.

The usage records span approximately 47 seconds.

## Corrective action

Commit 03e2519 introduces:
- A 15-second delay between live golden cases.
- Partial report preservation after provider interruption.
- A regression test for interrupted evaluation.

Local regression after the correction: 279/279 passed.

The original golden questions and threshold remain unchanged.

## Limitation

This run is not a completed green evaluation and is
not the deliberate red regression required by Lab 9.

The exact provider rate-limit category was not retained.
