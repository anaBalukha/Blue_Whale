# Confidence Routing Policy — Blue Whale

*Implemented by `decide()` in `src/confidence.py`: pure, no I/O, no model call. Updated 2026-12-11 for issue #105. Fields and schema: `docs/multimodal-spec.md`.*

## 1 · Routes

| Route | Meaning | What the user sees | What gets created |
|---|---|---|---|
| `accepted` | every required field present, evidenced, consistent, confidence ≥ 0.6 | the values, with their evidence | still **nothing** by itself. A checkpoint changes only through the application's separate confirmation |
| `confirm` | one or more soft flags, no hard flag | the values prefilled and highlighted, with one question per flag | a draft until the user confirms. Confirm is not approval |
| `review` | one or more hard flags, or an invalid schema | the hard-flagged fields **empty** | nothing committed |
| `rejected` | `document_type` is `unrelated` or `unreadable` | what it was recognised as, and what to upload instead | nothing |

## 2 · Signals, per required field (`project`, `database`, `framework`)

Evidence is checked before the model's own confidence.

| Signal | Condition | Flag | Hard or soft |
|---|---|---|---|
| value present | `value` is `null` or blank after trimming | `missing` | hard |
| evidence present | `evidence` is `null` or blank | `no_evidence` | hard |
| consistent with evidence | the trimmed value, ignoring case and repeated spaces, is not inside the evidence | `evidence_mismatch` | hard |
| single option | evidence lists alternatives (` or `, ` vs `, `/`) | `ambiguous` | soft |
| self-rated confidence | `confidence < 0.6` (0.6 itself passes) | `low_confidence` | soft |
| schema | not a finite confidence in [0, 1], unknown `document_type`, a missing field, or an extra key | `invalid` (all fields) | hard |

## 3 · From flags to a route

```
document_type unrelated / unreadable  → rejected (checked first; fields need not be valid)
schema invalid                        → review   (all fields empty)
any hard flag                         → review   (hard fields empty, valid fields kept as draft)
any soft flag, no hard flag           → confirm  (soft fields prefilled, highlighted)
no flags                              → accepted
```

`decide()` returns `{"route", "reasons", "flags", "fields"}`.

## 4 · Reason text

| Flag | On screen |
|---|---|
| `missing` | "Database: not found on the image." |
| `no_evidence` | "Database: we could not find the text this came from." |
| `evidence_mismatch` | "Database: the value does not match the text it came from." |
| `ambiguous` | "Database: the image lists more than one option. Which one is it?" |
| `low_confidence` | "Database: we think this is PostgreSQL. Check the image?" |
| `invalid` | "The extraction did not match the schema (N problem(s)); every field needs manual entry." |

## 5 · Tests

`tests/test_confidence.py` and `tests/test_lab3_vision.py`, with hand-written extractions and no API calls:

- clean → `accepted`
- 0.6 boundary and 0.5999 → `confirm`
- missing or blank value or evidence → `review`
- contradiction → `review`
- the ambiguous fixture's text → `confirm`
- `unrelated`/`unreadable` → `rejected`
- NaN, ±inf, negative, >1, unknown type or extra key → `review`

## 6 · Limits

- The thresholds have not been tuned on real images. No real extraction has been run since this rewrite.
- Revisit the thresholds after the first twenty real images, and record the change in a decision record.
- Passing the evidence check means the model's value matches the model's evidence. It does not prove either one is really on the image.

## 7 · December 12 live verification

The earlier statement that no real extraction had been
run is historical.

Real model outputs now demonstrate accepted, review,
confirm and rejected routes on four staged photographs.

The missing database remained empty in the degraded case.
The ambiguous database alternatives required confirmation.

The routing policy and threshold were unchanged.
A highlighted draft is not trusted state or approval.

See [live evidence](evidence/multimodal-2026-12-12/README.md).

The four-image experiment does not calibrate confidence.
