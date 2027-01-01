from django.shortcuts import get_object_or_404, render
from django.views.decorators.cache import never_cache

from .models import Business


@never_cache
def business_workspace_page(request):
    return render(request, "business/workspace.html")


@never_cache
def business_onboarding_page(request):
    return render(request, "business/onboarding.html")


@never_cache
def platform_portal_page(request):
    return render(request, "platform/portal.html")


@never_cache
def access_gateway_page(request):
    return render(request, "access/gateway.html")


@never_cache
def business_profile_page(request, business_id):
    get_object_or_404(Business, pk=business_id)
    return render(
        request,
        "business/profile.html",
        {"business_id": str(business_id), "active_nav": "profile"},
    )


@never_cache
def business_products_page(request, business_id):
    get_object_or_404(Business, pk=business_id)
    return render(
        request,
        "business/products.html",
        {"business_id": str(business_id), "active_nav": "products"},
    )


@never_cache
def business_orders_page(request, business_id):
    get_object_or_404(Business, pk=business_id)
    return render(
        request,
        "business/orders.html",
        {"business_id": str(business_id), "active_nav": "orders"},
    )


@never_cache
def business_team_page(request, business_id):
    get_object_or_404(Business, pk=business_id)
    return render(
        request,
        "business/team.html",
        {"business_id": str(business_id), "active_nav": "team"},
    )


@never_cache
def business_payment_reviews_page(request, business_id):
    business = get_object_or_404(Business, pk=business_id)
    return render(
        request,
        "business/payment-reviews.html",
        {
            "business": business,
            "business_id": str(business.id),
            "active_nav": "payment-reviews",
        },
    )
