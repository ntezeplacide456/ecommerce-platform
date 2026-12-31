from django.shortcuts import get_object_or_404, render

from .models import Business


def business_workspace_page(request):
    return render(request, "business/workspace.html")


def business_onboarding_page(request):
    return render(request, "business/onboarding.html")


def platform_portal_page(request):
    return render(request, "platform/portal.html")


def access_gateway_page(request):
    return render(request, "access/gateway.html")


def business_profile_page(request, business_id):
    get_object_or_404(Business, pk=business_id)
    return render(
        request,
        "business/profile.html",
        {"business_id": str(business_id)},
    )


def business_products_page(request, business_id):
    get_object_or_404(Business, pk=business_id)
    return render(
        request,
        "business/products.html",
        {"business_id": str(business_id)},
    )


def business_orders_page(request, business_id):
    get_object_or_404(Business, pk=business_id)
    return render(
        request,
        "business/orders.html",
        {"business_id": str(business_id)},
    )
