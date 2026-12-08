# Lab 4 retrospective corpus expansion

## Finding

The historical Lab 4 corpus contained three Markdown
documents, below the required minimum of ten.

## Correction

Seven candidate reference documents were prepared from
existing Blue Whale project documentation.

The original three documents were preserved unchanged.

Each additional document identifies its source and
distinguishes documented policy from verified behavior.

## Source inventory

| Reference document | Original source |
|---|---|
| multimodal-input | docs/multimodal-spec.md |
| confidence-routing | docs/confidence-policy.md |
| document-chunking | docs/retrieval-spec.md |
| tool-validation | docs/tool-contracts.md |
| streaming-events | docs/streaming-interface.md |
| operational-retention | docs/privacy.md |
| citation-validation | docs/citation-validation-evidence.md |

## Offline verification

Baseline commit: c273c7c.

| Metric | Before | After |
|---|---:|---:|
| Documents | 3 | 10 |
| Indexed chunks | 23 | 40 |
| Golden cases passed | 10/10 | 10/10 |

Full product regression after expansion: 287/287 passed.

Configuration:

- Offline trigram-hash embeddings.
- Retrieval k=5.
- Minimum retrieval score 0.30.
- Golden evaluation threshold 0.70.

Evidence:

- before.json
- after.json

No golden expectations or thresholds were changed.

No external model requests were made.

## Limitations

This is a retrospective correction, not evidence that
the original Lab 4 corpus contained ten documents.

The original lab and Design Review tags remain unchanged.

Offline verification does not establish live-model
answer quality.

Trusted-source admission requires teammate review.

## Final verification after documentation correction

The reference documents were reviewed for consistency
with the implemented application.

Two documentation issues were corrected:

- Operational log deletion no longer assumes a fixed
  number of configured logs.
- Chunk metadata documentation no longer claims that
  explicit document versions are stored.

Permanent regression tests were added in
tests/test_reference_corpus.py.

| Verification | Observed result |
|---|---|
| Required document count | 10 |
| Indexed chunks | 40 |
| New-source retrieval | 7/7 passed |
| New regression tests | 9/9 passed |
| Full product regression | 296/296 passed |
| Original golden evaluation | 10/10 passed |

Final evidence:

- initial-retrieval.txt
- final-index.txt
- final-golden.txt
- final-tests.txt
- final-results.json

All verification used offline embeddings and simulated
answer generation.

The combined Lab 6-8 branch requires a separate
regression after integrating this correction.
