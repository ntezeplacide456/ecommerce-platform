import json
import xml.etree.ElementTree as ET

from django.utils.safestring import mark_safe
from django.urls import reverse
from django.shortcuts import redirect

from django.http import HttpResponse
from django.shortcuts import get_object_or_404, render

from apps.businesses.models import Business
from apps.products.models import Product


def home(request):
    return render(request, "marketplace/home.html")


def catalog(request):
    return render(request, "marketplace/catalog.html")


def product_detail(request, product_id, slug=None):
    product = get_object_or_404(
        Product.objects.select_related("business").prefetch_related("media"),
        pk=product_id,
        publication_status=Product.PublicationStatus.PUBLISHED,
        visibility=Product.Visibility.PUBLIC,
        business__approval_status=Business.ApprovalStatus.APPROVED,
        business__publication_status=Business.PublicationStatus.PUBLISHED,
    )
    canonical_path = reverse(
        "marketplace-product-detail-slug",
        kwargs={"product_id": product.id, "slug": product.slug},
    )
    if slug != product.slug:
        return redirect(canonical_path, permanent=True)
    primary_media = product.media.filter(
        is_primary=True, media_type="IMAGE", processing_status="READY"
    ).first()
    image_url = primary_media.url if primary_media else ""
    seo_title = product.seo_title or product.name
    seo_description = (
        product.seo_description or product.short_description or product.description[:300]
    )
    structured_data = {
        "@context": "https://schema.org",
        "@type": "Product",
        "name": product.name,
        "description": seo_description,
        "sku": product.sku,
        "url": request.build_absolute_uri(canonical_path),
        "image": [request.build_absolute_uri(image_url)] if image_url else [],
        "brand": {"@type": "Brand", "name": product.brand or product.business.name},
        "offers": {
            "@type": "Offer",
            "url": request.build_absolute_uri(canonical_path),
            "priceCurrency": product.currency,
            "price": str(product.base_price),
        },
    }
    json_ld = json.dumps(structured_data, ensure_ascii=False)
    json_ld = json_ld.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    return render(
        request,
        "marketplace/product_detail.html",
        {
            "product_id": str(product.id),
            "product": product,
            "seo_title": seo_title,
            "seo_description": seo_description,
            "seo_image": request.build_absolute_uri(image_url) if image_url else "",
            "canonical_url": request.build_absolute_uri(canonical_path),
            "product_json_ld": mark_safe(json_ld),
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


def sitemap_xml(request):
    namespace = "http://www.sitemaps.org/schemas/sitemap/0.9"
    ET.register_namespace("", namespace)
    root = ET.Element(f"{{{namespace}}}urlset")
    products = Product.objects.filter(
        publication_status=Product.PublicationStatus.PUBLISHED,
        visibility=Product.Visibility.PUBLIC,
        business__approval_status=Business.ApprovalStatus.APPROVED,
        business__publication_status=Business.PublicationStatus.PUBLISHED,
    ).only("id", "updated_at")
    for product in products.iterator():
        entry = ET.SubElement(root, f"{{{namespace}}}url")
        ET.SubElement(entry, f"{{{namespace}}}loc").text = request.build_absolute_uri(
            f"/products/{product.id}/{product.slug}/"
        )
        ET.SubElement(entry, f"{{{namespace}}}lastmod").text = product.updated_at.date().isoformat()
    return HttpResponse(
        ET.tostring(root, encoding="utf-8", xml_declaration=True),
        content_type="application/xml; charset=utf-8",
    )


def robots_txt(request):
    return HttpResponse(
        f"User-agent: *\nAllow: /\nSitemap: {request.build_absolute_uri('/sitemap.xml')}\n",
        content_type="text/plain; charset=utf-8",
    )
