# apps/catalog/views_web.py  (new — keep separate from DRF API views)
from django.shortcuts import render

def home(request):
    return render(request, "marketplace/home.html")

def catalog_list(request):
    return render(request, "marketplace/catalog.html")

def product_detail(request, product_id):
    return render(request, "marketplace/product_detail.html", {"product_id": str(product_id)})

def category(request, category_id):
    return render(request, "marketplace/category.html", {"category_id": str(category_id)})

def search(request):
    return render(request, "marketplace/search.html")

def business_storefront(request, business_id):
    return render(request, "marketplace/business_storefront.html", {"business_id": str(business_id)})