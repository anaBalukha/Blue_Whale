# Retrieval Spec - Blue Whale

## 1. What the documents are

| Folder in data/corpus/ | Contents | Owner | Updates |
|---|---|---|---|
| project/ | Approved project specifications and decisions | Spec keeper | When decisions change |
| reference/ | Reviewed, non-sensitive project documentation excerpts | Eval keeper | When source documentation changes |
| checkpoints/ | Sanitized conversation-state checkpoints | Eval keeper | When a checkpoint is confirmed |

The original corpus contains three project documents.
The retrospective Lab 4 expansion adds seven reference
documents with source provenance, bringing the total to ten.

Historical specifications are distinguished from verified
implementation behavior. Reference excerpts must be reviewed
when their source documentation changes.

Do not index private conversations, API keys, or
unverified AI assumptions.

Refuse questions whose answers are not supported
by trusted documents.

## 2. Chunking

- Split on Markdown headings or checkpoint boundaries.
- Include document title, document ID derived from the relative source path, and section heading.
- Explicit document version metadata is not implemented.
- Chunk target: 1200 characters (src/chunk.py; an unsplittable long paragraph may exceed this target).
- Overlap: one paragraph when splitting long sections.
- Preserve document IDs for citation validation.

## 3. Retrieval

- Embedding model: openai/text-embedding-3-small
- Reference price: $0.02 per million tokens (2026-10-19).
- Provider: OpenRouter.
- Retriever: hybrid vector similarity and BM25. The historical offline baseline used k=3. The current verified offline evaluation uses k=5.
- Initial experimental threshold: 0.70 (offline baseline 1/5). Runtime default: 0.25; the recorded 4/5 run used BLUE_WHALE_MIN_SCORE=0.30.
- Offline tuning: the historical k=3 run passed 4/5. The corrected multi-document generator passed 5/5 at k=5 with BLUE_WHALE_MIN_SCORE=0.30. See Decision 003 and the committed result files. Three subsequent local live evaluations passed 9/10 cases on the earlier corpus. Subsequent remote live evaluations of the expanded corpus are recorded below and in docs/audit.md.
- Record the embedding model used to build each index.

## 4. Answering

- Model: BLUE_WHALE_MODEL from the environment.
- Planned default: google/gemini-3.8-flash.
- Verify model availability before live execution.
- Reply shape: {answer, citations, grounded}.
- Validate the reply schema in code.
- Every factual answer sentence must cite retrieved evidence.
- Unknown, missing, or invalid citations cause refusal.
- Refuse before an answer-model call when retrieval
  finds no relevant document above the threshold.
- Latest explicit user instructions supersede older decisions.

## 5. What the user sees

Example: "The MVP uses a terminal interface [1]."
Source [1]: project/terminal-first

Refusal: "I can't answer that from Blue Whale's sources."
Next action: Ask the user to clarify or confirm the decision.

## 6. Acceptance criteria

- AC1: A question about the MVP interface returns
  a cited answer from the terminal-first decision.
- AC2: A question about an undocumented hosting
  provider is refused without an answer-model call.
- AC3: A citation to a document not retrieved is refused.
- AC4: Each answer or refusal produces one log entry
  with its reason and model usage where applicable.
- AC5: The five-case live golden evaluation reaches
  a pass rate of at least 0.70.

Status: Retrieval, citation checking and refusals are implemented and verified through offline tests and scoped live evaluations.

Three historical local live evaluations are preserved under docs/evidence/lab9/.

The expanded 40-chunk corpus was subsequently evaluated with real models. The December 12 post-guard remote live run passed 7/10 golden cases at the unchanged 0.70 threshold.

The December 13 five-answer A2 comparison achieved 5/5 semantic agreement and 4/5 deterministic acceptance. This selected sample is not a full ten-case evaluation.

The required-document citation and answer-completeness failures remain documented in the audit.

The automatic pull-request golden gate is offline. Live evaluation uses a separate manually dispatched workflow.

[Remote live CI](https://github.com/anaBalukha/Blue_Whale/actions/runs/48898875202) | [A2 comparison](evidence/a2-human-judge-2026-12-13/README.md) | [Audit](audit.md)
