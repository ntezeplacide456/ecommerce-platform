from celery import shared_task
from django.core.cache import cache
from django.utils import timezone

from apps.campaigns.models import Campaign
from apps.promotions.models import Promotion


@shared_task(bind=True, autoretry_for=(Exception,), retry_backoff=True, max_retries=3)
def synchronize_promotion_states(self):
    now = timezone.now()
    activated = Promotion.objects.filter(
        status=Promotion.Status.SCHEDULED, starts_at__lte=now, ends_at__gt=now
    ).update(status=Promotion.Status.ACTIVE)
    expired = Promotion.objects.filter(
        status__in=[Promotion.Status.ACTIVE, Promotion.Status.SCHEDULED], ends_at__lte=now
    ).update(status=Promotion.Status.EXPIRED)
    cache.delete("pricing:public:promotions:v1")
    return {"activated": activated, "expired": expired}


@shared_task(bind=True, autoretry_for=(Exception,), retry_backoff=True, max_retries=3)
def synchronize_campaign_states(self):
    now = timezone.now()
    activated = Campaign.objects.filter(
        status=Campaign.Status.SCHEDULED, starts_at__lte=now, ends_at__gt=now
    ).update(status=Campaign.Status.ACTIVE)
    expired = Campaign.objects.filter(
        status__in=[Campaign.Status.ACTIVE, Campaign.Status.SCHEDULED], ends_at__lte=now
    ).update(status=Campaign.Status.EXPIRED)
    cache.delete("pricing:public:campaigns:v1")
    return {"activated": activated, "expired": expired}
