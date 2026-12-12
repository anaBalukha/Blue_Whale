# December 12 live multimodal verification

## Method

Four staged phone photographs of fictional content were
tested through the real OpenRouter vision gateway using
openai/gpt-4o-mini.

Both experiments used identical original images and
identical preprocessed JPEG bytes.

The original rendered fixtures are retained in
tests/images/synthetic/.

The four files in tests/images/ are the preprocessed
phone photographs supplied to the model. Original phone
files remain local.

## Results

| Image | Expected | Baseline | Corrected |
|---|---|---|---|
| Clean | accepted | rejected | accepted |
| Degraded | confirm/review | rejected | review |
| Ambiguous | confirm | rejected | confirm |
| Unrelated | rejected | rejected | rejected |

The baseline model correctly extracted visible fields
but classified all four documents as unrelated.

The corrected prompt explicitly defines decision_sheet,
unrelated and unreadable, including how missing and
ambiguous fields affect classification.

No schema or routing threshold was weakened.

## Measurements

| Measurement | Baseline | Corrected |
|---|---:|---:|
| Successful requests | 4 | 4 |
| Correct routes | 1/4 | 4/4 |
| Mean provider latency (ms) | 4433 | 7730.75 |
| Provider cost (USD) | 0.0156258 | 0.0157026 |

Combined recorded provider cost: $0.0313284.

Offline regression after the prompt correction:
502 product tests and 10/10 golden cases.

## Evidence

- [Baseline report](01-baseline-live.json)
- [Corrected report](02-corrected-live.json)
- [Baseline usage](01-baseline-usage.jsonl)
- [Corrected usage](02-corrected-usage.jsonl)
- [Corrected prompt](02-corrected-prompt.txt)
- [Phone photographs](../../../tests/images/)

## Limitations

These four staged examples were reused during prompt
correction. This is not a held-out vision benchmark.

Model confidence is self-reported, not calibrated.

The reported route does not independently establish
that every extraction is visually correct.

The original reports retain their pending manual-review
markers. AI-assisted visual inspection found no
mismatch with the four supplied photographs.

No checkpoint was committed during these experiments.
