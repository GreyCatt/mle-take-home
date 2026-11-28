import asyncio
import json

import aio_pika


async def main():
    connection = await aio_pika.connect_robust(
        "amqp://guest:guest@127.0.0.1:5672/"
    )

    event = {
        "type": "company-upserted",
        "registrationNumber": "TEST-QUEUE-001",
        "updatedAt": "2026-11-28T12:00:00+08:00",
        "data": {
            "companyName": "Queue Practice Bakery",
            "natureOfBusiness": "Produces bread and pastries",
            "state": "Selangor",
            "industry": "Food & Beverage",
        },
    }

    async with connection:
        channel = await connection.channel()
        await channel.default_exchange.publish(
            aio_pika.Message(
                body=json.dumps(event).encode("utf-8"),
                message_id="TEST-QUEUE-MESSAGE-001",
                content_type="application/json",
                delivery_mode=aio_pika.DeliveryMode.PERSISTENT,
            ),
            routing_key="company-events",
        )

    print("Published")


if __name__ == "__main__":
    asyncio.run(main())