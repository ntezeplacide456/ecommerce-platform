from django.shortcuts import get_object_or_404, render

from apps.businesses.models import Business
from apps.products.models import Product


def home(request):
    return render(request, "marketplace/home.html")


def catalog(request):
    return render(request, "marketplace/catalog.html")


def product_detail(request, product_id):
    product = get_object_or_404(
        Product.objects.select_related("business").prefetch_related("media"),
        pk=product_id,
        publication_status=Product.PublicationStatus.PUBLISHED,
        visibility=Product.Visibility.PUBLIC,
        business__approval_status=Business.ApprovalStatus.APPROVED,
        business__publication_status=Business.PublicationStatus.PUBLISHED,
    )
    primary_media = product.media.filter(
        is_primary=True,
        media_type="IMAGE",
        processing_status="READY",
    ).first()
    image_url = primary_media.url if primary_media else ""
    return render(
        request,
        "marketplace/product_detail.html",
        {
            "product_id": str(product.id),
            "product": product,
            "seo_title": product.seo_title or product.name,
            "seo_description": product.seo_description or product.short_description or product.description[:300],
            "seo_image": request.build_absolute_uri(image_url) if image_url else "",
            "canonical_url": request.build_absolute_uri(),
        },
    )


def category(request, category_id):
    return render(request, "marketplace/category.html", {"category_id": str(category_id)})


def search(request):
    return render(request, "marketplace/search.html")


def business_storefront(request, business_id):
    return render(
        request,
        "marketplace/business_storefront.html",
        {"business_id": str(business_id)},
    )


def customer_login(request):
    return render(request, "auth/login.html")


def customer_register(request):
    return render(request, "auth/register.html")
