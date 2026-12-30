import json
from typing import Any

import aio_pika
from aio_pika import DeliveryMode, ExchangeType, Message
from aio_pika.abc import AbstractChannel

from app.config import get_settings


async def declare_processing_queues(
    channel: AbstractChannel,
    *,
    main_queue_name: str,
    retry_queue_name: str,
    dead_letter_queue_name: str,
    retry_delay_seconds: int,
) -> None:
    dead_letter_exchange = await channel.declare_exchange(
        f"{main_queue_name}.dlx",
        ExchangeType.DIRECT,
        durable=True,
    )
    dead_letter_queue = await channel.declare_queue(
        dead_letter_queue_name,
        durable=True,
    )
    await dead_letter_queue.bind(
        dead_letter_exchange,
        routing_key=dead_letter_queue_name,
    )

    retry_queue = await channel.declare_queue(
        retry_queue_name,
        durable=True,
        arguments={
            "x-message-ttl": retry_delay_seconds * 1000,
            "x-dead-letter-exchange": "",
            "x-dead-letter-routing-key": main_queue_name,
        },
    )
    await channel.declare_queue(
        main_queue_name,
        durable=True,
        arguments={
            "x-dead-letter-exchange": dead_letter_exchange.name,
            "x-dead-letter-routing-key": dead_letter_queue_name,
        },
    )


async def publish_json(*, queue_name: str, payload: dict[str, Any]) -> None:
    settings = get_settings()
    connection = await aio_pika.connect_robust(settings.rabbitmq_url)

    async with connection:
        channel = await connection.channel()
        settings = get_settings()
        await declare_processing_queues(
            channel,
            main_queue_name=queue_name,
            retry_queue_name=settings.processing_retry_queue,
            dead_letter_queue_name=settings.processing_dead_letter_queue,
            retry_delay_seconds=settings.processing_retry_delay_seconds,
        )
        queue = await channel.get_queue(queue_name)
        await channel.default_exchange.publish(
            Message(
                body=json.dumps(payload).encode("utf-8"),
                delivery_mode=DeliveryMode.PERSISTENT,
                content_type="application/json",
            ),
            routing_key=queue.name,
        )
