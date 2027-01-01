"""
URL configuration for config project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""

from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from rest_framework.permissions import AllowAny

from apps.accounts.views import customer_profile_page
from apps.businesses.pages import (
    access_gateway_page,
    business_onboarding_page,
    business_orders_page,
    business_products_page,
    business_profile_page,
    business_payment_reviews_page,
    business_team_page,
    business_workspace_page,
    platform_portal_page,
)
from apps.commerce.dashboard import business_panel_page
from apps.commerce.urls import urlpatterns as commerce_urlpatterns
from apps.commerce.views import (
    business_payment_settings_page,
    customer_cart_page,
    customer_checkout_page,
    customer_order_payment_page,
    customer_order_tracking_page,
    customer_orders_page,
)
from apps.marketplace import views as marketplace_views
from apps.memberships.views import InvitationAcceptView, InvitationDeclineView
from common.health.views import api_health

SpectacularAPIView.permission_classes = [AllowAny]
SpectacularSwaggerView.permission_classes = [AllowAny]

urlpatterns = [
    path("admin/", admin.site.urls),
    path("health/", include("common.health.urls")),
    path("api/v1/auth/", include("apps.authentication.urls")),
    path("api/v1/account/", include("apps.accounts.urls")),
    path("api/v1/businesses/", include("apps.businesses.urls")),
    path("api/v1/platform/", include("apps.platform_management.urls")),
    path("api/v1/notifications/", include("apps.notifications.urls")),
    path("api/v1/metrics/", include("apps.observability.urls")),
    path("api/v1/catalog/", include("apps.catalog.urls")),
    path("api/v1/businesses/<uuid:business_id>/products/", include("apps.products.urls")),
    path("api/v1/businesses/<uuid:business_id>/categories/", include("apps.categories.urls")),
    path("api/v1/businesses/<uuid:business_id>/attributes/", include("apps.attributes.urls")),
    path(
        "api/v1/businesses/<uuid:business_id>/products/<uuid:product_id>/variants/",
        include("apps.variants.urls"),
    ),
    path("api/v1/businesses/<uuid:business_id>/inventory/", include("apps.inventory.urls")),
    path(
        "api/v1/businesses/<uuid:business_id>/products/<uuid:product_id>/media/",
        include("apps.product_media.urls"),
    ),
    path("api/v1/businesses/<uuid:business_id>/promotions/", include("apps.promotions.urls")),
    path("api/v1/businesses/<uuid:business_id>/campaigns/", include("apps.campaigns.urls")),
    path("api/v1/businesses/<uuid:business_id>/coupons/", include("apps.coupons.urls")),
    path("api/v1/businesses/<uuid:business_id>/pricing/", include("apps.pricing.urls")),
    path("api/v1/invitations/<str:token>/accept/", InvitationAcceptView.as_view()),
    path("api/v1/invitations/<str:token>/decline/", InvitationDeclineView.as_view()),
    path("api/v1/health/", api_health),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
    path("login/", marketplace_views.customer_login, name="customer-login"),
    path("register/", marketplace_views.customer_register, name="customer-register"),
    path("", marketplace_views.home, name="marketplace-home"),
    path("catalog/", marketplace_views.catalog, name="marketplace-catalog"),
    path("products/<uuid:product_id>/<slug:slug>/", marketplace_views.product_detail, name="marketplace-product-detail-slug"),
    path(
        "products/<uuid:product_id>/",
        marketplace_views.product_detail,
        name="marketplace-product-detail",
    ),
    path("categories/<uuid:category_id>/", marketplace_views.category, name="marketplace-category"),
    path("search/", marketplace_views.search, name="marketplace-search"),
    path("sitemap.xml", marketplace_views.sitemap_xml, name="sitemap"),
    path("robots.txt", marketplace_views.robots_txt, name="robots"),
    path(
        "businesses/<uuid:business_id>/",
        marketplace_views.business_storefront,
        name="marketplace-business",
    ),
]
urlpatterns += [
    path("api/v1/", include(commerce_urlpatterns)),
    path("access/", access_gateway_page, name="access-gateway"),
    path("workspace/", business_workspace_page, name="business-workspace"),
    path("businesses/", business_workspace_page, name="business-workspace-list"),
    path("businesses/new/", business_onboarding_page, name="business-onboarding"),
    path("platform/", platform_portal_page, name="platform-portal"),
    path(
        "businesses/<uuid:business_id>/manage/profile/",
        business_profile_page,
        name="business-profile",
    ),
    path(
        "businesses/<uuid:business_id>/manage/products/",
        business_products_page,
        name="business-products",
    ),
    path(
        "businesses/<uuid:business_id>/manage/orders/",
        business_orders_page,
        name="business-orders",
    ),
    path(
        "businesses/<uuid:business_id>/manage/team/",
        business_team_page,
        name="business-team",
    ),
    path(
        "businesses/<uuid:business_id>/manage/payment-reviews/",
        business_payment_reviews_page,
        name="business-payment-reviews",
    ),
    path("businesses/<uuid:business_id>/manage/", business_panel_page, name="business-panel"),
    path(
        "businesses/<uuid:business_id>/manage/payments/",
        business_payment_settings_page,
        name="business-payment-settings",
    ),
    path("cart/", customer_cart_page, name="customer-cart"),
    path("checkout/<uuid:business_id>/", customer_checkout_page, name="customer-checkout"),
    path("account/orders/", customer_orders_page, name="customer-orders"),
    path(
        "account/orders/<uuid:order_id>/",
        customer_order_tracking_page,
        name="customer-order-tracking",
    ),
    path("account/profile/", customer_profile_page, name="customer-profile"),
    path("orders/<uuid:order_id>/pay/", customer_order_payment_page, name="customer-order-payment"),
]
