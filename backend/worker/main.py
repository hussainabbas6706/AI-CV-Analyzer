"""RabbitMQ worker bootstrap for asynchronous CV processing."""

import asyncio
import logging

import aio_pika

from app.config import get_settings


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def run() -> None:
    """Connect to RabbitMQ and declare the future CV-processing queue."""
    settings = get_settings()
    connection = await aio_pika.connect_robust(settings.rabbitmq_url)

    async with connection:
        channel = await connection.channel()
        await channel.set_qos(prefetch_count=1)
        await channel.declare_queue(settings.processing_queue, durable=True)
        logger.info("Worker connected and waiting on queue '%s'", settings.processing_queue)
        await asyncio.Future()


if __name__ == "__main__":
    asyncio.run(run())
