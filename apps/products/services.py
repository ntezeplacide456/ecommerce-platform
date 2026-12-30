# from django.core.cache import cache
# from django.db import transaction
# from django.utils import timezone
# from django.utils.text import slugify
# from rest_framework.exceptions import PermissionDenied, ValidationError

# from apps.audit_logs.services import create_audit_log
# from apps.authorization.services import has_business_permission
# from apps.businesses.models import Business
# from apps.categories.models import Category

# from .models import Product, ProductCategory


# def unique_product_slug(business, name, exclude_id=None):
#     base = slugify(name)[:240] or "product"
#     candidate = base
#     suffix = 2
#     while Product.objects.filter(business=business, slug=candidate).exclude(pk=exclude_id).exists():
#         candidate = f"{base}-{suffix}"
#         suffix += 1
#     return candidate


# @transaction.atomic
# def create_product(*, business, user, data, category_ids=None, request=None):
#     if not has_business_permission(user, business, "product.create"):
#         raise PermissionDenied("Not authorized to create products.")
#     if data.get("currency", "RWF").upper() != "RWF":
#         data["currency"] = data["currency"].upper()
#     sku = data.get("sku", "").strip()
#     if sku and Product.objects.filter(business=business, sku=sku).exists():
#         raise ValidationError({"sku": "A product with this SKU already exists."})
#     product = Product.objects.create(
#         business=business,
#         slug=unique_product_slug(business, data["name"]),
#         created_by=user,
#         updated_by=user,
#         **data,
#     )
#     assign_categories(product, category_ids or [])
#     create_audit_log(
#         actor=user,
#         business=business,
#         action="product.created",
#         target=product,
#         new={"name": product.name, "sku": product.sku},
#         request=request,
#     )
#     transaction.on_commit(lambda: cache.delete(f"catalog:public:product:{product.id}:v1"))
#     transaction.on_commit(lambda: cache.delete("catalog:public:products:v1"))
#     transaction.on_commit(lambda: cache.delete("catalog:public:categories:v1"))
#     return product


# def assign_categories(product, category_ids):
#     categories = list(
#         Category.objects.filter(
#             business=product.business,
#             id__in=category_ids,
#             publication_status__in=[
#                 Category.PublicationStatus.PUBLISHED,
#                 Category.PublicationStatus.DRAFT,
#             ],
#         )
#     )
#     if len(categories) != len(set(category_ids)):
#         raise ValidationError({"category_ids": "Categories must belong to this business."})
#     ProductCategory.objects.filter(product=product).exclude(category_id__in=category_ids).delete()
#     for index, category in enumerate(categories):
#         ProductCategory.objects.update_or_create(
#             product=product,
#             category=category,
#             defaults={"is_primary": index == 0},
#         )


# @transaction.atomic
# def update_product(*, business, user, product, data, category_ids=None, request=None):
#     if product.business_id != business.id:
#         raise PermissionDenied("Product belongs to another business.")
#     if not has_business_permission(user, business, "product.update"):
#         raise PermissionDenied("Not authorized to update products.")
#     previous = {"name": product.name, "base_price": str(product.base_price)}
#     sku = data.get("sku")
#     if sku is not None:
#         sku = sku.strip()
#         if (
#             sku
#             and Product.objects.filter(business=business, sku=sku).exclude(pk=product.pk).exists()
#         ):
#             raise ValidationError({"sku": "A product with this SKU already exists."})
#     for field, value in data.items():
#         setattr(product, field, value)
#     product.updated_by = user
#     product.save()
#     if category_ids is not None:
#         assign_categories(product, category_ids)
#     create_audit_log(
#         actor=user,
#         business=business,
#         action="product.updated",
#         target=product,
#         previous=previous,
#         new={"name": product.name, "base_price": str(product.base_price)},
#         request=request,
#     )
#     transaction.on_commit(lambda: cache.delete(f"catalog:public:product:{product.id}:v1"))
#     transaction.on_commit(lambda: cache.delete("catalog:public:products:v1"))
#     return product


