"""APScheduler container for polling connected Gmail accounts every 5 minutes."""

import asyncio
import logging

from apscheduler.schedulers.asyncio import AsyncIOScheduler

from app.config import get_settings
from app.db.session import get_session_factory
from app.services.gmail_sync_service import sync_all_active_accounts

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def run_sync_job() -> None:
    session_factory = get_session_factory()
    try:
        totals = await sync_all_active_accounts(session_factory)
        logger.info("Gmail sync completed: %s", totals)
    except Exception:
        logger.exception("Scheduled Gmail sync failed")


async def main() -> None:
    settings = get_settings()
    interval = max(1, settings.gmail_poll_interval_minutes)
    scheduler = AsyncIOScheduler()
    scheduler.add_job(
        run_sync_job,
        trigger="interval",
        minutes=interval,
        max_instances=1,
        coalesce=True,
        id="gmail_sync",
    )
    scheduler.start()
    logger.info("Scheduler started; polling Gmail every %s minute(s)", interval)
    try:
        await asyncio.Future()
    finally:
        scheduler.shutdown(wait=False)


if __name__ == "__main__":
    asyncio.run(main())
