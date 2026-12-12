# Multimodal Extraction Specification — Blue Whale

*Updated 2026-12-11 for issue #105 (AUD-005/006). The original Lab 3 version (PR #13) listed the fields but did not say which were required or what each fixture should produce. Code: `src/multimodal.py`, `src/confidence.py`. Routing: `docs/confidence-policy.md`.*

## 1 · The input

- **What the user has:** a screenshot or staged photo of fictional project decisions (project name, database, framework).
- **How it reaches us:** a local PNG or JPEG file path.
- **Contract:** PNG or JPEG, decided by the decoded format, not the file name. The file must be **strictly under 2 MB**. Anything else raises `ImageInputError` (`INVALID_IMAGE`) before anything is sent.
- **Preprocessing:** done in memory. The image is downscaled so the longest side is **≤ 1024 px**, keeping the aspect ratio. Transparency is flattened onto white, and the result is re-encoded as **JPEG**, so the bytes always match the gateway's `image/jpeg` data URL. No derivative file is written, and the original is never modified.
- **What we never accept:** faces, ID documents, real names or anyone's personal data. Images are never written to logs.

## 2 · The fields

| Field | Type after normalisation | Required | Normalisation rule | Example value | Example evidence |
|---|---|---|---|---|---|
| `project` | non-empty string | yes | trim surrounding whitespace | `Blue Whale` | `Project: Blue Whale` |
| `database` | non-empty string | yes | trim surrounding whitespace | `PostgreSQL` | `Database: PostgreSQL` |
| `framework` | non-empty string | yes | trim surrounding whitespace | `FastAPI` | `Framework: FastAPI` |

Every field returns `value`, `evidence` and `confidence`.

- `value` and `evidence` are `null` when the model cannot read the field. A guess is never a value.
- `evidence` is kept exactly as returned, raw and never rebuilt from the value.
- **Consistency check:** the value must appear inside its evidence. The comparison ignores case and repeated whitespace. Spelling is never "corrected", and no two different technologies are treated as equal.
- `confidence` must be a finite number in **[0, 1]**. Negative values, values above 1, NaN and infinity are schema errors.
- `document_type` is exactly one of `decision_sheet`, `unrelated` or `unreadable`. Unknown keys are refused.

## 3 · The schema

```python
class ExtractedField(BaseModel):          # extra="forbid"
    value: Optional[str]
    evidence: Optional[str]
    confidence: float = Field(ge=0.0, le=1.0, allow_inf_nan=False)

class DecisionExtraction(BaseModel):      # extra="forbid"
    document_type: Literal["decision_sheet", "unrelated", "unreadable"]
    project: ExtractedField
    database: ExtractedField
    framework: ExtractedField
```

The same schema is sent with the request (`response_format` JSON schema) and used to validate the reply (`DecisionExtraction.model_validate`).

## 4 · Where the extraction comes from

| Situation | Behaviour |
|---|---|
| `llm_complete_func` injected | Explicit simulation or mock. It receives the prepared JPEG, and its result is validated like a real one. The caller labels it as simulated. |
| `BLUE_WHALE_OFFLINE=1`, nothing injected | `ExtractionUnavailable`. No result is invented. |
| No `OPENROUTER_API_KEY`, nothing injected | `ExtractionUnavailable`. No request is made. |
| Online with a key | `llm.complete_json(prompt, image=jpeg_bytes, schema=...)`, the central logged gateway. The usage line holds only metadata (model, tokens, cost, latency), never the image or field values. |

## 5 · Acceptance criteria (checked by `tests/test_lab3_vision.py`, offline)

1. A PNG or JPEG under 2 MB comes out as JPEG bytes with the longest side ≤ 1024 and the aspect ratio kept. No file is written, even for dotted paths or repeated calls. Corrupt, oversized, unsupported or missing input raises `ImageInputError`.
2. A field with a missing or blank value, missing evidence, or evidence that contradicts the value is never `accepted`. It routes to `review` with that field blank. Invalid schemas route to `review` with every field blank. Confidence exactly 0.6 can be accepted; 0.5999 routes to `confirm`.
3. Offline mode or a missing key raises `ExtractionUnavailable`. The not-applicable fixture never receives an invented clean result. A mocked transport through the real gateway sends `data:image/jpeg` bytes and the exact schema, and logs only token metadata.
4. Cost: the offline tests make 0 model calls ($0). The cost and latency of a real call are **not yet measured** (see §7).

## 6 · Test images (`tests/images/`)

These are synthetic 800×600 JPEGs (9–11 KB) of rendered fictional text. They are **not phone photos**: their original provenance was not recorded. What each one visibly shows:

| File | Visible text | Expected route |
|---|---|---|
| `clean.jpg` | `Project: Blue Whale` / `Database: PostgreSQL` / `Framework: FastAPI` | `accepted` |
| `degraded.jpg` | `Project: Blu3 Wh4le` / `Database: P0stgreSQl` / `Framework: FastAP1` | `review` or `confirm`, never `accepted` with corrected spellings (a corrected value fails the evidence check) |
| `ambiguous.jpg` | `Database: MongoDB or PostgreSQL` (other lines as clean) | `confirm`, `database` flagged `ambiguous` |
| `not-applicable.jpg` | `Grocery List: - Milk - Bread - Eggs` | `rejected` |

The offline tests use hand-written extractions that mirror these rows. They test the **policy**, not what a model would read from the pixels.

## 7 · Model, budget and limits

- Model: `BLUE_WHALE_MODEL` via OpenRouter through `src/llm.py`.
- **Not yet verified:** a real clean and degraded extraction with a logged usage line (Lab 3 Checkpoints 1–2). This is deferred until provider calls are authorised again. The offline tests prove routing and validation only.
- The schema and the evidence check do **not** prove the evidence text is really on the image. A model can still misread or invent text that matches its own value.
- Out of scope: OCR services, multiple pages, handwriting, UI.

## 8 · December 12 live verification

Sections 5–7 describe the earlier offline checkpoint.

The four staged phone photographs are now in tests/images/.
Historical synthetic images are in tests/images/synthetic/.

The degraded photograph has an obscured database field,
rather than the misspelled fields of the synthetic fixture.

Live extraction initially matched 1/4 expected routes.
Explicit document-classification rules improved this to
4/4 on identical inputs using the same model.

The clean image was accepted and the degraded image
was routed to review with an empty database field.

The ambiguous image required confirmation and the
unrelated image was rejected.

Total measured provider cost: $0.0313284 for eight calls.

See [live evidence](evidence/multimodal-2026-12-12/README.md).

The confidence threshold remains 0.6. These four examples
do not establish general vision accuracy.
