import logging


class RequestContextFilter(logging.Filter):
    def filter(self, record):
        record.request_id = getattr(record, "request_id", "-")
        record.duration_ms = getattr(record, "duration_ms", "-")
        return True
