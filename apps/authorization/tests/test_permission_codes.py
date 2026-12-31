import pytest

from apps.authorization.models import Permission
from apps.authorization.models import normalize_permission_code


@pytest.mark.django_db
def test_permission_code_preserves_namespace_separators():
    seeded_permission = Permission.objects.get(code="product.create")
    created_permission = Permission.objects.create(
        code="test.scope.create",
        name="Create scoped test permission",
    )

    assert seeded_permission.code == "product.create"
    assert created_permission.code == "test.scope.create"
    assert Permission.objects.filter(code="product.create").exists()


def test_permission_code_normalizer_preserves_dotted_and_underscored_segments():
    assert normalize_permission_code("business.manage_members") == "business.manage_members"
    assert (
        normalize_permission_code("platform.business.view_pending")
        == "platform.business.view_pending"
    )
