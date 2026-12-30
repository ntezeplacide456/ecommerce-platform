from django.urls import reverse


def test_root_url_configuration():
    assert reverse("schema") == "/api/schema/"


def test_api_health(client):
    response = client.get("/api/v1/health/")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "ecommerce-platform"}
