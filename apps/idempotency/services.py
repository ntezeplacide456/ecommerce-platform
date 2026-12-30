import hashlib
import json

from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import APIException

from .models import IdempotencyRecord


class IdempotencyConflict(APIException):
    status_code = 409
    default_detail = "Idempotency conflict."
    default_code = "idempotency_conflict"


def fingerprint_payload(payload):
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


@transaction.atomic
def get_or_create_idempotency_record(*, request, business, key, payload):
    if not key:
        return None
    if len(key) > 128:
        raise IdempotencyConflict(
            {"code": "invalid_idempotency_key", "detail": "Idempotency-Key is too long."}
        )
    endpoint = request.resolver_match.view_name if request.resolver_match else request.path
    fingerprint = fingerprint_payload(payload)
    expires_at = timezone.now() + timezone.timedelta(hours=24)
    defaults = {
        "request_hash": fingerprint,
        "status": IdempotencyRecord.Status.IN_PROGRESS,
        "expires_at": expires_at,
    }
    record, created = IdempotencyRecord.objects.get_or_create(
        key=key,
        actor=request.user,
        business=business,
        method=request.method,
        endpoint=endpoint,
        defaults=defaults,
    )
    if not created:
        if record.expires_at <= timezone.now():
            record.delete()
            return get_or_create_idempotency_record(
                request=request,
                business=business,
                key=key,
                payload=payload,
            )
        if record.request_hash != fingerprint:
            raise IdempotencyConflict(
                {
                    "code": "idempotency_key_conflict",
                    "detail": "The Idempotency-Key was already used for a different request.",
                }
            )
        if record.status == IdempotencyRecord.Status.COMPLETED:
            return record
        if record.status == IdempotencyRecord.Status.IN_PROGRESS:
            raise IdempotencyConflict(
                {
                    "code": "idempotency_in_progress",
                    "detail": "A request with this Idempotency-Key is still in progress.",
                }
            )
    return record


def complete_idempotency_record(record, status_code, response_body):
    if record is None:
        return
    record.status = IdempotencyRecord.Status.COMPLETED
    record.response_status = status_code
    record.response_body = response_body
    record.save(update_fields=["status", "response_status", "response_body", "updated_at"])
