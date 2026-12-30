from django.shortcuts import get_object_or_404
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.businesses.models import Business
from apps.pricing.services import CouponService, PricingService
from apps.products.models import Product
from apps.variants.models import ProductVariant


class PricingQuoteView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        business_id = request.data.get("business_id")
        product_id = request.data.get("product_id")
        variant_id = request.data.get("variant_id")
        quantity = int(request.data.get("quantity", 1))
        coupon_code = request.data.get("coupon_code")
        if quantity < 1:
            raise ValidationError({"quantity": "Quantity must be at least one."})
        business = get_object_or_404(Business, pk=business_id)
        if (
            business.approval_status != Business.ApprovalStatus.APPROVED
            or business.publication_status != Business.PublicationStatus.PUBLISHED
        ):
            raise ValidationError({"detail": "Business is not eligible for public pricing."})
        product = get_object_or_404(
            Product,
            pk=product_id,
            business=business,
            publication_status=Product.PublicationStatus.PUBLISHED,
            visibility=Product.Visibility.PUBLIC,
        )
        variant = None
        if variant_id:
            variant = get_object_or_404(
                ProductVariant,
                pk=variant_id,
                product=product,
                is_active=True,
            )
        customer = request.user if request.user.is_authenticated else None
        try:
            result = PricingService.calculate_price(
                business=business,
                product=product,
                variant=variant,
                quantity=quantity,
                customer=customer,
                coupon_code=coupon_code,
            )
        except ValueError as exc:
            raise ValidationError({"detail": str(exc)}) from exc
        return Response(result.to_dict())


class CouponValidateView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        business_id = request.data.get("business_id")
        code = request.data.get("code")
        product_id = request.data.get("product_id")
        variant_id = request.data.get("variant_id")
        quantity = int(request.data.get("quantity", 1))
        business = get_object_or_404(Business, pk=business_id)
        product = get_object_or_404(
            Product,
            pk=product_id,
            business=business,
            publication_status=Product.PublicationStatus.PUBLISHED,
            visibility=Product.Visibility.PUBLIC,
        )
        variant = (
            get_object_or_404(ProductVariant, pk=variant_id, product=product)
            if variant_id
            else None
        )
        customer = request.user if request.user.is_authenticated else None
        result = PricingService.calculate_price(
            business=business,
            product=product,
            variant=variant,
            quantity=quantity,
            customer=customer,
            coupon_code=None,
        )
        validation = CouponService.validate_coupon(
            business=business,
            code=code,
            customer=customer,
            pricing_context={
                "product": product,
                "variant": variant,
                "quantity": quantity,
                "subtotal": result.subtotal,
            },
        )
        if not validation["valid"]:
            return Response(
                {"valid": False, "reason_code": validation["reason_code"]},
                status=400,
            )
        return Response(
            {
                "valid": True,
                "code": validation["coupon"].normalized_code,
                "preview_only": True,
            }
        )
