# apps/marketplace/tests/test_views.py
from django.test import TestCase
from django.urls import reverse

class MarketplaceViewTests(TestCase):
    def test_home_renders(self):
        r = self.client.get(reverse("marketplace-home"))
        self.assertEqual(r.status_code, 200)
        self.assertTemplateUsed(r, "marketplace/home.html")
        self.assertContains(r, "data-product-grid")

    def test_catalog_renders(self):
        r = self.client.get(reverse("marketplace-catalog"))
        self.assertEqual(r.status_code, 200)
        self.assertTemplateUsed(r, "marketplace/catalog.html")

    def test_product_detail_renders_with_id(self):
        import uuid
        pid = uuid.uuid4()
        r = self.client.get(reverse("marketplace-product-detail", args=[pid]))
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, str(pid))

    def test_search_renders(self):
        r = self.client.get(reverse("marketplace-search") + "?q=phone")
        self.assertEqual(r.status_code, 200)
        self.assertTemplateUsed(r, "marketplace/search.html")