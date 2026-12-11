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

## Lab 8 router configuration

The following variables configure the router merged
into main through PR #83.

| Variable | Purpose | Code default |
|---|---|---|
| BLUE_WHALE_ROUTER_PRIMARY | Primary router model | nvidia/nemotron-3.5-super-vl:free |
| BLUE_WHALE_ROUTER_FALLBACK | Fallback router model | meta/muse-ember-1.1:free |
| BLUE_WHALE_ROUTER_LOG | Router telemetry | logs/router.jsonl |

The router variables do not configure the independent
judge, embeddings or streaming model gateway.

## Live verification

Model identifiers above document code defaults.
They do not establish current provider availability,
model capabilities or pricing.

### Approved live configuration

The team uses the following explicit model overrides
for controlled live verification:

| Purpose | Model |
|---|---|
| Generation | openai/gpt-4o-mini |
| Embeddings | openai/text-embedding-3-small |
| Independent judge | google/gemini-2.5-flash-lite |

All three models were exercised in local live evaluations
on December 11, 2026.

The structured grounding implementation achieved 7/10
against the unchanged 0.70 golden threshold in one
local live run.

For an authorized local live evaluation:

    export BLUE_WHALE_OFFLINE=0
    export BLUE_WHALE_MIN_SCORE=0.30
    export BLUE_WHALE_MODEL=openai/gpt-4o-mini
    export BLUE_WHALE_EMBED_MODEL=openai/text-embedding-3-small
    export BLUE_WHALE_JUDGE_MODEL=google/gemini-2.5-flash-lite
    unset BLUE_WHALE_ROUTER_PRIMARY
    unset BLUE_WHALE_ROUTER_FALLBACK

Configure OPENROUTER_API_KEY securely in the process
environment before making live requests.

These overrides do not change the existing free-only
Lab 8 router policy.

### Remote live execution

The golden-live workflow uses manual workflow_dispatch
only and executes its job on main only.

Ordinary push and pull-request CI remains offline.
Paid live evaluations are not triggered automatically.

An authorized operator must explicitly initiate each
live evaluation and monitor provider expenditure.

Remote live evaluation on December 11, 2026 passed 7/10.
[Run 48681875571](https://github.com/anaBalukha/Blue_Whale/actions/runs/48681875571).
Provider availability can change; the free router remains separate.

Live evaluation artifacts contain answers and judge
results. Use only approved synthetic project inputs
and preserve independent human-review blindness.

## Credential and data safety

- Never commit API keys or populated .env files.
- Use GitHub Actions secrets for remote live evaluation.
- Keep runtime logs outside version control.
- Rebuild the retrieval index when the embedding model
  changes.
- Do not include confidential inputs in evaluation reports.

See docs/privacy.md for retention and deletion controls.
