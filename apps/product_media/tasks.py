from celery import shared_task

from apps.product_media.models import ProductMedia


@shared_task(bind=True, autoretry_for=(Exception,), retry_backoff=True, max_retries=3)
def process_product_media(self, media_id):
    media = ProductMedia.objects.select_related("product").filter(pk=media_id).first()
    if not media:
        return
    media.processing_status = ProductMedia.ProcessingStatus.PROCESSING
    media.save(update_fields=["processing_status"])
    media.processing_status = ProductMedia.ProcessingStatus.READY
    media.save(update_fields=["processing_status"])


@shared_task
def cleanup_failed_product_media():
    return ProductMedia.objects.filter(
        processing_status=ProductMedia.ProcessingStatus.FAILED
    ).delete()[0]
