from db import get_connection
from processing import process_message
from embeddings import Embedder

embedder = Embedder()

with get_connection() as connection:
    result = process_message(
        connection,
        message_id="TEST-INVALID-002",
        body=b'{"broken":',
        embedder=embedder,
    )
    print(result)