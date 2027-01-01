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
        if product.product_type != Product.ProductType.VARIABLE:
            raise ValidationError({"product": "Variants can only be added to variable products."})
        if not has_business_permission(request.user, business, "variant.create"):
            raise PermissionDenied("Not authorized to create variants.")

        serializer = VariantSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        validated = dict(serializer.validated_data)
        attribute_ids = validated.pop("attribute_value_ids", [])
        values = list(
            AttributeValue.objects.filter(
                id__in=attribute_ids, attribute__business=business
            ).select_related("attribute")
        )
        if len(values) != len(set(attribute_ids)):
            raise ValidationError(
                {"attribute_value_ids": "Attribute values must belong to this business."}
            )
        attributes = [value.attribute_id for value in values]
        if len(attributes) != len(set(attributes)):
            raise ValidationError(
                {"attribute_value_ids": "Select only one value for each attribute."}
            )

        variant = ProductVariant.objects.create(product=product, **validated)
        for value in values:
            VariantAttributeValue.objects.create(variant=variant, attribute_value=value)

        signature = tuple(sorted(str(value.id) for value in values))
        duplicates = []
        for existing in ProductVariant.objects.filter(product=product).exclude(pk=variant.pk).prefetch_related("attribute_values"):
            existing_signature = tuple(sorted(
                str(link.attribute_value_id) for link in existing.attribute_values.all()
            ))
            if existing_signature == signature:
                duplicates.append(existing.pk)
        if duplicates:
            raise ValidationError({"attribute_value_ids": "This attribute combination already exists."})

        create_audit_log(
            actor=request.user, business=business, action="variant.created",
            target=variant, new={"name": variant.name, "sku": variant.sku}, request=request,
        )
        return Response(VariantSerializer(variant).data, status=201)

    def get(self, request, business_id, product_id):
        business = get_object_or_404(Business, pk=business_id)
        product = get_object_or_404(Product, pk=product_id, business=business)
        if not has_business_permission(request.user, business, "variant.view"):
            raise PermissionDenied("Not authorized to view variants.")
        return Response(
            VariantSerializer(
                ProductVariant.objects.filter(product=product).prefetch_related("attribute_values"),
                many=True,
            ).data
        )


class VariantDetailView(APIView):
    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def patch(self, request, business_id, product_id, variant_id):
        business = get_object_or_404(Business, pk=business_id)
        product = get_object_or_404(Product, pk=product_id, business=business)
        variant = get_object_or_404(ProductVariant, pk=variant_id, product=product)
        if not has_business_permission(request.user, business, "variant.update"):
            raise PermissionDenied("Not authorized to update variants.")
        serializer = VariantSerializer(variant, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        attribute_ids = serializer.validated_data.pop("attribute_value_ids", None)
        for field, value in serializer.validated_data.items():
            setattr(variant, field, value)
        variant.save()
        if attribute_ids is not None:
            values = list(
                AttributeValue.objects.filter(
                    id__in=attribute_ids, attribute__business=business
                ).select_related("attribute")
            )
            if len(values) != len(set(attribute_ids)):
                raise ValidationError(
                    {"attribute_value_ids": "Attribute values must belong to this business."}
                )
            if len({value.attribute_id for value in values}) != len(values):
                raise ValidationError(
                    {"attribute_value_ids": "Select only one value for each attribute."}
                )
            signature = tuple(sorted(str(value.id) for value in values))
            for existing in ProductVariant.objects.filter(product=product).exclude(
                pk=variant.pk
            ).prefetch_related("attribute_values"):
                existing_signature = tuple(
                    sorted(str(link.attribute_value_id) for link in existing.attribute_values.all())
                )
                if existing_signature == signature:
                    raise ValidationError(
                        {"attribute_value_ids": "This attribute combination already exists."}
                    )
            VariantAttributeValue.objects.filter(variant=variant).delete()
            VariantAttributeValue.objects.bulk_create(
                [VariantAttributeValue(variant=variant, attribute_value=value) for value in values]
            )
        create_audit_log(
            actor=request.user, business=business, action="variant.updated",
            target=variant, new={"name": variant.name, "sku": variant.sku}, request=request,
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
