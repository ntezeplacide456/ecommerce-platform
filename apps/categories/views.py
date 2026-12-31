from django.shortcuts import get_object_or_404
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.authorization.services import has_business_permission
from apps.businesses.models import Business

from .models import Category


def _serialize_category(category: Category) -> dict:
    return {
        "id": str(category.id),
        "parent_id": str(category.parent_id) if category.parent_id else None,
        "name": category.name,
        "slug": category.slug,
        "description": category.description,
        "sort_order": category.sort_order,
        "publication_status": category.publication_status,
        "visibility": category.visibility,
        "created_at": category.created_at.isoformat() if category.created_at else None,
        "updated_at": category.updated_at.isoformat() if category.updated_at else None,
    }


def _authorize_business_category_read(user, business_id):
    business = get_object_or_404(Business, pk=business_id)
    if not has_business_permission(user, business, "category.view"):
        raise PermissionDenied("Not authorized to view the platform category catalogue.")
    return business


class CategoryListCreateView(APIView):
    """Read-only business-facing view of the shared platform taxonomy."""

    permission_classes = [IsAuthenticated]

    def get(self, request, business_id):
        _authorize_business_category_read(request.user, business_id)
        categories = Category.objects.all().order_by("sort_order", "name")
        return Response([_serialize_category(item) for item in categories])


class CategoryTreeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, business_id):
        _authorize_business_category_read(request.user, business_id)
        categories = list(Category.objects.select_related("parent").order_by("sort_order", "name"))
        nodes = {item.id: {**_serialize_category(item), "children": []} for item in categories}
        roots = []
        for category in categories:
            node = nodes[category.id]
            if category.parent_id and category.parent_id in nodes:
                nodes[category.parent_id]["children"].append(node)
            else:
                roots.append(node)
        return Response(roots)


class CategoryDetailView(APIView):
    """Businesses may inspect shared categories, but only Platform Admin can edit them."""

    permission_classes = [IsAuthenticated]

    def get(self, request, business_id, category_id):
        _authorize_business_category_read(request.user, business_id)
        category = get_object_or_404(Category, pk=category_id)
        return Response(_serialize_category(category))
