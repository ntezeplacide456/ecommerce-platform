# apps/catalog/tests/test_web_views.py
from django.test import TestCase
from django.urls import reverse
import uuid

class MarketplaceWebViewTests(TestCase):
    def test_home(self):
        r = self.client.get(reverse("marketplace-home"))
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "data-home-products")
        self.assertContains(r, "js/pages/home.js")

    def test_catalog(self):
        r = self.client.get(reverse("marketplace-catalog"))
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "data-product-grid")
        self.assertContains(r, "js/pages/catalog.js")

    def test_product_detail(self):
        pid = uuid.uuid4()
        r = self.client.get(reverse("marketplace-product-detail", args=[pid]))
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, str(pid))
        self.assertContains(r, "data-product-id")

    def test_category(self):
        cid = uuid.uuid4()
        r = self.client.get(reverse("marketplace-category", args=[cid]))
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, str(cid))

    def test_search(self):
        r = self.client.get(reverse("marketplace-search") + "?q=coffee")
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "data-search-query")

    def test_business_storefront(self):
        bid = uuid.uuid4()
        r = self.client.get(reverse("marketplace-business", args=[bid]))
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, str(bid))