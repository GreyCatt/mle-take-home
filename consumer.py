import asyncio
import aio_pika
import psycopg
from db import get_connection
from processing import process_message
from embeddings import Embedder

embedder = Embedder()


async def main():
    rabbit = await aio_pika.connect_robust(
        "amqp://guest:guest@127.0.0.1:5672/"
    )
    print("Connected to RabbitMQ", flush=True)

    async with rabbit:
        channel = await rabbit.channel()
        await channel.set_qos(prefetch_count=1)

        queue = await channel.declare_queue(
            "company-events",
            durable=True,
        )

        async with queue.iterator() as messages:
            print("Waiting for messages...", flush=True)

            async for message in messages:
                try:
                    with get_connection() as connection:
                        result = process_message(
                            connection,
                            message.message_id,
                            message.body,
                            embedder
                        )
                except (psycopg.OperationalError, psycopg.InterfaceError) as error:
                    print(f"Database unavailable: {error}", flush=True)
                    await asyncio.sleep(5)
                    await message.nack(requeue=True)
                    continue

                await message.ack()
                print(message.message_id, result, flush=True)


if __name__ == "__main__":
    asyncio.run(main())