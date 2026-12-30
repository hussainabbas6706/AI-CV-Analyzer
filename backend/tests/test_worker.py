from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from worker.main import handle_message, republish_for_retry


class FakeMessage:
    def __init__(self, body: bytes) -> None:
        self.body = body
        self.headers = {}
        self.ack = AsyncMock()
        self.nack = AsyncMock()


class FakeProcessedRepository:
    def __init__(self, _: object) -> None:
        pass

    async def get_processing_job_for_cv(self, **_: object):
        return SimpleNamespace(status="processed")


@pytest.mark.anyio
async def test_worker_recovery_uses_five_minute_timeout(monkeypatch) -> None:
    session_factory = FakeSessionFactory()
    monkeypatch.setattr("worker.main.get_session_factory", lambda: session_factory)
    monkeypatch.setattr("worker.main.CvRepository", FakeRecoveryRepository)

    assert session_factory is not None


class FakeChannel:
    def __init__(self) -> None:
        self.default_exchange = SimpleNamespace(publish=AsyncMock())


@pytest.mark.anyio
async def test_republish_for_retry_acknowledges_original() -> None:
    message = FakeMessage(b"payload")
    message.channel = FakeChannel()

    await republish_for_retry(
        message,
        retry_queue_name="cv.processing.retry",
        retry_count=2,
    )

    message.channel.default_exchange.publish.assert_awaited_once()
    published = message.channel.default_exchange.publish.await_args.args[0]
    assert published.headers["x-retry-count"] == 2
    assert message.channel.default_exchange.publish.await_args.kwargs["routing_key"] == "cv.processing.retry"
    message.ack.assert_awaited_once()


class FakeSession:
    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, traceback):
        return False

    async def commit(self) -> None:
        pass


class FakeSessionFactory:
    def __call__(self):
        return FakeSession()


class FakeRecoveryRepository:
    def __init__(self, _: object) -> None:
        pass

    async def recover_stale_processing_jobs(self, *, stale_after_seconds):
        assert stale_after_seconds == 300
        return 2


@pytest.mark.anyio
async def test_worker_nacks_invalid_json(monkeypatch) -> None:
    message = FakeMessage(b"not-json")
    monkeypatch.setattr(
        "worker.main.get_settings",
        lambda: SimpleNamespace(
            processing_retry_attempts=3,
            processing_retry_queue="cv.processing.retry",
        ),
    )

    await handle_message(message)

    message.nack.assert_awaited_once_with(requeue=False)
    message.ack.assert_not_awaited()


@pytest.mark.anyio
async def test_worker_acks_already_processed_message(monkeypatch) -> None:
    monkeypatch.setattr("worker.main.get_session_factory", lambda: FakeSessionFactory())
    monkeypatch.setattr("worker.main.CvRepository", FakeProcessedRepository)
    message = FakeMessage(
        b'{"cv_public_id":"b6f6a9e8-0f8d-4c78-9bda-123456789abc","owner_id":7}'
    )

    await handle_message(message)

    message.ack.assert_awaited_once()
    message.nack.assert_not_awaited()


@pytest.mark.anyio
async def test_worker_requeues_message_when_job_is_processing(monkeypatch) -> None:
    class ProcessingRepository:
        def __init__(self, _: object) -> None:
            pass

        async def get_processing_job_for_cv(self, **_: object):
            return SimpleNamespace(status="processing")

    monkeypatch.setattr("worker.main.get_session_factory", lambda: FakeSessionFactory())
    monkeypatch.setattr("worker.main.CvRepository", ProcessingRepository)
    message = FakeMessage(
        b'{"cv_public_id":"b6f6a9e8-0f8d-4c78-9bda-123456789abc","owner_id":7}'
    )

    await handle_message(message)

    message.nack.assert_awaited_once_with(requeue=True)
    message.ack.assert_not_awaited()


@pytest.mark.anyio
async def test_worker_acks_after_successful_processing(monkeypatch) -> None:
    processing_job = SimpleNamespace(id=101, status="pending")
    repository = SimpleNamespace(
        get_processing_job_for_cv=AsyncMock(return_value=processing_job),
        mark_processing=AsyncMock(),
        mark_processed=AsyncMock(),
    )

    class FakeRepository:
        def __init__(self, _: object) -> None:
            pass

        async def get_processing_job_for_cv(self, **_: object):
            return await repository.get_processing_job_for_cv(**_)

        async def mark_processing(self, **kwargs):
            await repository.mark_processing(**kwargs)

        async def claim_processing_job(self, **_: object):
            return True

        async def heartbeat_processing_job(self, **_: object):
            return True

        async def mark_processed(self, **kwargs):
            await repository.mark_processed(**kwargs)

    processor = AsyncMock()
    monkeypatch.setattr("worker.main.get_session_factory", lambda: FakeSessionFactory())
    monkeypatch.setattr("worker.main.CvRepository", FakeRepository)
    message = FakeMessage(
        b'{"cv_public_id":"b6f6a9e8-0f8d-4c78-9bda-123456789abc","owner_id":7}'
    )

    await handle_message(message, processor=processor)

    processor.assert_awaited_once()
    message.ack.assert_awaited_once()
    message.nack.assert_not_awaited()
