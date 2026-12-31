import uuid

from django.core.files.storage import default_storage
from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.authorization.services import has_business_permission
from apps.businesses.models import Business
from apps.products.models import Product

from .models import ProductMedia

ALLOWED_IMAGE_TYPES = {"image/jpeg", "image/png", "image/webp"}
MAX_IMAGE_SIZE = 10 * 1024 * 1024


def _media_payload(media):
    return {
        "id": str(media.id),
        "url": media.url,
        "alt_text": media.alt_text,
        "caption": media.caption,
        "is_primary": media.is_primary,
        "sort_order": media.sort_order,
        "processing_status": media.processing_status,
    }


class MediaUploadView(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    def get_product(self, request, business_id, product_id):
        business = get_object_or_404(Business, pk=business_id)
        product = get_object_or_404(Product, pk=product_id, business=business)
        return business, product

    def get(self, request, business_id, product_id):
        business, product = self.get_product(request, business_id, product_id)
        if not has_business_permission(request.user, business, "media.view"):
            raise PermissionDenied("Not authorized to view product media.")
        media = ProductMedia.objects.filter(product=product).order_by("-is_primary", "sort_order", "created_at")
        return Response([_media_payload(item) for item in media])

    def post(self, request, business_id, product_id):
        business, product = self.get_product(request, business_id, product_id)
        if not has_business_permission(request.user, business, "media.upload"):
            raise PermissionDenied("Not authorized to upload media.")
        uploaded = request.FILES.get("file")
        if uploaded is None:
            raise ValidationError({"file": "Choose an image file to upload."})
        mime_type = (uploaded.content_type or "").lower()
        if mime_type not in ALLOWED_IMAGE_TYPES:
            raise ValidationError({"file": "Only JPEG, PNG and WebP images are supported."})
        if uploaded.size > MAX_IMAGE_SIZE:
            raise ValidationError({"file": "Images must not exceed 10 MB."})

        key = f"business-media/{business.id}/{product.id}/{uuid.uuid4().hex}"
        saved_key = default_storage.save(key, uploaded)
        make_primary = str(request.data.get("is_primary", "")).lower() in {"1", "true", "on"}
        try:
            with transaction.atomic():
                if make_primary:
                    ProductMedia.objects.filter(product=product, is_primary=True).update(is_primary=False)
                media = ProductMedia.objects.create(
                    product=product,
                    media_type=ProductMedia.MediaType.IMAGE,
                    storage_key=saved_key,
                    mime_type=mime_type,
                    file_size=uploaded.size,
                    alt_text=(request.data.get("alt_text") or "")[:300],
                    caption=(request.data.get("caption") or "")[:500],
                    is_primary=make_primary or not ProductMedia.objects.filter(product=product).exists(),
                    processing_status=ProductMedia.ProcessingStatus.READY,
                )
        except Exception:
            default_storage.delete(saved_key)
            raise
        return Response(_media_payload(media), status=201)


class MediaDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def delete(self, request, business_id, product_id, media_id):
        business = get_object_or_404(Business, pk=business_id)
        product = get_object_or_404(Product, pk=product_id, business=business)
        if not has_business_permission(request.user, business, "media.delete"):
            raise PermissionDenied("Not authorized to delete product media.")
        media = get_object_or_404(ProductMedia, pk=media_id, product=product)
        was_primary = media.is_primary
        storage_key = media.storage_key
        media.delete()
        if default_storage.exists(storage_key):
            default_storage.delete(storage_key)
        if was_primary:
            replacement = product.media.order_by("sort_order", "created_at").first()
            if replacement:
                replacement.is_primary = True
                replacement.save(update_fields=["is_primary"])
        return Response(status=204)
