import pytest

from apps.commerce.models import OfflinePaymentSubmission


@pytest.mark.django_db
def test_offline_payment_status_index_uses_short_stable_name():
    index = next(
        item
        for item in OfflinePaymentSubmission._meta.indexes
        if item.fields == ["order", "status"]
    )
    assert index.name == "off_pay_order_status_idx"
