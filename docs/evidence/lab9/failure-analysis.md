# Lab 9 - Live Evaluation Failure Analysis

Baseline: b25b319
Evaluation mode: live
Answer model: baidu/ernie-5.5-flash-preview:free
Embedding model: nvidia/nemotron-3.5-embed-1b:free

## Failure 1 - Run 1, g3

Category: missing_citation

Evidence: run-1/answers/g3.json

Action taken: Added supplemental golden item r1
in evals/failure-regressions.yaml.

Observed:
The answer correctly identified an explicit user
interface change as not being conversation drift.

However, it did not cite project/terminal-first,
which was required by the golden specification.

Retrieval:
Both required documents were retrieved.

Proposed correction:
Improve multi-document grounding and citation coverage
when an answer combines multiple established decisions.

## Failure 2 - Run 2, g3

Category: should_have_answered

Evidence: live-run-2.json, case g3.

Action taken: Added supplemental golden item r2
in evals/failure-regressions.yaml.

Observed:
The system refused to answer despite retrieving
sufficient evidence.

Recorded refusal reason:
uncited sentence: cite each sentence using a retrieved source

Retrieval:
Both required documents were retrieved.

Proposed correction:
Investigate citation formatting and improve the
generation of valid sentence-level citations.

Do not weaken the citation validation gate.

Limitation:
The original rejected model response was not preserved.
The exact formatting defect cannot be established.

## Failure 3 - Run 3, g3

Category: missing_citation

Evidence: live-run-3.json, case g3.

Action taken: Added supplemental golden item r3
in evals/failure-regressions.yaml.

Actual answer:

No, an explicit user switch from the terminal to a web interface is not conversation drift [4]. Only changes introduced solely by the AI are treated as potential conversation drift [3]. An explicit user-approved change supersedes the corresponding earlier decision, so the terminal-first state would be updated to the web interface rather than flagged as drift [3][4]. Explicit user changes override older decisions in the tracked state [1].

Recorded failure reasons:

[
  "did not cite project/terminal-first"
]

The answer was substantively correct but omitted
the required terminal-first document citation.

Proposed correction:
Improve citation coverage for questions involving
multiple project decisions.

Proposed regression:
Add another question combining the established
terminal-first interface decision with an explicitly
approved switch to a web interface. Require citations
to both the original decision and the explicit-change rule.

## Cross-run conclusion

All three runs failed the same golden question.
Runs 1 and 3 omitted a required document citation.
Run 2 was rejected by sentence-level citation validation.

These are three observed failure instances, not
three proven independent root causes.

The original baseline and golden expectations
remain unchanged. Proposed improvements require
further verification.


## Methodology

The original golden specification remains unchanged.
Observed failures are recorded separately from
proposed corrections.

## Supplemental regression verification

The supplemental questions are stored separately
from the original ten-item benchmark.

Adding these questions does not establish that the
underlying live-model failures have been fixed.

## Supplemental offline results

Tested implementation: 55d6fcf, with the new
supplemental golden specification.

Evaluation mode: offline deterministic stand-ins.
Semantic judge: disabled.
Retrieval depth: k=5.

Results:
- r1: FAIL - missing required citations and drift mention.
- r2: FAIL - incorrect refusal and missing required content.
- r3: PASS.

Pass rate: 1/3 (33.3%).
Supplemental threshold: 100%.

Evidence:
- supplemental-offline-results.json
- supplemental-offline-verification.txt

These results show that the added golden questions
can expose weaknesses in the offline pipeline.

They do not establish the current live-model pass
rate on the supplemental questions.

The original ten-question benchmark remains unchanged.
The observed failures have not been hidden or removed.
