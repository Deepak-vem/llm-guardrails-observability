# Architecture — LLM Guardrails & Observability

## Overview
PII redaction, prompt-injection detection, policy decisions, and latency/token/cost telemetry for LLM applications.

Pipeline: User prompt → PII redaction → Injection detection → Policy decision → Trace + metrics → Safe prompt / block.

## Layers
| Layer | Module | Responsibility |
|---|---|---|
| Core | `src/llm_guardrails/core.py` | Pure, deterministic domain logic. No I/O, no network, no globals. |
| Service | `src/llm_guardrails/service.py` | Input validation, orchestration, aggregate reporting, structured errors. |
| CLI adapter | `src/llm_guardrails/cli.py` | `health` / `demo` / `run` / `serve` commands, JSON file/stdin/stdout. |
| HTTP adapter | `src/llm_guardrails/api.py` | Stdlib `ThreadingHTTPServer`; `/health`, `/api/info`, `/api/run`. |
| Cross-cutting | `config.py`, `logging_config.py` | Env/JSON configuration with validation; JSON structured logs to stderr. |

## Request flow
1. Adapter (CLI or HTTP) parses JSON and enforces size/shape limits.
2. Service layer validates every field and raises `ValidationError` with a precise message.
3. Core functions compute the result deterministically.
4. Adapter serialises a structured JSON response; failures map to CLI exit code 2 or HTTP 400/404/413/500.

## Extension points
- **Providers:** add LLM, embedding, vector-store, or cloud adapters behind the service layer; the core and tests stay unchanged.
- **Web framework:** replace `api.py` with FastAPI/Flask for OpenAPI, auth and async throughput.
- **Persistence/queues:** wrap `run_payload` in a worker (Celery/RQ/SQS) for batch or scheduled execution.
- **Observability:** JSON logs are ready for CloudWatch, Datadog, Loki, or ELK ingestion.

## Non-goals
No bundled secrets, no paid-service dependency, and no fabricated benchmark
claims. Sample data is illustrative.
