# AI evaluation platform

[![Tests](https://github.com/tomsolisesp/ai-evaluation-platform/actions/workflows/tests.yml/badge.svg?branch=codex%2Fportfolio-improvements-2026-12-07)](https://github.com/tomsolisesp/ai-evaluation-platform/actions/workflows/tests.yml)

A local evaluation workbench for comparing configured language models on the same cases. It records responses, exact-match and expected-text checks, latency, provider-reported tokens, optional cost estimates and errors. SQLite retains runs for the dashboard and JSON API.

## Run

```bash
python3.11 -m venv .venv
. .venv/bin/activate
pip install -r requirements-dev.txt
python -m pytest -q
uvicorn evaluation.api:app --host 127.0.0.1 --port 8000
```

Open localhost:8000; API documentation is at `/docs`. Start a local OpenAI-compatible model endpoint separately. Set `EVALUATION_ENDPOINT`, `EVALUATION_MODELS` (comma-separated names) and optionally `EVALUATION_API_KEY`. Models must be configured by the operator; requests cannot choose arbitrary endpoint URLs. No paid calls run unless you configure and invoke them.

## Metrics

Cases contain unique `id`, `prompt` and `expected` text. An error is recorded separately from an incorrect answer. Missing provider token counts and unknown costs remain `null`. Set `EVALUATION_PRICES` to JSON such as `{"model":{"input_per_million":1,"output_per_million":2,"as_of":"YYYY-MM-DD"}}` using independently verified prices. These example rates are illustrative, not current provider prices. Costs exclude cached-token discounts and other provider-specific billing.

## Architecture

```mermaid
flowchart LR
 A[Cases and configured models] --> B[Sequential evaluator]
 B --> C[OpenAI-compatible endpoint]
 C --> D[Response checks and usage]
 D --> E[SQLite run records]
 E --> F[Dashboard and JSON API]
```

Run comparisons are sequential and synchronous; up to 100 cases and five configured models. This is a local portfolio app, not a hosted multi-tenant service. Authentication, job queues, budgets and quotas are required before public hosting. Run records contain prompts and responses; use non-sensitive evaluation data. Exact string metrics are unsuitable as the only quality measure for open-ended tasks.

Docker: `docker build -t ai-evaluation .`, then `docker run --rm -p 127.0.0.1:8000:8000 -v evaluation-data:/data ai-evaluation`. Configure a reachable model endpoint for the container. The included tests use controlled providers; a separate real-model report identifies any live demonstration.

## Recorded demonstration

`reports/local-qwen.json` records three real calls to a local Qwen model, with provider token usage and measured latency. All three exact-match checks passed; costs remain unknown (`null`). This is a small single-model smoke demonstration, not a representative benchmark. Multi-model attribution, differing answers and provider failures are covered by controlled tests.

## Browser demonstration

![Live local evaluation captured in Chrome](docs/demo.png)

The browser submitted an arithmetic case to the configured local Qwen endpoint, displayed its exact-match result, provider tokens and measured latency, and saved the run to SQLite. Unknown costs remained unknown.
