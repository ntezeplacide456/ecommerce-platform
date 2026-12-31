# from django.shortcuts import get_object_or_404
# from rest_framework.exceptions import PermissionDenied
# from rest_framework.permissions import IsAuthenticated
# from rest_framework.response import Response
# from rest_framework.views import APIView

# from apps.authorization.services import has_business_permission
# from apps.businesses.models import Business
# from apps.idempotency.services import complete_idempotency_record, get_or_create_idempotency_record

# from .models import Product
# from .serializers import ProductCreateSerializer, ProductSerializer
# from .services import create_product, set_product_publication, update_product


# class BusinessProductListCreateView(APIView):
#     permission_classes = [IsAuthenticated]

#     def get_business(self, business_id, request):
#         business = get_object_or_404(Business, pk=business_id)
#         if not has_business_permission(request.user, business, "product.view"):
#             raise PermissionDenied("Not authorized to view products.")
#         return business

#     def get(self, request, business_id):
#         business = self.get_business(business_id, request)
#         queryset = (
#             Product.objects.filter(business=business)
#             .select_related(
#                 "created_by",
#                 "updated_by",
#             )
#             .order_by("-created_at")
#         )
#         status_filter = request.query_params.get("status")
#         if status_filter:
#             queryset = queryset.filter(publication_status=status_filter)
#         return Response(ProductSerializer(queryset[:100], many=True).data)

#     def post(self, request, business_id):
#         business = get_object_or_404(Business, pk=business_id)
#         key = request.headers.get("Idempotency-Key")
#         record = (
#             get_or_create_idempotency_record(
#                 request=request,
#                 business=business,
#                 key=key,
#                 payload=request.data,
#             )
#             if key
#             else None
#         )
#         if record and record.status == "COMPLETED":
#             return Response(record.response_body, status=record.response_status)
#         serializer = ProductCreateSerializer(data=request.data)
#         serializer.is_valid(raise_exception=True)
#         category_ids = request.data.get("category_ids", [])
#         product = create_product(
#             business=business,
#             user=request.user,
#             data=serializer.validated_data,
#             category_ids=category_ids,
#             request=request,
#         )
#         body = ProductSerializer(product).data
#         complete_idempotency_record(record, 201, body)
#         return Response(body, status=201)


# class BusinessProductDetailView(APIView):
#     permission_classes = [IsAuthenticated]

#     def get_product(self, business_id, product_id, request):
#         business = get_object_or_404(Business, pk=business_id)
#         product = get_object_or_404(Product, pk=product_id, business=business)
#         if not has_business_permission(request.user, business, "product.view"):
#             raise PermissionDenied("Not authorized to view products.")
#         return business, product

#     def get(self, request, business_id, product_id):
#         _, product = self.get_product(business_id, product_id, request)
#         return Response(ProductSerializer(product).data)

#     def patch(self, request, business_id, product_id):
#         business, product = self.get_product(business_id, product_id, request)
#         serializer = ProductSerializer(product, data=request.data, partial=True)
#         serializer.is_valid(raise_exception=True)
#         category_ids = request.data.get("category_ids")
#         product = update_product(
#             business=business,
#             user=request.user,
#             product=product,
#             data=serializer.validated_data,
#             category_ids=category_ids,
#             request=request,
#         )
#         return Response(ProductSerializer(product).data)

#     def delete(self, request, business_id, product_id):
#         business, product = self.get_product(business_id, product_id, request)
#         if not has_business_permission(request.user, business, "product.delete"):
#             raise PermissionDenied("Not authorized to archive products.")
#         set_product_publication(
#             business=business,
#             user=request.user,
#             product=product,
#             action="archive",
#             request=request,
#         )
#         return Response(status=204)


# class ProductPublicationView(APIView):
#     permission_classes = [IsAuthenticated]

#     def post(self, request, business_id, product_id, action):
#         business = get_object_or_404(Business, pk=business_id)
#         product = get_object_or_404(Product, pk=product_id, business=business)
#         set_product_publication(
#             business=business,
#             user=request.user,
#             product=product,
#             action=action,
#             request=request,
#         )
#         return Response(ProductSerializer(product).data)


