from datetime import timedelta
from decimal import Decimal
from unittest.mock import patch

import pytest
from django.db import DatabaseError, connection
from django.test.utils import CaptureQueriesContext
from django.utils import timezone
from rest_framework.test import APIClient
from apps.catalog.models import Category, Product
from apps.geography.models import Region
from apps.organizations.models import Organization, PurchasingUnit
from apps.tenders.models import Tender, TenderItem, TenderStatus

pytestmark = pytest.mark.django_db

@pytest.fixture
def sample():
    region = Region.objects.create(name="Magallanes")
    org = Organization.objects.create(external_code="7248", name="Organismo")
    unit = PurchasingUnit.objects.create(external_code="01", name="Unidad", organization=org, region=region, commune="Punta Arenas")
    status = TenderStatus.objects.create(code=5, name="Publicada")
    category = Category.objects.create(external_code="cat", name="Tecnolog?a")
    product = Product.objects.create(external_code="prod", name="Software", category=category)
    tender = Tender.objects.create(external_code="100-X", name="Servicio", description="Desarrollo web", purchasing_unit=unit, status=status, tender_type="LP", currency="CLP", estimated_amount=Decimal("100.25"), publication_date=timezone.now(), closing_date=timezone.now()+timedelta(days=1), is_renewable=True, raw_data={"secret": "hidden"})
    TenderItem.objects.create(tender=tender, product=product, sequence=1, quantity=Decimal("1.25"))
    TenderItem.objects.create(tender=tender, product=product, sequence=2)
    return tender

@pytest.fixture
def api():
    return APIClient(HTTP_HOST="localhost")

def test_list_detail_and_security(api, sample):
    response = api.get("/api/v1/tenders/")
    assert response.status_code == 200
    item = response.data["results"][0]
    assert item["estimated_amount"] == "100.25" and "items" not in item and "raw_data" not in item
    response = api.get("/api/v1/tenders/100-X/")
    assert response.status_code == 200 and len(response.data["items"]) == 2
    assert response.data["items"][0]["quantity"] == "1.2500"
    assert "secret" not in str(response.data)
    assert api.get("/api/v1/tenders/missing/").status_code == 404
    for method in (api.post, api.put, api.patch, api.delete):
        assert method("/api/v1/tenders/100-X/").status_code == 405

@pytest.mark.parametrize("query", ["region_name=Magallanes", "commune=Arenas", "organization=7248", "status=5", "tender_type=LP", "category=cat", "product=prod", "currency=CLP&min_amount=100&max_amount=101", "is_renewable=true", "is_open=true", "search=Software", "search=Organismo", "search=Desarrollo", "region_name=Magallanes&is_open=true"])
def test_filters(api, sample, query):
    response = api.get("/api/v1/tenders/?" + query)
    assert response.status_code == 200 and response.data["count"] == 1

@pytest.mark.parametrize("query", ["status=bad", "min_amount=1", "currency=CLP&min_amount=5&max_amount=1", "closing_from=2026-12-01&closing_to=2026-11-01", "is_open=maybe", "is_renewable=maybe", "published_from=not-a-date"])
def test_bad_filters(api, sample, query):
    assert api.get("/api/v1/tenders/?" + query).status_code == 400

def test_region(api, sample):
    assert api.get(f"/api/v1/tenders/?region={sample.purchasing_unit.region_id}").data["count"] == 1

def test_date_bounds(api, sample):
    day = timezone.localdate(sample.publication_date).isoformat()
    assert api.get(f"/api/v1/tenders/?published_from={day}&published_to={day}").data["count"] == 1

def test_secondary_and_empty(api, sample):
    for url in ("regions/", "organizations/", "organizations/7248/", "purchasing-units/", "categories/", "categories/cat/", "products/", "products/prod/", "statuses/"):
        assert api.get("/api/v1/" + url).status_code == 200
    assert api.get("/api/v1/tenders/?search=unmatched").data["results"] == []

def test_pagination_order_and_queries(api, sample):
    for n in range(25):
        Tender.objects.create(external_code=f"T-{n:02}", name="Same", purchasing_unit=sample.purchasing_unit, status=sample.status)
    with CaptureQueriesContext(connection) as queries:
        first = api.get("/api/v1/tenders/?ordering=publication_date")
    assert len(queries) <= 2
    assert first.data["count"] == 26 and len(first.data["results"]) == 20 and first.data["next"]
    assert first.data["results"][0]["external_code"] == sample.external_code
    assert len(api.get("/api/v1/tenders/?page_size=200").data["results"]) == 26
    assert len(api.get("/api/v1/tenders/?page_size=5&page=2").data["results"]) == 5
    assert api.get("/api/v1/tenders/?page=100").status_code == 404
    with CaptureQueriesContext(connection) as queries:
        assert api.get("/api/v1/tenders/100-X/").status_code == 200
    assert len(queries) <= 2

def test_health_and_docs(api):
    assert api.get("/api/v1/health/").data == {"status": "healthy", "database": "available"}
    with patch("config.api.connection.cursor", side_effect=DatabaseError("secret")):
        response = api.get("/api/v1/health/")
        assert response.status_code == 503 and "secret" not in str(response.data)
    for url in ("/api/schema/", "/api/docs/", "/api/redoc/"):
        assert api.get(url).status_code == 200

def test_cors(api):
    response = api.get("/api/v1/health/", HTTP_ORIGIN="http://localhost:5173")
    assert response["Access-Control-Allow-Origin"] == "http://localhost:5173"
    assert "Access-Control-Allow-Origin" not in api.get("/api/v1/health/", HTTP_ORIGIN="https://evil.example")


def test_throttling(api):
    from django.core.cache import cache
    from rest_framework.throttling import AnonRateThrottle
    cache.clear()
    with patch.object(AnonRateThrottle, "get_rate", return_value="1/minute"):
        assert api.get("/api/v1/health/").status_code == 200
        assert api.get("/api/v1/health/").status_code == 429
    cache.clear()

def test_query_count_does_not_grow(api, sample):
    with CaptureQueriesContext(connection) as one:
        api.get("/api/v1/tenders/")
    for n in range(8):
        Tender.objects.create(external_code=f"extra-{n}", name="Extra", purchasing_unit=sample.purchasing_unit, status=sample.status)
    with CaptureQueriesContext(connection) as many:
        api.get("/api/v1/tenders/")
    assert len(one) == len(many)


def test_home_redirects_to_api(api):
    response = api.get("/")
    assert response.status_code == 302
    assert response["Location"] == "/api/v1/"
    assert api.get(response["Location"]).status_code == 200
