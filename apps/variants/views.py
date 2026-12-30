from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.attributes.models import AttributeValue
from apps.audit_logs.services import create_audit_log
from apps.authorization.services import has_business_permission
from apps.businesses.models import Business
from apps.products.models import Product

from .models import ProductVariant, VariantAttributeValue
from .serializers import VariantSerializer


class VariantListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def post(self, request, business_id, product_id):
        business = get_object_or_404(Business, pk=business_id)
        product = get_object_or_404(Product, pk=product_id, business=business)
        if not has_business_permission(request.user, business, "variant.create"):
            raise PermissionDenied("Not authorized to create variants.")
        serializer = VariantSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        attribute_ids = serializer.validated_data.pop("attribute_value_ids", [])
        if ProductVariant.objects.filter(
            product=product, sku=serializer.validated_data["sku"]
        ).exists():
            raise ValidationError({"sku": "Variant SKU already exists."})
        values = list(
            AttributeValue.objects.filter(
                id__in=attribute_ids,
                attribute__business=business,
            ).select_related("attribute")
        )
        if len(values) != len(set(attribute_ids)):
            raise ValidationError(
                {"attribute_value_ids": "Attribute values must belong to this business."}
            )
        business_variant_skus = ProductVariant.objects.filter(
            product__business=business,
            sku=serializer.validated_data["sku"],
        ).exists()
        if business_variant_skus:
            raise ValidationError({"sku": "Variant SKU already exists in this business."})
        variant = ProductVariant.objects.create(product=product, **serializer.validated_data)
        for value in values:
            VariantAttributeValue.objects.create(variant=variant, attribute_value=value)
        existing_signatures = set()
        for existing in ProductVariant.objects.filter(product=product).prefetch_related(
            "attribute_values"
        ):
            existing_signatures.add(
                tuple(
                    sorted(str(item.attribute_value_id) for item in existing.attribute_values.all())
                )
            )
        signature = tuple(sorted(str(value.id) for value in values))
        duplicate_count = sum(1 for item in existing_signatures if item == signature)
        if duplicate_count > 1:
            variant.delete()
            raise ValidationError({"detail": "Duplicate variant combination is not allowed."})
        create_audit_log(
            actor=request.user,
            business=business,
            action="variant.created",
            target=variant,
            new={"sku": variant.sku},
            request=request,
        )
        return Response(VariantSerializer(variant).data, status=201)

    def get(self, request, business_id, product_id):
        business = get_object_or_404(Business, pk=business_id)
        product = get_object_or_404(Product, pk=product_id, business=business)
        if not has_business_permission(request.user, business, "variant.view"):
            raise PermissionDenied("Not authorized to view variants.")
        return Response(
            VariantSerializer(ProductVariant.objects.filter(product=product), many=True).data
        )


class VariantDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def patch(self, request, business_id, product_id, variant_id):
        business = get_object_or_404(Business, pk=business_id)
        product = get_object_or_404(Product, pk=product_id, business=business)
        variant = get_object_or_404(ProductVariant, pk=variant_id, product=product)
        if not has_business_permission(request.user, business, "variant.update"):
            raise PermissionDenied("Not authorized to update variants.")
        serializer = VariantSerializer(variant, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.validated_data.pop("attribute_value_ids", None)
        for field, value in serializer.validated_data.items():
            setattr(variant, field, value)
        variant.save()
        create_audit_log(
            actor=request.user,
            business=business,
            action="variant.updated",
            target=variant,
            new={"sku": variant.sku},
            request=request,
        )
        return Response(VariantSerializer(variant).data)

    def delete(self, request, business_id, product_id, variant_id):
        business = get_object_or_404(Business, pk=business_id)
        product = get_object_or_404(Product, pk=product_id, business=business)
        variant = get_object_or_404(ProductVariant, pk=variant_id, product=product)
        if not has_business_permission(request.user, business, "variant.delete"):
            raise PermissionDenied("Not authorized to delete variants.")
        variant.delete()
        return Response(status=204)
