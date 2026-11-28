# Design

## Scope and architecture

The service recommends companies by the meaning of their nature-of-business descriptions. The supplied producer publishes feed lines to the durable `company-events` queue. A sequential Python consumer validates and normalizes each event, generates a local embedding, and writes Postgres. FastAPI serves nearest neighbours using pgvector inside Postgres.

The model is loaded once by the consumer. API requests only query stored vectors, keeping model inference off the request path. The solution uses explicit SQL and small functions accepting cursors; callers control transactions.

## Identity, versions, and assumptions

Registration numbers identify companies. Incoming IDs are stripped of surrounding whitespace and uppercased. Full-feed verification exposed 49 alternate spellings that otherwise became separate records. These variants are assumed to identify the same company. API callers currently need to supply canonical IDs.

`updatedAt` must be an ISO-format timestamp with a timezone. Postgres stores it as `TIMESTAMPTZ`; different timezone representations of the same instant compare equally. Missing, invalid, or timezone-naive timestamps are quarantined because there is no reliable ordering information. No timezone is guessed.

Each accepted event is treated as a complete snapshot, not a partial patch. Missing/null descriptive fields replace earlier values with NULL. Optional descriptive values must be strings or null. Only `company-upserted` events are supported; other event types are preserved as failures.

An atomic upsert inserts a new company or updates all descriptive fields, timestamp, and embedding only when the incoming timestamp is strictly greater than the stored timestamp. Equal timestamps retain the first accepted version, including when payloads differ. This policy is simple but needs an upstream tie-break rule for conflicting equal-time updates.

Embedding computation occurs before opening the write transaction. The final SQL timestamp condition protects against stale writes even if an older computation finishes later. Description and embedding are saved together. Missing/blank descriptions produce NULL embeddings, clearing a prior embedding when a newer event removes its description.

## Delivery and failures

RabbitMQ delivers at least once. The consumer acknowledges only after processing has committed. A crash after commit but before acknowledgement can cause redelivery; the timestamp rule makes the company write idempotent.

Invalid JSON/events are preserved as original bytes plus error text in `failed_events`. Its primary key is the AMQP message ID, so identical failed messages are preserved once. The supplied producer hashes the raw line to obtain that ID. Message IDs are assumed present as specified in the brief. A failure-store write must commit before acknowledgement. Valid updates are deduplicated by company version rather than a separate processed-message ledger.

The consumer uses prefetch 1 and a fresh database connection per delivery. Operational/interface database errors cause a five-second pause followed by negative acknowledgement with requeue. This avoids immediate retry loops, but currently retries indefinitely with a fixed delay. Other errors, including embedding failures, stop the process without an explicit acknowledgement. Unacknowledged work can be redelivered after the connection closes; a restart is required. Robust RabbitMQ connection handling is provided by aio-pika, but broker-restart behaviour has not been explicitly tested.

## Embeddings and retrieval

The selected baseline is `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`, producing normalized 384-dimensional embeddings on CPU. The feed contains English and Malay, motivating a multilingual baseline rather than assuming English-only descriptions. No training or paid API is involved. The model name is fixed in code; its remote revision is not pinned.

Only nature of business is embedded. Company names may be unrelated to the actual business; state and industry are returned for cards but do not affect ranking. Postgres performs exact cosine-distance search (`<=>`), excludes the source and NULL vectors, and breaks distance ties by registration number. No approximate index or relevance cutoff is used. Exact search is a straightforward baseline at 2,000 companies; latency has not been benchmarked.

Identical descriptions legitimately yield identical vectors and zero distance. Many repeated descriptions in this synthetic feed make exact-text examples weak evidence of semantic quality. In a controlled check, equivalent English/Malay packaging descriptions scored about 0.912 cosine similarity, versus about 0.118 against a dental clinic. A separate stored-vector bakery check ranked a Malay bakery at distance 0.109 and a dental clinic at 0.896. These are sanity checks, not a representative quality evaluation.

## API decisions

`GET /companies/{registration_number}/similar?limit=5` returns card fields and cosine distance, ordered closest first. Limits are validated from 1 to 50. Unknown sources return 404; a source without an embedding returns 200 with `no_embedding` and an empty list. A successful search with no neighbours returns an empty list with `ready`. Database connection failures return 503. Distance is a ranking measure, not a probability.

