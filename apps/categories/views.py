from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.text import slugify
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.authorization.services import has_business_permission
from apps.businesses.models import Business

from .models import Category


def _serialize_category(category: Category) -> dict:
    return {
        "id": str(category.id),
        "business_id": str(category.business_id) if category.business_id else None,
        "parent_id": str(category.parent_id) if category.parent_id else None,
        "name": category.name,
        "slug": category.slug,
        "description": category.description,
        "sort_order": category.sort_order,
        "publication_status": category.publication_status,
        "visibility": category.visibility,
        "published_at": category.published_at.isoformat() if category.published_at else None,
        "created_at": category.created_at.isoformat() if category.created_at else None,
        "updated_at": category.updated_at.isoformat() if category.updated_at else None,
    }


def _get_business(user, business_id, permission_code: str) -> Business:
    business = get_object_or_404(Business, pk=business_id)
    if not has_business_permission(user, business, permission_code):
        raise PermissionDenied("Not authorized for this business.")
    return business


class CategoryListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, business_id):
        business = _get_business(request.user, business_id, "category.view")
        categories = Category.objects.filter(business=business).order_by("sort_order", "name")
        return Response([_serialize_category(c) for c in categories])




class CategoryTreeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, business_id):
        business = _get_business_for_user(request.user, business_id, "category.view")
        categories = list(
            Category.objects.filter(Q(business=business) | Q(business__isnull=True))
            .select_related("parent")
            .order_by("sort_order", "name")
        )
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
    permission_classes = [IsAuthenticated]

    def get(self, request, business_id, category_id):
        business = _get_business_for_user(request.user, business_id, "category.view")
        category = get_object_or_404(Category, pk=category_id, business=business)
        return Response(_serialize_category(category))

    def patch(self, request, business_id, category_id):
        business = _get_business_for_user(request.user, business_id, "category.update")
        category = get_object_or_404(Category, pk=category_id, business=business)
        if "name" in request.data:
            category.name = str(request.data["name"]).strip()
        if "slug" in request.data:
            category.slug = str(request.data["slug"]).strip()[:220]
        if "description" in request.data:
            category.description = request.data["description"] or ""
        if "sort_order" in request.data:
            category.sort_order = int(request.data["sort_order"] or 0)
        if "visibility" in request.data:
            category.visibility = request.data["visibility"]
        if "publication_status" in request.data:
            category.publication_status = request.data["publication_status"]
        if "parent_id" in request.data or "parent" in request.data:
            parent_id = request.data.get("parent_id", request.data.get("parent"))
            parent = (
                get_object_or_404(Category, pk=parent_id, business=business)
                if parent_id else None
            )
            if parent and parent.pk == category.pk:
                from rest_framework.exceptions import ValidationError
                raise ValidationError({"parent_id": "A category cannot be its own parent."})
            category.parent = parent
        category.save()
        return Response(_serialize_category(category))

    def put(self, request, business_id, category_id):
        return self.patch(request, business_id, category_id)

    def delete(self, request, business_id, category_id):
        business = _get_business_for_user(request.user, business_id, "category.delete")
        category = get_object_or_404(Category, pk=category_id, business=business)
        category.delete()
        return Response(status=204)
