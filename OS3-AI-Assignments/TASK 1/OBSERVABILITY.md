# Observability Strategy — LLM Application Logging & Monitoring

## 1. Objective
Give an LLM-based application enough visibility to answer, at any time:
- What was asked, and what came back?
- How long did each call take?
- Roughly how many tokens (and therefore cost) did it use?
- Did it succeed or fail, and why?

This is done without needing a heavy external monitoring stack — everything
here runs on a laptop with plain Python logging, and can be pointed at a
real observability platform later with almost no code changes.

## 2. What is captured on every LLM call
Each call to the LLM produces one structured JSON log record with these fields:

| Field                  | Purpose |
|-------------------------|---------|
| `timestamp`             | UTC ISO-8601 time of the call — enables time-series analysis |
| `request_id`            | Short unique ID per call — lets you trace a single request through logs |
| `model`                 | Which model was used — useful once you test multiple models |
| `mode`                  | `mock` or `live` — so test traffic is never confused with real traffic |
| `prompt_preview`        | First 120 chars of the prompt (not the full prompt — see §5 Privacy) |
| `prompt_length_chars`   | Full prompt length, for volume analysis |
| `response_preview`      | First 120 chars of the response |
| `response_length_chars` | Full response length |
| `latency_ms`            | Wall-clock time for the call, in milliseconds |
| `tokens_input`          | Input tokens (exact, from API `usage` field when live; heuristic estimate in mock mode) |
| `tokens_output`         | Output tokens (same as above) |
| `tokens_total`          | Sum of input + output, useful for approximate cost tracking |
| `status`                | `success` or `error` |
| `error`                 | Error message if the call failed, else `null` |

## 3. Why structured (JSON) logging instead of plain text
- **Machine-parseable**: every line is valid JSON, so it can be piped into
  `jq`, loaded into pandas, or shipped to a log platform (ELK / Grafana Loki /
  Datadog / CloudWatch Logs) without writing a custom parser.
- **Consistent schema**: every record has the same fields, so aggregations
  (avg latency, error rate, tokens per day) are simple queries, not regex.
- **Two outputs, one source of truth**: the same call produces
  - a human-readable line on the console (for local development), and
  - a JSON line in `logs/app.log` (for machines / dashboards),
  via two logging handlers attached to one logger (`logger_config.py`).

## 4. How latency and tokens are tracked
- **Latency**: measured with `time.perf_counter()` immediately before and
  after the API call, converted to milliseconds. This captures the full
  round-trip time including network latency — the number a user actually
  experiences.
- **Tokens**:
  - In **live mode**, the Anthropic API returns exact `usage.input_tokens`
    and `usage.output_tokens` with every response — this is used directly,
    so cost/usage figures are accurate, not guessed.
  - In **mock mode** (no API key), tokens are approximated with a
    "~4 characters per token" heuristic, common for English text. This is
    clearly labeled as an approximation and only used when no real usage
    data is available.

## 5. Privacy / data handling
- Only the **first 120 characters** of prompts and responses are logged
  (`prompt_preview` / `response_preview`), not the full text. This keeps logs
  useful for debugging patterns (what kind of questions, how long, latency)
  without storing full user content indefinitely.
- For a production system, this would be tightened further: redact PII
  patterns (emails, phone numbers, card numbers) before logging, and set a
  retention/rotation policy on `logs/app.log` (e.g. via `logging.handlers.
  RotatingFileHandler` or an external log shipper with a TTL).

## 6. Error handling
Every call is wrapped in a `try/except`. If the API call fails (bad key,
network issue, rate limit, etc.), the failure is:
1. Still timed (latency is recorded even for failures).
2. Logged as a structured record with `status: "error"` and the exception
   message in `error`, at `ERROR` log level — so failures are never silently
   swallowed and show up distinctly from successful calls in any log query.

## 7. How this would scale to production monitoring
This project intentionally uses plain files so it runs anywhere with zero
setup. To go from "logging on a laptop" to "production observability":

1. **Log shipping**: point a log agent (Filebeat, Fluent Bit, Vector) at
   `logs/app.log` and ship to Elasticsearch/OpenSearch, Grafana Loki, or a
   cloud provider's log service.
2. **Dashboards**: build panels for p50/p95/p99 latency, error rate,
   tokens/day, and cost estimate (tokens × price per model).
3. **Alerting**: alert on error rate above a threshold, or latency p95
   above an SLO.
4. **Tracing**: for multi-step/agentic pipelines, extend `request_id` into
   a full trace ID (e.g. OpenTelemetry) so a single user action that
   triggers multiple LLM calls can be viewed as one trace.
5. **Sampling**: at high volume, consider logging 100% of errors but only a
   sample (e.g. 10%) of successful calls' full content, to control storage
   cost while keeping full metrics.

## 8. Files in this project
| File | Role |
|---|---|
| `logger_config.py` | Structured JSON logging setup (file + console handlers) |
| `llm_client.py` | Wraps the LLM API call; measures latency, tracks tokens, logs every call |
| `app.py` | CLI chat application that uses `llm_client` (the "logging-enabled application") |
| `test_app.py` | Automated tests verifying the logging pipeline works, including the error path |
| `requirements.txt` | Python dependencies |
| `.env.example` | Template for your API key |
| `logs/app.log` | Generated at runtime — the structured JSON log output |
