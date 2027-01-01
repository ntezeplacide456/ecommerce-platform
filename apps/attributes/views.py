from django.shortcuts import get_object_or_404
from django.utils.text import slugify
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.authorization.services import has_business_permission
from apps.businesses.models import Business

from .models import Attribute, AttributeValue
from .serializers import AttributeSerializer, AttributeValueSerializer


class AttributeListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, business_id):
        business = get_object_or_404(Business, pk=business_id)
        if not has_business_permission(request.user, business, "attribute.view"):
            raise PermissionDenied("Not authorized to view attributes.")
        return Response(
            AttributeSerializer(Attribute.objects.filter(business=business), many=True).data
        )

    def post(self, request, business_id):
        business = get_object_or_404(Business, pk=business_id)
        if not has_business_permission(request.user, business, "attribute.create"):
            raise PermissionDenied("Not authorized to create attributes.")
        serializer = AttributeSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        name = serializer.validated_data["name"]
        base = slugify(name)
        candidate = base
        suffix = 2
        while Attribute.objects.filter(business=business, slug=candidate).exists():
            candidate = f"{base}-{suffix}"
            suffix += 1
        attribute = Attribute.objects.create(
            business=business, slug=candidate, **serializer.validated_data
        )
        return Response(AttributeSerializer(attribute).data, status=201)


class AttributeDetailView(APIView):
    permission_classes = [IsAuthenticated]


    def delete(self, request, business_id, attribute_id):
        business = get_object_or_404(Business, pk=business_id)
        attribute = get_object_or_404(Attribute, pk=attribute_id, business=business)
        if not has_business_permission(request.user, business, "attribute.update"):
            raise PermissionDenied("Not authorized to delete attributes.")
        if attribute.product_links.exists() or attribute.values.filter(variant_links__isnull=False).exists():
            from rest_framework.exceptions import ValidationError
            raise ValidationError({"detail": "This attribute is assigned to products or variants. Remove those assignments first."})
        attribute.delete()
        return Response(status=204)
    def patch(self, request, business_id, attribute_id):
        business = get_object_or_404(Business, pk=business_id)
        attribute = get_object_or_404(Attribute, pk=attribute_id, business=business)
        if not has_business_permission(request.user, business, "attribute.update"):
            raise PermissionDenied("Not authorized to update attributes.")
        serializer = AttributeSerializer(attribute, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(AttributeSerializer(attribute).data)



class AttributeValueListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, business_id, attribute_id):
        business = get_object_or_404(Business, pk=business_id)
        attribute = get_object_or_404(Attribute, pk=attribute_id, business=business)
        if not has_business_permission(request.user, business, "attribute.view"):
            raise PermissionDenied("Not authorized to view attribute values.")
        values = AttributeValue.objects.filter(attribute=attribute).order_by("sort_order", "value")
        return Response(AttributeValueSerializer(values, many=True).data)

    def post(self, request, business_id, attribute_id):
        business = get_object_or_404(Business, pk=business_id)
        attribute = get_object_or_404(Attribute, pk=attribute_id, business=business)
        if not has_business_permission(request.user, business, "attribute.update"):
            raise PermissionDenied("Not authorized to manage attribute values.")
        serializer = AttributeValueSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        value = serializer.save(attribute=attribute)
        return Response(AttributeValueSerializer(value).data, status=201)


class AttributeValueDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def patch(self, request, business_id, attribute_id, value_id):
        business = get_object_or_404(Business, pk=business_id)
        attribute = get_object_or_404(Attribute, pk=attribute_id, business=business)
        value = get_object_or_404(AttributeValue, pk=value_id, attribute=attribute)
        if not has_business_permission(request.user, business, "attribute.update"):
            raise PermissionDenied("Not authorized to update attribute values.")
        serializer = AttributeValueSerializer(value, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(AttributeValueSerializer(value).data)

    def delete(self, request, business_id, attribute_id, value_id):
        business = get_object_or_404(Business, pk=business_id)
        attribute = get_object_or_404(Attribute, pk=attribute_id, business=business)
        value = get_object_or_404(AttributeValue, pk=value_id, attribute=attribute)
        if not has_business_permission(request.user, business, "attribute.update"):
            raise PermissionDenied("Not authorized to delete attribute values.")
        if value.variant_links.exists():
            from rest_framework.exceptions import ValidationError
            raise ValidationError({"detail": "This value is used by a variant. Update the variant first."})
        value.delete()
        return Response(status=204)