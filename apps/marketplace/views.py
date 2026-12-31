# apps/marketplace/views.py  (new app or add to an existing one)
from django.shortcuts import render

def home(request):
    return render(request, "marketplace/home.html")

def catalog(request):
    return render(request, "marketplace/catalog.html")

def product_detail(request, product_id):
    return render(request, "marketplace/product_detail.html", {"product_id": str(product_id)})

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