# class BulkProductCreateView(APIView):
#     permission_classes = [IsAuthenticated]

#     def post(self, request, business_id):
#         business = get_object_or_404(Business, pk=business_id)
#         if not has_business_permission(request.user, business, "product.create"):
#             raise PermissionDenied("Not authorized to create products.")
#         items = request.data if isinstance(request.data, list) else request.data.get("items")
#         if not isinstance(items, list):
#             from rest_framework.exceptions import ValidationError

#             raise ValidationError({"items": "A list of products is required."})
#         if len(items) > 100:
#             from rest_framework.exceptions import ValidationError

#             raise ValidationError({"items": "Maximum batch size is 100."})
#         key = request.headers.get("Idempotency-Key")
#         record = (
#             get_or_create_idempotency_record(
#                 request=request,
#                 business=business,
#                 key=key,
#                 payload=request.data,
#             )
#             if key
#             else None
#         )
#         if record and record.status == "COMPLETED":
#             return Response(record.response_body, status=record.response_status)
#         created = []
#         from django.db import transaction

#         with transaction.atomic():
#             for item in items:
#                 serializer = ProductCreateSerializer(data=item)
#                 serializer.is_valid(raise_exception=True)
#                 created.append(
#                     create_product(
#                         business=business,
#                         user=request.user,
#                         data=serializer.validated_data,
#                         category_ids=item.get("category_ids", []),
#                         request=request,
#                     )
#                 )
#         body = ProductSerializer(created, many=True).data
#         complete_idempotency_record(record, 201, body)
#         return Response(body, status=201)


# class BulkProductUpdateView(APIView):
#     permission_classes = [IsAuthenticated]

#     def patch(self, request, business_id):
#         business = get_object_or_404(Business, pk=business_id)
#         if not has_business_permission(request.user, business, "product.update"):
#             raise PermissionDenied("Not authorized to update products.")
#         key = request.headers.get("Idempotency-Key")
#         record = (
#             get_or_create_idempotency_record(
#                 request=request,
#                 business=business,
#                 key=key,
#                 payload=request.data,
#             )
#             if key
#             else None
#         )
#         if record and record.status == "COMPLETED":
#             return Response(record.response_body, status=record.response_status)
#         items = request.data if isinstance(request.data, list) else request.data.get("items")
#         if not isinstance(items, list):
#             from rest_framework.exceptions import ValidationError

#             raise ValidationError({"items": "A list of product updates is required."})
#         if len(items) > 100:
#             from rest_framework.exceptions import ValidationError

#             raise ValidationError({"items": "Maximum batch size is 100."})
#         updated = []
#         from django.db import transaction

#         with transaction.atomic():
#             for item in items:
#                 product_id = item.get("id")
#                 product = get_object_or_404(Product, pk=product_id, business=business)
#                 payload = {key: value for key, value in item.items() if key != "id"}
#                 serializer = ProductSerializer(product, data=payload, partial=True)
#                 serializer.is_valid(raise_exception=True)
#                 updated.append(
#                     update_product(
#                         business=business,
#                         user=request.user,
#                         product=product,
#                         data=serializer.validated_data,
#                         category_ids=payload.get("category_ids"),
#                         request=request,
#                     )
#                 )
#         body = ProductSerializer(updated, many=True).data
#         complete_idempotency_record(record, 200, body)
#         return Response(body)
from django.db import transaction
from django.shortcuts import get_object_or_404
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiExample, OpenApiParameter, extend_schema
from rest_framework import serializers
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.generics import GenericAPIView
from rest_framework.parsers import JSONParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.authorization.services import has_business_permission
from apps.businesses.models import Business
from apps.idempotency.services import complete_idempotency_record, get_or_create_idempotency_record

from .models import Product
from .serializers import ProductCreateSerializer, ProductSerializer
from .services import create_product, set_product_publication, update_product

IDEMPOTENCY_HEADER = OpenApiParameter(
    name="Idempotency-Key",
    type=OpenApiTypes.STR,
    location=OpenApiParameter.HEADER,
    required=False,
    description="Optional unique key to safely retry mutating requests.",
)

