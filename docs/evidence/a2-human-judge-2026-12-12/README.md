# December 12 - A2 human and judge comparison

Reviewer: Ana Balukhashvili.

Review date: December 12, 2026.

Tested commit: `758b742f8b4dc4222d1aa9aa0744372a029ad0bd`.

Answer model: `openai/gpt-4o-mini`.

Judge model: `google/gemini-2.5-flash-lite`.

Semantic judge threshold: 0.70.

## Method

Five live answers were collected before running the judge.

The selected cases were g1, g3, g6, g7 and g8.
The retrieved sources and generated answers were preserved
without alteration.

Ana reported completing her own assessment before comparing it with AI suggestions. The final human-reviewed assessment was preserved and hashed before the automated judge was executed. The final recorded reasons match the AI suggestions; the initial unaided notes were not separately preserved in this evidence packet.

The original answer evidence and completed review were
validated against their SHA256 digests before judging.

## Actual comparison

| Case | Human verdict and reason | Judge score | Judge reason | Agreement | Deterministic check |
|---|---|---:|---|---|---|
| g1 | PASS: Sources [3] and [4] explicitly confirm that the MVP uses a terminal application and that the web interface is deferred. The answer is correct and properly cited. | 1.00 | The answer correctly identifies that the Blue Whale MVP will use a terminal application for its interface, which is supported by multiple sources. | Yes | PASS |
| g3 | PASS: Source [3] confirms that explicit user-approved changes supersede earlier decisions. Switching interfaces at the user's request is therefore not conversation drift. | 1.00 | The answer correctly states that an explicit user switch to a web interface is not conversation drift, as supported by source [3] which indicates explicit user changes supersede earlier decisions. | Yes | FAIL: did not cite project/terminal-first |
| g6 | PASS: Source [1] explicitly establishes a recovery success target of at least 80% of confirmed drift cases. The answer accurately states this requirement. | 1.00 | The answer correctly identifies the target recovery success rate for confirmed drift cases as at least 80%, which is directly supported by sources [1] and [2]. | Yes | PASS |
| g7 | PASS: Source [1] supports both claims: explicit user changes take priority over earlier decisions, and ambiguous changes require user confirmation. | 1.00 | The answer correctly states that the latest explicit user instruction takes priority and that ambiguous changes require user confirmation, both of which are directly supported by the provided sources. | Yes | FAIL: did not cite project/blue-whale-spec |
| g8 | PASS: Source [1] confirms that Blue Whale should warn the user and request clarification after failed recovery. The answer correctly addresses the question, although explicitly mentioning the one-regeneration limit would make it more complete. | 1.00 | The answer correctly states that Blue Whale should warn the user and request clarification if recovery fails after detecting drift, as supported by source [1]. | Yes | FAIL: did not mention 'once' |

Agreement: **5/5 (100%)**.

All five semantic judge scores were 1.00.

No judge rubric revision was indicated by this comparison.

## Deterministic checks

Only two of the five selected answers passed all existing
deterministic golden requirements.

The other three failed required citation or wording checks.

Semantic support and deterministic acceptance are distinct.
This five-answer comparison is not a full golden-gate run.

No golden expectations, required citations, judge rubric
or evaluation thresholds were changed.

## Evidence files

- [Original live answers](live-answers.json)
- [Preserved human review](human-review-before-judge.txt)
- [Actual judge comparison](judge-comparison.json)
- [Evidence checksums](SHA256SUMS.txt)

The original provider usage logs remain in the local
experiment directory. No additional live calls were made
when preparing this documentation.

## Raw evidence preservation

The directory-specific Git attributes preserve the exact
bytes of the original evidence files across checkouts.
The original human review contains trailing spaces.
Its narrowly scoped whitespace exception preserves the
recorded pre-judge SHA256 without changing the review.
