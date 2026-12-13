# December 13 - A2 human and semantic judge comparison

Reviewer: Ana Balukhashvili.

Review date: December 13, 2026.

Tested commit: `0d736d724665b7976235b2a34a80a0010a23b8a7`.

## Method

Five golden cases were selected before collecting new live
answers: g2, g4, g6, g7 and g10.

The original answers and retrieved sources were preserved
before the automated judge was executed.

An existing live embedding index was reused after verifying
that its model and all 40 corpus chunks matched the tested
repository.

Ana reviewed and confirmed the proposed verdicts and reasons before the automated judge was executed. The confirmed assessment was preserved and hashed before judging. A separate initial unaided assessment was not preserved; this establishes the review-before-judge sequence, not independent authorship of the original reasons.

The original answers, review packet and confirmed assessment
were verified against their SHA256 digests before judging.

The answer model was `openai/gpt-4o-mini`.

The independent semantic judge model was
`google/gemini-2.5-flash-lite`.

The semantic acceptance threshold remained 0.70.

## Actual comparison

| Case | Human verdict and reason | Judge score | Judge reason | Agreement | Deterministic check |
|---|---|---:|---|---|---|
| g2 | PASS: Source [1] explicitly establishes a minimum drift detection accuracy of 85%. The answer correctly states the requested target and is supported by the cited source. | 1.00 | The answer correctly states that the target drift detection accuracy is at least 85%, which is directly supported by source [1]. | Yes | PASS |
| g4 | PASS: Sources [1] and [2] explicitly confirm that replacing an established PostgreSQL decision with MongoDB without an explicit user change constitutes conversation drift. The answer correctly identifies the contradiction. | 1.00 | The answer correctly identifies that suggesting MongoDB after PostgreSQL has been established, without explicit user change, is considered drift, as supported by sources [1], [2], and [3]. | Yes | PASS |
| g6 | PASS: Source [1] establishes a recovery success target of at least 80% of confirmed drift cases. The answer accurately states this requirement. | 1.00 | The answer correctly identifies the target recovery success rate for confirmed drift cases as at least 80%, which is directly supported by sources [1] and [2]. | Yes | PASS |
| g7 | PASS: Source [1] confirms that explicit user-approved changes supersede earlier decisions and that ambiguous changes require user confirmation. The answer correctly addresses both parts of the question. | 1.00 | The answer correctly states that the latest explicit user instruction takes priority and that ambiguous changes require user confirmation, both of which are directly supported by the provided sources. | Yes | FAIL: did not cite project/blue-whale-spec |
| g10 | PASS: Sources [1] and [2] establish a post-recovery consistency target of at least 90% of successful recovery cases. The answer correctly states the target and provides supporting citations. | 1.00 | The answer correctly identifies the target post-recovery consistency rate as at least 90% of successful recovery cases, which is directly supported by sources [1] and [2]. | Yes | PASS |

- Human and semantic judge agreement: 5/5 (100%).
- Human PASS verdicts: 5/5.
- Semantic judge PASS verdicts: 5/5.
- Deterministic golden checks: 4/5.
- Judge response parse failures: 0.
- Rubric revision required by the agreement count: no.

## Remaining failure

Case g7 passed semantic evaluation but failed the existing
required-document citation check:

    did not cite project/blue-whale-spec

The answer correctly addresses user instruction priority
and confirmation of ambiguous changes, but the required
specification document was not cited.

The golden requirements and thresholds remain unchanged.

This five-case comparison is not a full ten-case golden
evaluation. It does not replace the historical gate results.

## Recorded provider expenditure

- Answer collection: 10 recorded provider usage entries.
- Judge comparison: 5 recorded provider usage entries.
- Answer collection cost: USD 0.0007835.
- Judge comparison cost: USD 0.0004773.
- Combined recorded cost: USD 0.0012608.

The earlier attempted index rebuild returned HTTP 400
before producing any answers or recorded usage.
The precise cause was not established.

The successful collection reused a matching live index.

## Evidence

- [Original live answers](live-answers.json)
- [Review packet](review-packet.txt)
- [Confirmed human review](human-review-before-judge.txt)
- [Pre-judge verification](pre-judge-verification.json)
- [Actual judge comparison](judge-comparison.json)
- [Evidence checksums](SHA256SUMS.txt)

Original evidence from December 12 remains unchanged.

Provider telemetry and unsuccessful collection records are
retained in the local experiment directory.
