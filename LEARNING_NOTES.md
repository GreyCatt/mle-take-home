# Database connection lifecycle

Open one connection in the consumer and pass it to `process_message(connection,
message_id, body)` for each message. Close it when the consumer stops. Connections
use autocommit so they do not leave an implicit transaction open between messages;
processing explicitly starts a transaction for each message. Acknowledge only after
processing returns successfully. Database failures must propagate for retry; a
broken connection must be replaced before retrying.

```python
with get_connection() as connection:
    # The future consumer's message loop belongs here.
    result = process_message(connection, message_id, body)
```

## Connection pooling — revisit when adding concurrency

A pool maintains a bounded set of reusable connections. Each concurrent worker or
API request borrows a connection and returns it after its transaction. Consider
`psycopg_pool` when adding concurrent consumers or API requests; do not share a
single transaction across workers. Bound pool size to the database's connection
budget and configure acquisition timeouts and connection health checks. A pool
does not make failed transactions safe to retry automatically; keep message
processing idempotent and acknowledge only after commit.