# @transaction.atomic
# def set_product_publication(*, business, user, product, action, request=None):
#     if product.business_id != business.id:
#         raise PermissionDenied("Product belongs to another business.")
#     if not has_business_permission(
#         user, business, "product.publish" if action != "unpublish" else "product.unpublish"
#     ):
#         raise PermissionDenied("Not authorized to change product publication.")
#     if business.approval_status != Business.ApprovalStatus.APPROVED:
#         raise ValidationError({"detail": "Business is not approved."})
#     if action == "publish":
#         if business.publication_status != Business.PublicationStatus.PUBLISHED:
#             raise ValidationError({"detail": "Business is not published."})
#         if product.base_price < 0:
#             raise ValidationError({"detail": "Product price is invalid."})
#         product.publication_status = Product.PublicationStatus.PUBLISHED
#         product.published_at = timezone.now()
#     elif action == "unpublish":
#         product.publication_status = Product.PublicationStatus.UNPUBLISHED
#     elif action == "archive":
#         product.publication_status = Product.PublicationStatus.ARCHIVED
#         product.archived_at = timezone.now()
#     else:
#         raise ValidationError({"detail": "Unknown product action."})
#     product.updated_by = user
#     product.save(
#         update_fields=[
#             "publication_status",
#             "published_at",
#             "archived_at",
#             "updated_by",
#             "updated_at",
#         ]
#     )
#     create_audit_log(
#         actor=user,
#         business=business,
#         action=f"product.{action}",
#         target=product,
#         new={"publication_status": product.publication_status},
#         request=request,
#     )
#     transaction.on_commit(lambda: cache.delete(f"catalog:public:product:{product.id}:v1"))
#     transaction.on_commit(lambda: cache.delete("catalog:public:products:v1"))
#     return product
from django.core.cache import cache
from django.db import transaction
from django.utils import timezone
from django.utils.text import slugify
from rest_framework.exceptions import PermissionDenied, ValidationError

from apps.audit_logs.services import create_audit_log
from apps.authorization.services import has_business_permission
from apps.businesses.models import Business
from apps.categories.models import Category

from .models import Product, ProductCategory


def unique_product_slug(business, name, exclude_id=None):
    base = slugify(name)[:240] or "product"
    candidate = base
    suffix = 2
    queryset = Product.objects.filter(business=business, slug=candidate)
    if exclude_id is not None:
        queryset = queryset.exclude(pk=exclude_id)
    while queryset.exists():
        candidate = f"{base}-{suffix}"
        suffix += 1
        queryset = Product.objects.filter(business=business, slug=candidate)
        if exclude_id is not None:
            queryset = queryset.exclude(pk=exclude_id)
    return candidate


@transaction.atomic
def create_product(*, business, user, data, category_ids=None, request=None):
    if not has_business_permission(user, business, "product.create"):
        raise PermissionDenied("Not authorized to create products.")

    payload = dict(data)
    currency = (payload.get("currency") or "RWF").upper()
    payload["currency"] = currency

    sku = (payload.get("sku") or "").strip()
    if sku:
        if Product.objects.filter(business=business, sku=sku).exists():
            raise ValidationError({"sku": "A product with this SKU already exists."})
        payload["sku"] = sku

    product = Product.objects.create(
        business=business,
        slug=unique_product_slug(business, payload["name"]),
        created_by=user,
        updated_by=user,
        **payload,
    )
    assign_categories(product, category_ids or [])
    create_audit_log(
        actor=user,
        business=business,
        action="product.created",
        target=product,
        new={"name": product.name, "sku": product.sku},
        request=request,
    )
    transaction.on_commit(lambda: cache.delete(f"catalog:public:product:{product.id}:v1"))
    transaction.on_commit(lambda: cache.delete("catalog:public:products:v1"))
    transaction.on_commit(lambda: cache.delete("catalog:public:categories:v1"))
    return product


