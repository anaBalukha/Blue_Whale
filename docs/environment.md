# Blue Whale environment configuration

## Safe offline development

The application reads configuration from the process
environment. Copying .env.example alone is not sufficient
to export variables into the Python process.

For Git Bash, Linux or macOS:

    export BLUE_WHALE_OFFLINE=1
    export BLUE_WHALE_MIN_SCORE=0.30
    unset OPENROUTER_API_KEY

Offline tests and retrieval evaluation require no API key.

## Configuration reference

| Variable | Purpose | Code default |
|---|---|---|
| OPENROUTER_API_KEY | Credential for live requests | Unset |
| BLUE_WHALE_OFFLINE | Enable offline simulation with 1 | Offline disabled unless explicitly enabled |
| BLUE_WHALE_MODEL | Answer and chat model | google/gemini-3.8-flash |
| BLUE_WHALE_EMBED_MODEL | Embedding model | openai/text-embedding-3-small |
| BLUE_WHALE_JUDGE_MODEL | Independent evaluation judge | anthropic/claude-haiku-5.5 |
| BLUE_WHALE_MIN_SCORE | Minimum retrieval score | 0.25; offline CI uses 0.30 |
| BLUE_WHALE_EVAL_RESULTS | Evaluation output directory | evals/results |
| BLUE_WHALE_USAGE_LOG | Model usage log | logs/usage.jsonl |
| BLUE_WHALE_ANSWER_LOG | Answer outcome log | logs/answers.jsonl |
| BLUE_WHALE_TOOL_LOG | Tool audit log | logs/tools.jsonl |
| BLUE_WHALE_DRIFT_LOG | Drift detection log | logs/drift.jsonl |
| BLUE_WHALE_VERBOSE | Print usage diagnostics when set to 1 | Disabled |

## Pending Lab 8 router integration

The following configuration belongs to the proposed
combined Lab 6-8 implementation in PR #83.

| Variable | Purpose | Proposed code default |
|---|---|---|
| BLUE_WHALE_ROUTER_PRIMARY | Primary router model | baidu/ernie-5.5-flash-preview:free |
| BLUE_WHALE_ROUTER_FALLBACK | Fallback router model | nvidia/nemotron-3.5-super-vl:free |
| BLUE_WHALE_ROUTER_LOG | Router telemetry | logs/router.jsonl |

The router variables do not configure the independent
judge, embeddings or streaming model gateway.

## Live verification

Model identifiers above document code defaults.
They do not establish current provider availability,
model capabilities or pricing.

Successful remote live evaluation remains outstanding.
The golden-live workflow is temporarily disabled to
avoid further unsuccessful API requests.

Do not enable live execution without operator approval.

## Credential and data safety

- Never commit API keys or populated .env files.
- Use GitHub Actions secrets for remote live evaluation.
- Keep runtime logs outside version control.
- Rebuild the retrieval index when the embedding model
  changes.
- Do not include confidential inputs in evaluation reports.

See docs/privacy.md for retention and deletion controls.
