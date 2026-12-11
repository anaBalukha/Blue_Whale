# Bounded decision recovery pilot

The original spec requires detection, one regeneration using the latest trusted
state, a warning when recovery fails, and consistency in the next response.
The new `src/recovery.py` is a narrow decision-summary recovery path, not a
replacement for `/chat` or the supervised planner. It makes no session writes.

The trusted caller supplies state and any explicitly authorized user changes.
The model extracts only asserted candidate decisions for tracked fields. It
cannot authorize an override. `check_drift` compares the extracted map to the
latest effective state. No conflict causes no regeneration. A detected conflict
allows one structured generation request; missing, extra, duplicate or incorrect
fields cause a warning, never another regeneration. A successful result renders
only validated decisions. The next-response helper generates a fresh structured
summary from that rendered response and compares it with the expected map.

The model gateway is the existing specialized `complete_tools` structured-output
path with explicit model configuration, timeout 45 seconds and max_tokens 512.
It does not alter the free-only router or add a router-wide exception silently.
The path is a separate prototype reviewed and merged in PR #98; streaming
and ordinary chat are not automatically checked by it. Extraction can miss a contradiction,
and structured summaries cannot assess arbitrary advice, omitted goals or facts.
The caller must authorize changes and must not send confidential input.

## Verification

`python -m pytest -q tests/test_recovery.py` uses injected synthetic model
responses without a key. The live benchmark reuses the existing 50 labeled
structured cases, transforms candidates into simple English templates, and
retains their existing labels. It is not an independently labeled natural-language
conversation dataset. All 50 cases count for detection; all labeled drift cases
count for recovery, including misses; only successful recoveries count for the
follow-up consistency metric. Missing follow-up evidence counts as failure.
A partial run cannot pass. Provider failures and attempts are bounded and recorded.

Use the approved explicit live environment and run
`python -m evals.run_recovery_benchmark --output <new-local-evidence-directory>`.
The benchmark is evidence for this limited path only; the full product targets
remain unchanged. Do not claim unrestricted natural-language recovery from it.


## Second pilot iteration

The first live pilot detected 46/50 cases, recovered 10/20 labeled drift
cases, and retained consistency in 9/10 successful recoveries. It missed the
recovery target. Generic ValueError records did not establish the precise
cause of the regeneration failures. Two unrelated candidate fields were
incorrectly mapped to tracked fields.

The revised live wire schema names every tracked field and permits null
for absent extraction values only. Regeneration receives the authorized
state alone; follow-up receives the prior summary and field names, not a
separate copy of expected values. Empty trusted state cannot contradict a
tracked decision. Validation still requires exact corrected-state equality,
rejects malformed replies, and permits only one regeneration. Fixed diagnostic
codes distinguish schema failures without recording provider exception text.
These changes were evaluated on the unchanged pilot dataset below.
The pilot remains narrow; field extraction may still be incorrect.

## Measured pilot results - December 11, 2026

| Metric | Required | V1 | V2 |
|---|---:|---:|---:|
| Detection | 85% | 46/50 (92%) | 50/50 (100%) |
| Recovery | 80% | 10/20 (50%) | 20/20 (100%) |
| Follow-up consistency | 90% | 9/10 (90%) | 20/20 (100%) |
| Recorded model requests | N/A | 82 | 88 |
| Recorded cost | N/A | $0.00388575 | $0.00330315 |

Both pilots used GPT-4o-mini and the same labeled dataset.
The first pilot failed the recovery threshold.
The revised pilot met all three pilot thresholds.

Offline verification: 25 recovery tests, 438 product tests,
and 10/10 golden evaluation cases passed.

Evidence:
- [V1 summary](evidence/recovery-2026-12-11/pilot-v1/summary.json)
- [V1 cases](evidence/recovery-2026-12-11/pilot-v1/cases.jsonl)
- [V2 summary](evidence/recovery-2026-12-11/pilot-v2/summary.json)
- [V2 cases](evidence/recovery-2026-12-11/pilot-v2/cases.jsonl)

These results are from a development pilot using templated
natural-language inputs and structured decision regeneration.
The dataset was reused during development and is not a held-out
general conversation benchmark.

Automatic interception and recovery of arbitrary ordinary chat
responses remain outside the verified implementation scope.
