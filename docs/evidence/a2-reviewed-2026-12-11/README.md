# December 11 A2 reviewed comparison

## Method

Five live answers were generated without the automated judge.
AI-assisted verdicts and reasons were subsequently reviewed
and accepted by Mikheili Kakhniashvili.

The reviewed document was preserved before running the judge.
Its SHA-256 digest and the original report digest were verified.

This is human-reviewed AI-assisted evidence, not independent
human assessment.

## Results

- Answer model: openai/gpt-4o-mini
- Judge model: google/gemini-2.5-flash-lite
- Judge threshold: 0.70
- Cases: g1, g2, g3, g4, g6
- Agreement: 5/5 (100%)
- All five judge scores: 1.0

## Evidence

- [Selected original live answers](selected-live-answers.json)
- [Reviewed assessment](reviewed-assessment.txt)
- [Judge comparison](comparison.json)

## Finding

Semantic correctness does not necessarily establish compliance
with all deterministic citation requirements.

The g3 answer was semantically supported by the explicit
user-change policy, but omitted the required terminal-first
decision citation.

The semantic judge accepted the answer. The deterministic
golden check remains a separate requirement.

No rubric change is claimed.

## Limitation

An independent human assessment remains outstanding.
These five cases must not subsequently be presented as an
unseen blind packet to a reviewer who has read this evidence.
