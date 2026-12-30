import uuid

from django.shortcuts import get_object_or_404
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.authorization.services import has_business_permission
from apps.businesses.models import Business
from apps.idempotency.services import complete_idempotency_record, get_or_create_idempotency_record
from apps.products.models import Product

from .models import ProductMedia
from .tasks import process_product_media

ALLOWED_IMAGE_TYPES = {"image/jpeg", "image/png", "image/webp"}
ALLOWED_VIDEO_TYPES = {"video/mp4", "video/webm"}
MAX_IMAGE_SIZE = 10 * 1024 * 1024
MAX_VIDEO_SIZE = 250 * 1024 * 1024


class MediaUploadView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, business_id, product_id):
        business = get_object_or_404(Business, pk=business_id)
        product = get_object_or_404(Product, pk=product_id, business=business)
        if not has_business_permission(request.user, business, "media.upload"):
            raise PermissionDenied("Not authorized to upload media.")
        key = request.headers.get("Idempotency-Key")
        record = (
            get_or_create_idempotency_record(
                request=request,
                business=business,
                key=key,
                payload=request.data,
            )
            if key
            else None
        )
        if record and record.status == "COMPLETED":
            return Response(record.response_body, status=record.response_status)
        mime_type = request.data.get("mime_type", "").lower()
        file_size = int(request.data.get("file_size", 0))
        if mime_type in ALLOWED_IMAGE_TYPES:
            media_type = ProductMedia.MediaType.IMAGE
            if file_size > MAX_IMAGE_SIZE:
                raise ValidationError({"file_size": "Image exceeds the upload size limit."})
        elif mime_type in ALLOWED_VIDEO_TYPES:
            media_type = ProductMedia.MediaType.VIDEO
            if file_size > MAX_VIDEO_SIZE:
                raise ValidationError({"file_size": "Video exceeds the upload size limit."})
        else:
            raise ValidationError({"mime_type": "Unsupported media MIME type."})
        filename = f"{business.id}/{product.id}/{uuid.uuid4().hex}"
        media = ProductMedia.objects.create(
            product=product,
            media_type=media_type,
            storage_key=filename,
            mime_type=mime_type,
            file_size=file_size,
            alt_text=request.data.get("alt_text", "")[:300],
            caption=request.data.get("caption", "")[:500],
        )
        process_product_media.delay(str(media.id))
        body = {
            "id": str(media.id),
            "storage_key": media.storage_key,
            "processing_status": media.processing_status,
        }
        complete_idempotency_record(record, 201, body)
        return Response(body, status=201)
