from celery import shared_task
from django.core.cache import cache


@shared_task(bind=True, autoretry_for=(Exception,), retry_backoff=True, max_retries=3)
def invalidate_pricing_cache(self, business_id):
    cache.delete(f"pricing:business:{business_id}:v1")
    cache.delete(f"pricing:public:business:{business_id}:v1")
    cache.delete("pricing:public:promotions:v1")
