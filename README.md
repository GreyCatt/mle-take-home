# Company Recommendation Service

A RabbitMQ consumer embeds company business descriptions into Postgres/pgvector. A FastAPI endpoint returns similar companies using cosine distance. Embeddings are generated locally on CPU; no paid API is used.

See [DESIGN.md](DESIGN.md) for decisions, validation results, and limitations. The original assessment brief is preserved in [ASSESSMENT.md](ASSESSMENT.md).

## Requirements

- Docker Desktop running with Linux containers.
- [uv](https://docs.astral.sh/uv/); it installs the required Python 3.14.
- Internet access for dependency installation and the first model download.

Run commands from the repository root. Instructions below use PowerShell. `just` is not required.

## 1. Install dependencies and start infrastructure

```powershell
uv sync --locked
$env:POSTGRES_PORT = "5433"
docker compose up -d --wait
```

The application currently uses fixed local connection settings:

| Service | Address | Credentials |
|---|---|---|
| Postgres | `127.0.0.1:5433`, database `companies` | `postgres` / `postgres` |
| RabbitMQ AMQP | `127.0.0.1:5672` | `guest` / `guest` |
| RabbitMQ management | http://127.0.0.1:15672 | `guest` / `guest` |

Set `POSTGRES_PORT=5433` whenever running Compose startup commands: the supplied Compose default is 5432, but `db.py` connects to 5433. If these ports are occupied, the application connection settings must also be changed; setting Compose port variables alone does not configure the consumer or API. Credentials are local development defaults.

Apply the schema before starting Python processes:

```powershell
Get-Content -Raw sql/schema.sql |
    docker compose exec -T postgres psql -U postgres -d companies -v ON_ERROR_STOP=1
```

For bash, use `export POSTGRES_PORT=5433` and apply the schema with:

```bash
docker compose exec -T postgres psql -U postgres -d companies -v ON_ERROR_STOP=1 < sql/schema.sql
```

The schema script is safe to rerun. It creates the company and failure tables, enables pgvector, and adds the 384-dimensional embedding column.

## 2. Start the consumer

In one terminal:

```powershell
uv run python consumer.py
```

The first start downloads `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`. Later starts use the local model cache. The consumer defaults to CPU and loads the model once per process. Wait for `Waiting for messages...`.

## 3. Publish the feed

In another terminal:

```powershell
uv run python -m producer.publish
```

This sends all 2,518 feed lines. The producer exits when publishing finishes; the consumer remains running. Its output is `updated`, `skipped`, or `failed` (invalid input preserved in the failure table).

Check that ingestion has drained:

```powershell
docker compose exec rabbitmq rabbitmqctl list_queues name messages_ready messages_unacknowledged
```

Wait for both counts on `company-events` to reach zero. Replaying the feed is supported; older/equal company versions are skipped and duplicate failure records are ignored.

## 4. Start the API

In another terminal:

```powershell
uv run uvicorn api:app --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000/docs, or request:

```powershell
Invoke-RestMethod "http://127.0.0.1:8000/companies/SYN-001777/similar?limit=5" |
    ConvertTo-Json -Depth 5
```

Use canonical uppercase registration numbers without surrounding spaces. Responses contain the source ID, a status, and recommendation cards with registration number, company name, industry, state, and cosine distance (lower is closer).

| Case | Response |
|---|---|
| Existing source with embedding | `200`, `status: ready`, ranked recommendations |
| Existing source without embedding | `200`, `status: no_embedding`, empty recommendations |
| Existing source with no eligible neighbours | `200`, `status: ready`, empty recommendations |
| Unknown source | `404` |
| Limit outside 1-50, or invalid integer | `422` |
| Database connection unavailable | `503` |

The API reads stored embeddings and does not load a model. It has no authentication and is intended for local assessment use.

## Verification

After the full feed drains:

```powershell
uv run python verify_feed.py
```

Expected: 2,429 accepted lines, 89 rejected lines, 2,000 normalized company IDs, and zero missing, unexpected, or mismatched company records. This compares latest accepted source fields and timestamps with Postgres; it reuses the application's validation/normalization and does not independently assess those policies or vector quality.

```powershell
docker compose exec postgres psql -U postgres -d companies -c "SELECT COUNT(*) AS companies, COUNT(embedding) AS with_embeddings FROM companies WHERE registration_number LIKE 'SYN-%';"
docker compose exec postgres psql -U postgres -d companies -c "SELECT error, COUNT(*) FROM failed_events GROUP BY error ORDER BY COUNT(*) DESC;"
```

Observed company/embedding counts are 2,000 / 1,961. Failure rows are deduplicated by message ID, so their count is not the rejected-line count.

The `*_check.py` files are manual learning/smoke-check scripts, not an automated test suite. Some create `TEST-*` records. Those records can appear in recommendations; use a fresh assessment database for evaluation without practice records. The verifier filters to `SYN-*` IDs.

## Stop or reset

Stop Python processes with Ctrl+C. To stop infrastructure without deleting containers:

```powershell
docker compose stop
```

**Destructive reset:** the following removes this Compose project's containers and data volumes. Only use it when you intend to discard the local assessment data:

```powershell
docker compose down -v
$env:POSTGRES_PORT = "5433"
docker compose up -d --wait
```

Reapply the schema, restart the consumer, and publish the feed after a reset. The supplied Compose file does not configure named persistent volumes; do not rely on container recreation retaining the database.
