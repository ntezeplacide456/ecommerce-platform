from django.core.exceptions import PermissionDenied
from django.db import DatabaseError
from django.db.models import Count, Q, Sum
from django.shortcuts import get_object_or_404, render
from django.views.decorators.cache import never_cache
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.authorization.catalog import BUSINESS_PERMISSIONS
from apps.authorization.services import get_business_permissions
from apps.businesses.models import Business
from apps.commerce.models import OfflinePaymentSubmission, Order
from apps.products.models import Product


PANEL_PERMISSIONS = tuple(BUSINESS_PERMISSIONS)


def business_panel_permissions(user, business):
    granted = get_business_permissions(user, business)
    return {code: code in granted for code in PANEL_PERMISSIONS}


@never_cache
def business_panel_page(request, business_id):
    """Render the portal shell; JWT-protected APIs decide whether it can be used."""
    get_object_or_404(Business, pk=business_id)
    return render(
        request,
        "business/panel.html",
        {"business_id": str(business_id), "active_nav": "overview"},
    )


class BusinessDashboardSummaryView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, business_id):
        business = get_object_or_404(Business, pk=business_id)
        permissions = business_panel_permissions(request.user, business)
        if not any(permissions.values()):
            raise PermissionDenied("You do not have access to this business.")

        summary = {
            "business": {
                "id": str(business.id),
                "name": business.name,
                "approval_status": business.approval_status,
                "publication_status": business.publication_status,
                "rejection_reason": business.rejection_reason,
                "description": business.description,
                "country": business.country,
                "city": business.city,
            },
            "permissions": permissions,
        }

        if permissions["product.view"]:
            products = Product.objects.filter(business=business)
            product_stats = products.aggregate(
                total=Count("id"),
                published=Count(
                    "id",
                    filter=Q(publication_status=Product.PublicationStatus.PUBLISHED),
                ),
                draft=Count(
                    "id",
                    filter=Q(publication_status=Product.PublicationStatus.DRAFT),
                ),
            )
            summary["products"] = product_stats

        # Commerce tables may be absent on a deployment that has not yet applied
        # the commerce migrations. Keep the business workspace and product
        # management APIs available while surfacing the migration requirement.
        if permissions["order.view"]:
            try:
                orders = Order.objects.filter(business=business)
                order_stats = orders.aggregate(
                    total=Count("id"),
                    awaiting_payment=Count(
                        "id",
                        filter=Q(status=Order.Status.PENDING_PAYMENT),
                    ),
                    processing=Count("id", filter=Q(status=Order.Status.PROCESSING)),
                    completed=Count("id", filter=Q(status=Order.Status.COMPLETED)),
                    completed_value=Sum(
                        "grand_total",
                        filter=Q(status=Order.Status.COMPLETED),
                    ),
                )
                order_stats["completed_value"] = str(order_stats["completed_value"] or 0)
                summary["orders"] = order_stats
            except DatabaseError:
                summary["orders"] = None
                summary["warnings"] = [
                    "Order statistics are unavailable. Apply pending commerce migrations."
                ]

        if permissions["payment.verify"]:
            try:
                submissions = OfflinePaymentSubmission.objects.filter(order__business=business)
                summary["payments"] = submissions.aggregate(
                    awaiting_review=Count(
                        "id",
                        filter=Q(status=OfflinePaymentSubmission.Status.SUBMITTED),
                    ),
                    verified=Count(
                        "id",
                        filter=Q(status=OfflinePaymentSubmission.Status.VERIFIED),
                    ),
                    rejected=Count(
                        "id",
                        filter=Q(status=OfflinePaymentSubmission.Status.REJECTED),
                    ),
                )
            except DatabaseError:
                summary["payments"] = None
                summary.setdefault("warnings", []).append(
                    "Payment statistics are unavailable. Apply pending commerce migrations."
                )

        return Response(summary)