Companies without descriptions remain stored and identifiable by the endpoint but cannot participate in vector recommendations. This is an explicit gap against the broad requirement that every company appear in recommendations. I avoid inventing a business description; a documented metadata fallback would be a next step. There is also no general company-detail endpoint.

## Verification performed

- Parameterized inserts and upserts: new, newer, equal, and stale events.
- Valid and malformed messages through RabbitMQ, including repeat delivery.
- Database stopped during processing, then restarted: consumer retried and resumed.
- Full feed: 2,518 lines, 2,429 accepted, 89 rejected; normalized to 2,000 companies.
- Latest-record verifier: zero missing, unexpected, or mismatched company fields/timestamps after normalization and replay. It shares validation/normalization code, so it does not independently validate those decisions.
- Database: 1,961 embeddings, 39 without embeddings; zero nonblank descriptions missing an embedding in the check performed before ID repair. Counts remained 1,961/39 after repair.
- A full-feed replay before ID normalization produced an unchanged fingerprint of stored canonical rows. After normalization, replay plus field comparison verified the corrected latest state; a new post-normalization fingerprint test has not been recorded.
- API checks: 200 with limit 1 and source excluded; 404 for unknown source; 422 for limits 0 and 51; 200 `no_embedding` for SYN-001869.

Checks were manual scripts and live requests, not a comprehensive automated suite. No fresh-machine startup rehearsal or API latency benchmark has been completed. Practice records use TEST-* IDs and are excluded by the feed verifier but can appear in recommendations.

## Handling 10x volume

Measure ingestion throughput, queue lag, and query latency before choosing optimizations. First improvements would be a connection pool, avoiding repeated inference for unchanged descriptions, and batching embeddings. Synchronous inference/database calls currently block the consumer's async loop; move them to a bounded worker pool or dedicated worker processes to preserve broker responsiveness.

Keep the final conditional upsert when adding workers. Cache embeddings by description plus model revision. For retrieval, benchmark exact search at 20,000 companies before adding HNSW; compare approximate recall with exact results. The current query shape would also need review to ensure any index is used. Add monitoring for queue age, retries, quarantined messages, embedding failures, inference time, and API latency.

## Remaining work

- Metadata fallback for companies without descriptions and a policy for incomplete cards.
- Labeled English/Malay recommendation examples, precision-at-k evaluation, and investigation of unrelated tail results before choosing a cutoff.
- Environment-based connection settings, pooled connections, persistent deployment volumes, and health/readiness endpoints.
- Bounded retry/backoff policy, embedding recovery, and operational replay tooling for quarantined records.
- Automated integration tests, including broker restarts, commit-before-ack crashes, and concurrent versions.
- Model revision/version tracking and a safe re-embedding migration when models change, equal timestamps currently prevent a simple replay from refreshing vectors.
- Remove development smoke-check records before final evaluation and verify clean startup instructions.
- Labeling English and Malay for better clarity.

## AI assistance
ChatGPT was used throughout as a learning mentor and coding assistant: explaining queues, transactions, embeddings, and SQL, proposing code snippets, inspecting/debugging files, setting up the initial local environment and schema, making requested cursor/caller fixes; running selected checks, and drafting the initial README and design document from the code and observed results. Much of the implementation was entered and exercised interactively by said candidate using that guidance. This was substantial assistance, not just proofreading. No LLM or paid API is called by the recommendation service itself.
## Time spent

Recorded working sessions (Malaysia time, UTC+08:00):

| Date | Session | Duration |
|---|---|---:|
| 2026-11-26 | 10:40-11:00 | 20 minutes |
| 2026-11-28 | 09:48-10:48 | 60 minutes |
| 2026-11-28 | 12:41-13:00 | 19 minutes |
| 2026-11-28 | 17:00-17:32 | 32 minutes |
| 2026-11-28 | 19:19-19:34 | 15 minutes |
| 2026-11-28 | 22:08-22:25 | 17 minutes |
| **Total through 2026-11-28 22:25** | | **163 minutes (2 hours 43 minutes)** |

Breaks between these sessions are excluded. It conservatively includes initial setup time, setup was not separately timed. 3 hours 17 minutes remain of the total.
