from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db.models import Sum
from django.shortcuts import get_object_or_404, render
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.authorization.services import has_business_permission
from apps.businesses.models import Business
from apps.commerce.models import OfflinePaymentSubmission, Order
from apps.products.models import Product


PANEL_PERMISSIONS = (
    "business.view",
    "business.update",
    "product.view",
    "product.create",
    "order.view",
    "payment.manage",
    "payment.verify",
    "inventory.view",
    "promotion.create",
    "member.view",
    "role.view",
)


def business_panel_permissions(user, business):
    return {
        code: has_business_permission(user, business, code)
        for code in PANEL_PERMISSIONS
    }


@login_required
def business_panel_page(request, business_id):
    business = get_object_or_404(Business, pk=business_id)
    permissions = business_panel_permissions(request.user, business)
    if not any(permissions.values()):
        raise PermissionDenied("You do not have access to this business panel.")
    return render(
        request,
        "business/panel.html",
        {
            "business": business,
            "permissions": permissions,
            "can": {
                code.replace(".", "_"): allowed
                for code, allowed in permissions.items()
            },
        },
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
            }
        }
        if permissions["product.view"]:
            products = Product.objects.filter(business=business)
            summary["products"] = {
                "total": products.count(),
                "published": products.filter(
                    publication_status=Product.PublicationStatus.PUBLISHED
                ).count(),
                "draft": products.filter(
                    publication_status=Product.PublicationStatus.DRAFT
                ).count(),
            }
        if permissions["order.view"]:
            orders = Order.objects.filter(business=business)
            summary["orders"] = {
                "total": orders.count(),
                "awaiting_payment": orders.filter(
                    status=Order.Status.PENDING_PAYMENT
                ).count(),
                "processing": orders.filter(status=Order.Status.PROCESSING).count(),
                "completed": orders.filter(status=Order.Status.COMPLETED).count(),
                "completed_value": str(
                    orders.filter(status=Order.Status.COMPLETED).aggregate(
                        total=Sum("grand_total")
                    )["total"]
                    or 0
                ),
            }
        if permissions["payment.verify"]:
            submissions = OfflinePaymentSubmission.objects.filter(order__business=business)
            summary["payments"] = {
                "awaiting_review": submissions.filter(
                    status=OfflinePaymentSubmission.Status.SUBMITTED
                ).count(),
                "verified": submissions.filter(
                    status=OfflinePaymentSubmission.Status.VERIFIED
                ).count(),
                "rejected": submissions.filter(
                    status=OfflinePaymentSubmission.Status.REJECTED
                ).count(),
            }
        summary["permissions"] = permissions
        return Response(summary)
