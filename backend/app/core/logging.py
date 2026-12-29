import logging
import sys


class RequestLogFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        from app.core.request_context import get_request_id

        record.request_id = get_request_id()
        return True


def configure_logging() -> None:
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(
        logging.Formatter(
            "%(asctime)s %(levelname)s request_id=%(request_id)s %(name)s %(message)s"
        )
    )
    handler.addFilter(RequestLogFilter())

    root = logging.getLogger()
    root.handlers.clear()
    root.addHandler(handler)
    root.setLevel(logging.INFO)
