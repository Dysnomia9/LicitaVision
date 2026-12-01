from decimal import Decimal

import pytest
from django.db import IntegrityError, transaction
from django.db.models import ProtectedError
from django.utils import timezone

from apps.catalog.models import Category, Product
from apps.geography.models import Region
from apps.organizations.models import Organization, PurchasingUnit
from apps.tenders.models import Tender, TenderItem, TenderStatus


@pytest.fixture
def entities(db):
    region = Region.objects.create(name="Magallanes")
    organization = Organization.objects.create(external_code="org", name="Organismo")
    unit = PurchasingUnit.objects.create(external_code="unit", organization=organization, region=region, name="Unidad")
    status = TenderStatus.objects.create(code=1, name="Publicada")
    category = Category.objects.create(external_code="cat", name="Categor?a completa")
    product = Product.objects.create(external_code="prod", category=category, name="Producto")
    tender = Tender.objects.create(external_code="tender", name="Licitaci?n", purchasing_unit=unit, status=status, estimated_amount=Decimal("123456789.12"), closing_date=timezone.now())
    item = TenderItem.objects.create(tender=tender, product=product, sequence=1, quantity=Decimal("2.1250"))
    return region, organization, unit, status, category, product, tender, item


def test_relations_values_and_strings(entities):
    region, organization, unit, status, category, product, tender, item = entities
    tender.refresh_from_db()
    item.refresh_from_db()
    assert region.purchasing_units.get() == unit
    assert organization.purchasing_units.get() == unit
    assert unit.tenders.get() == tender
    assert status.tenders.get() == tender
    assert category.products.get() == product
    assert product.tender_items.get() == item
    assert tender.items.get() == item
    assert tender.estimated_amount == Decimal("123456789.12")
    assert item.quantity == Decimal("2.1250")
    assert timezone.is_aware(tender.closing_date)
    assert [str(x) for x in entities] == ["Magallanes", "Organismo", "Unidad", "Publicada", "Categor?a completa", "Producto", "tender - Licitaci?n", "tender - 1"]
    assert tender.created_at and tender.updated_at


def test_optional_fields(entities):
    _, organization, _, status, _, product, _, _ = entities
    unit = PurchasingUnit.objects.create(external_code="other", organization=organization, name="Sin regi?n")
    tender = Tender.objects.create(external_code="other", name="Sin datos", purchasing_unit=unit, status=status)
    item = TenderItem.objects.create(tender=tender, product=product, sequence=1)
    tender.refresh_from_db()
    assert unit.region is None
    assert tender.estimated_amount is None and tender.closing_date is None
    assert tender.is_renewable is None and tender.raw_data is None
    assert item.quantity is None


@pytest.mark.parametrize("kind", ["region", "organization", "unit", "status", "category", "product", "tender", "item"])
def test_unique_constraints(entities, kind):
    region, organization, unit, status, category, product, tender, item = entities
    duplicates = {
        "region": lambda: Region.objects.create(name=region.name),
        "organization": lambda: Organization.objects.create(external_code=organization.external_code, name="Otro"),
        "unit": lambda: PurchasingUnit.objects.create(external_code=unit.external_code, organization=organization, name="Otra"),
        "status": lambda: TenderStatus.objects.create(code=status.code, name="Otro"),
        "category": lambda: Category.objects.create(external_code=category.external_code, name="Otra"),
        "product": lambda: Product.objects.create(external_code=product.external_code, category=category, name="Otro"),
        "tender": lambda: Tender.objects.create(external_code=tender.external_code, name="Otra", purchasing_unit=unit, status=status),
        "item": lambda: TenderItem.objects.create(tender=tender, product=product, sequence=item.sequence),
    }
    with pytest.raises(IntegrityError), transaction.atomic():
        duplicates[kind]()


def test_unit_code_may_repeat_across_organizations(entities):
    _, _, unit, _, _, _, _, _ = entities
    other = Organization.objects.create(external_code="another", name="Otro")
    assert PurchasingUnit.objects.create(external_code=unit.external_code, organization=other, name="Otra").pk


def test_reference_deletions_protected_and_tender_cascades(entities):
    region, organization, unit, status, category, product, tender, item = entities
    for obj in (region, organization, unit, status, category, product):
        with pytest.raises(ProtectedError):
            obj.delete()
    tender.delete()
    assert not TenderItem.objects.filter(pk=item.pk).exists()
    assert Product.objects.filter(pk=product.pk).exists()