def assign_categories(product, category_ids):
    unique_ids = list(dict.fromkeys(category_ids or []))
    if not unique_ids:
        ProductCategory.objects.filter(product=product).delete()
        return

    categories = list(
        Category.objects.filter(
            business=product.business,
            id__in=unique_ids,
            publication_status__in=[
                Category.PublicationStatus.PUBLISHED,
                Category.PublicationStatus.DRAFT,
            ],
        )
    )
    if len(categories) != len(unique_ids):
        raise ValidationError({"category_ids": "Categories must belong to this business."})

    category_map = {category.id: category for category in categories}
    ordered_categories = [category_map[cid] for cid in unique_ids]

    ProductCategory.objects.filter(product=product).exclude(category_id__in=unique_ids).delete()
    for index, category in enumerate(ordered_categories):
        ProductCategory.objects.update_or_create(
            product=product,
            category=category,
            defaults={"is_primary": index == 0},
        )


@transaction.atomic
def update_product(*, business, user, product, data, category_ids=None, request=None):
    if product.business_id != business.id:
        raise PermissionDenied("Product belongs to another business.")
    if not has_business_permission(user, business, "product.update"):
        raise PermissionDenied("Not authorized to update products.")

    previous = {"name": product.name, "base_price": str(product.base_price)}
    payload = dict(data)

    if "currency" in payload and payload["currency"]:
        payload["currency"] = payload["currency"].upper()

    if "sku" in payload:
        sku = (payload["sku"] or "").strip()
        if (
            sku
            and Product.objects.filter(business=business, sku=sku).exclude(pk=product.pk).exists()
        ):
            raise ValidationError({"sku": "A product with this SKU already exists."})
        payload["sku"] = sku

    for field, value in payload.items():
        setattr(product, field, value)
    product.updated_by = user
    product.save()

    if category_ids is not None:
        assign_categories(product, category_ids)

    create_audit_log(
        actor=user,
        business=business,
        action="product.updated",
        target=product,
        previous=previous,
        new={"name": product.name, "base_price": str(product.base_price)},
        request=request,
    )
    transaction.on_commit(lambda: cache.delete(f"catalog:public:product:{product.id}:v1"))
    transaction.on_commit(lambda: cache.delete("catalog:public:products:v1"))
    return product


@transaction.atomic
def set_product_publication(*, business, user, product, action, request=None):
    if product.business_id != business.id:
        raise PermissionDenied("Product belongs to another business.")

    permission_map = {
        "publish": "product.publish",
        "unpublish": "product.unpublish",
        "archive": "product.delete",
    }
    required_permission = permission_map.get(action)
    if not required_permission:
        raise ValidationError({"detail": "Unknown product action."})
    if not has_business_permission(user, business, required_permission):
        raise PermissionDenied("Not authorized to change product publication.")

    if business.approval_status != Business.ApprovalStatus.APPROVED:
        raise ValidationError({"detail": "Business is not approved."})

    if action == "publish":
        if business.publication_status != Business.PublicationStatus.PUBLISHED:
            raise ValidationError({"detail": "Business is not published."})
        if product.base_price < 0:
            raise ValidationError({"detail": "Product price is invalid."})
        product.publication_status = Product.PublicationStatus.PUBLISHED
        product.published_at = timezone.now()
    elif action == "unpublish":
        product.publication_status = Product.PublicationStatus.UNPUBLISHED
    elif action == "archive":
        product.publication_status = Product.PublicationStatus.ARCHIVED
        product.archived_at = timezone.now()

    product.updated_by = user
    product.save(
        update_fields=[
            "publication_status",
            "published_at",
            "archived_at",
            "updated_by",
            "updated_at",
        ]
    )
    create_audit_log(
        actor=user,
        business=business,
        action=f"product.{action}",
        target=product,
        new={"publication_status": product.publication_status},
        request=request,
    )
    transaction.on_commit(lambda: cache.delete(f"catalog:public:product:{product.id}:v1"))
    transaction.on_commit(lambda: cache.delete("catalog:public:products:v1"))
    return product