PRODUCT_CREATE_EXAMPLES = [
    OpenApiExample(
        "Create Product Example",
        value={
            "name": "Arabica Coffee Beans 1kg",
            "short_description": "Roasted Rwandan coffee",
            "description": "Single-origin specialty coffee",
            "base_price": "18500.00",
            "currency": "RWF",
            "category_ids": [],
        },
        request_only=True,
    )
]


class BulkProductCreateEnvelopeSerializer(serializers.Serializer):
    items = ProductCreateSerializer(many=True)


class BulkProductUpdateItemSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    name = serializers.CharField(required=False)
    short_description = serializers.CharField(required=False, allow_blank=True)
    description = serializers.CharField(required=False, allow_blank=True)
    brand = serializers.CharField(required=False, allow_blank=True)
    base_price = serializers.DecimalField(max_digits=12, decimal_places=2, required=False)
    currency = serializers.CharField(required=False)
    visibility = serializers.CharField(required=False)
    product_type = serializers.CharField(required=False)
    category_ids = serializers.ListField(child=serializers.UUIDField(), required=False)


class BulkProductUpdateEnvelopeSerializer(serializers.Serializer):
    items = BulkProductUpdateItemSerializer(many=True)


class BusinessProductListCreateView(GenericAPIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [JSONParser]
    serializer_class = ProductCreateSerializer

    def get_business(self, business_id, request, permission_code="product.view"):
        business = get_object_or_404(Business, pk=business_id)
        if not has_business_permission(request.user, business, permission_code):
            raise PermissionDenied("Not authorized to access products.")
        return business

    @extend_schema(
        summary="List products for a business",
        responses={200: ProductSerializer(many=True)},
    )
    def get(self, request, business_id):
        business = self.get_business(business_id, request, "product.view")
        queryset = (
            Product.objects.filter(business=business)
            .select_related("created_by", "updated_by")
            .order_by("-created_at")
        )
        status_filter = request.query_params.get("status")
        if status_filter:
            queryset = queryset.filter(publication_status=status_filter)
        return Response(ProductSerializer(queryset[:100], many=True).data)

    @extend_schema(
        summary="Create a product",
        parameters=[IDEMPOTENCY_HEADER],
        request=ProductCreateSerializer,
        responses={201: ProductSerializer},
        examples=PRODUCT_CREATE_EXAMPLES,
    )
    def post(self, request, business_id):
        business = self.get_business(business_id, request, "product.create")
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
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        validated = dict(serializer.validated_data)
        category_ids = validated.pop("category_ids", request.data.get("category_ids", []))
        product = create_product(
            business=business,
            user=request.user,
            data=validated,
            category_ids=category_ids,
            request=request,
        )
        body = ProductSerializer(product).data
        complete_idempotency_record(record, 201, body)
        return Response(body, status=201)


class BusinessProductDetailView(GenericAPIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [JSONParser]
    serializer_class = ProductSerializer

    def get_product(self, business_id, product_id, request, permission_code="product.view"):
        business = get_object_or_404(Business, pk=business_id)
        product = get_object_or_404(Product, pk=product_id, business=business)
        if not has_business_permission(request.user, business, permission_code):
            raise PermissionDenied("Not authorized to access products.")
        return business, product

    @extend_schema(summary="Retrieve a product", responses={200: ProductSerializer})
    def get(self, request, business_id, product_id):
        _, product = self.get_product(business_id, product_id, request, "product.view")
        return Response(ProductSerializer(product).data)

    @extend_schema(
        summary="Update a product",
        request=ProductSerializer,
        responses={200: ProductSerializer},
    )
    def patch(self, request, business_id, product_id):
        business, product = self.get_product(business_id, product_id, request, "product.update")
        serializer = self.get_serializer(product, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        category_ids = request.data.get("category_ids")
        product = update_product(
            business=business,
            user=request.user,
            product=product,
            data=serializer.validated_data,
            category_ids=category_ids,
            request=request,
        )
        return Response(ProductSerializer(product).data)

    @extend_schema(summary="Archive a product", request=None, responses={204: None})
    def delete(self, request, business_id, product_id):
        business, product = self.get_product(business_id, product_id, request, "product.delete")
        set_product_publication(
            business=business,
            user=request.user,
            product=product,
            action="archive",
            request=request,
        )
        return Response(status=204)


class ProductPublicationView(GenericAPIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [JSONParser]
    serializer_class = ProductSerializer

    @extend_schema(
        summary="Change product publication status",
        request=None,
        responses={200: ProductSerializer},
    )
    def post(self, request, business_id, product_id, action):
        business = get_object_or_404(Business, pk=business_id)
        required_permission = {
            "publish": "product.publish",
            "unpublish": "product.unpublish",
            "archive": "product.delete",
        }.get(action)
        if not required_permission:
            raise ValidationError({"detail": "Unknown product action."})
        if not has_business_permission(request.user, business, required_permission):
            raise PermissionDenied("Not authorized to change product publication.")
        product = get_object_or_404(Product, pk=product_id, business=business)
        set_product_publication(
            business=business,
            user=request.user,
            product=product,
            action=action,
            request=request,
        )
        return Response(ProductSerializer(product).data)


class BulkProductCreateView(GenericAPIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [JSONParser]
    serializer_class = BulkProductCreateEnvelopeSerializer

    @extend_schema(
        summary="Bulk create products",
        parameters=[IDEMPOTENCY_HEADER],
        request=BulkProductCreateEnvelopeSerializer,
        responses={201: ProductSerializer(many=True)},
    )
    def post(self, request, business_id):
        business = get_object_or_404(Business, pk=business_id)
        if not has_business_permission(request.user, business, "product.create"):
            raise PermissionDenied("Not authorized to create products.")
        items = request.data if isinstance(request.data, list) else request.data.get("items")
        if not isinstance(items, list):
            raise ValidationError({"items": "A list of products is required."})
        if len(items) > 100:
            raise ValidationError({"items": "Maximum batch size is 100."})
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
        created = []
        with transaction.atomic():
            for item in items:
                serializer = ProductCreateSerializer(data=item)
                serializer.is_valid(raise_exception=True)
                validated = dict(serializer.validated_data)
                category_ids = validated.pop("category_ids", item.get("category_ids", []))
                created.append(
                    create_product(
                        business=business,
                        user=request.user,
                        data=validated,
                        category_ids=category_ids,
                        request=request,
                    )
                )
        body = ProductSerializer(created, many=True).data
        complete_idempotency_record(record, 201, body)
        return Response(body, status=201)


class BulkProductUpdateView(GenericAPIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [JSONParser]
    serializer_class = BulkProductUpdateEnvelopeSerializer

    @extend_schema(
        summary="Bulk update products",
        parameters=[IDEMPOTENCY_HEADER],
        request=BulkProductUpdateEnvelopeSerializer,
        responses={200: ProductSerializer(many=True)},
    )
    def patch(self, request, business_id):
        business = get_object_or_404(Business, pk=business_id)
        if not has_business_permission(request.user, business, "product.update"):
            raise PermissionDenied("Not authorized to update products.")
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
        items = request.data if isinstance(request.data, list) else request.data.get("items")
        if not isinstance(items, list):
            raise ValidationError({"items": "A list of product updates is required."})
        if len(items) > 100:
            raise ValidationError({"items": "Maximum batch size is 100."})
        updated = []
        with transaction.atomic():
            for item in items:
                product_id = item.get("id")
                product = get_object_or_404(Product, pk=product_id, business=business)
                payload = {k: v for k, v in item.items() if k != "id"}
                serializer = ProductSerializer(product, data=payload, partial=True)
                serializer.is_valid(raise_exception=True)
                updated.append(
                    update_product(
                        business=business,
                        user=request.user,
                        product=product,
                        data=serializer.validated_data,
                        category_ids=payload.get("category_ids"),
                        request=request,
                    )
                )
        body = ProductSerializer(updated, many=True).data
        complete_idempotency_record(record, 200, body)
        return Response(body)