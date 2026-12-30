from celery import shared_task
from django.utils import timezone

from .models import IdempotencyRecord


@shared_task
def cleanup_expired_idempotency_records():
    return IdempotencyRecord.objects.filter(expires_at__lte=timezone.now()).delete()[0]
