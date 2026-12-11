# Grounding experiments - December 11, 2026

Aggregate development results; raw reports remain local until
the independent A2 assessment is recorded.

| Run | Mode | Passed | Gate |
|---|---|---:|---:|
| Original live | live | 6/10 | 0.70 |
| Prompt-only live | live | 6/10 | 0.70 |
| Structured grounding live | live | 7/10 | 0.70 |
| Structured grounding offline | offline | 10/10 | 0.70 |

## Configuration and provenance

Structured grounding was merged in [PR #95](https://github.com/anaBalukha/Blue_Whale/pull/95).
Controlled manual live evaluation was configured in [PR #96](https://github.com/anaBalukha/Blue_Whale/pull/96).
The subsequent [remote live run](https://github.com/anaBalukha/Blue_Whale/actions/runs/48681875571) passed 7/10.

The live configuration used GPT-4o-mini generation, text-embedding-3-small
embeddings and Gemini 2.5 Flash-Lite judging. The golden threshold
remained 0.70. Offline results use simulation.

Original local report SHA-256 digests (raw bytes; not Git blob hashes):

- `01-original-live.json`: `6b86b91d3f43cbf53517f50a1f6a48e1f03e7a50ebea67e7a7e5cd3a7be1097d`
- `02-prompt-only-live.json`: `da6ae37d2289c796d84507605aa987425cfb7a078409a5916354c7cf21d1fa01`
- `03-structured-live.json`: `98d2767293300ddd5acee2a7588235460a5444a6d347c3b98f32e5cecd20ac6b`
- `04-structured-offline.json`: `da7c58b5ef6b3fed52f0a1880e188a9962a114f77848d60670d089ec2283fa46`

- `05-citation-diagnostics.json`: `07c75858e1ee3064587671da55b822c2c1d84d6de621bdb08215fe90e46f4d6d`

## Interpretation

The prompt-only experiment did not improve the total. Structured
claim-to-citation validation improved the observed live result by
one case. The live gate met the threshold; the remaining three
failures and original reports are preserved locally. These runs
reuse the same golden set and are not independent reliability trials.
Citation structure validation is not semantic entailment.

## A2 status

Misha and Ana reviewed AI-generated assessment suggestions for the
structured-grounding run. Their AI-assisted comparisons are retained
locally. They are not independent human assessments. The original
reviewer packets did not record reviewer dates. Individual judge
scores, verdicts and comparison results are intentionally withheld
from this update to avoid further exposure before a separate human
review. An eligible reviewer must still complete A2 without AI
assistance or prior exposure to the corresponding results.
